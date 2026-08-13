from ._arcgis import require_arcpy
from .validation import require
from ._paths import timestamp, workspace_path, add_field_if_missing, delete_if_exists
from .schema import DEFAULT_RECLASS_VEGETATION, DEFAULT_VEGETATION_MAP
from .polygon_refinement import _raster_to_clean_polygons

def _reclass_string(mapping):
    return ";".join(f"{int(k)} {int(v)}" for k, v in sorted(mapping.items()))

def RefineVegetation(
    in_raster,
    out_workspace,
    *,
    scratch_workspace=None,
    reclass_map=None,
    vegetation_map=None,
    smooth_tolerance="5 Meters",
    aggregate_distance=None,
    append=False,
):
    """
    Refine vegetation classification raster into vegetation/forest/miscellaneous
    feature classes.

    The default mapping preserves the operational AFE labels: Paddy, OilPalm,
    Forest and Grass/Miscellaneous.
    """
    tool = "RefineVegetation"
    arcpy = require_arcpy()
    require(in_raster, "in_raster", tool)
    require(out_workspace, "out_workspace", tool)
    scratch = scratch_workspace or arcpy.env.scratchGDB
    require(scratch, "scratch_workspace", tool)
    arcpy.env.overwriteOutput = True

    tag = f"vegetation_{timestamp()}"
    reclass_map = reclass_map or DEFAULT_RECLASS_VEGETATION
    vegetation_map = vegetation_map or DEFAULT_VEGETATION_MAP

    reclassed = workspace_path(scratch, f"{tag}_reclass")
    arcpy.ddd.Reclassify(
        in_raster,
        "Value",
        _reclass_string(reclass_map),
        reclassed,
        "DATA",
    )

    cleaned = _raster_to_clean_polygons(
        arcpy,
        reclassed,
        scratch,
        tag,
        gridcode_query="gridcode <> 0",
        smooth_tolerance=smooth_tolerance,
        min_area=0,
    )

    if aggregate_distance:
        aggregated = workspace_path(scratch, f"{tag}_aggregated")
        arcpy.cartography.AggregatePolygons(
            cleaned,
            aggregated,
            aggregation_distance=aggregate_distance,
            minimum_area="0 SquareMeters",
            minimum_hole_size="0 SquareMeters",
            orthogonality_option="NON_ORTHOGONAL",
            barrier_features=None,
            out_table=None,
            aggregate_field="FCode",
        )
        cleaned = aggregated

    add_field_if_missing(arcpy, cleaned, "FCode", "TEXT", field_length=20)
    add_field_if_missing(arcpy, cleaned, "Vegetation_Subtype", "SHORT")
    add_field_if_missing(arcpy, cleaned, "ClassName", "TEXT", field_length=50)

    with arcpy.da.UpdateCursor(cleaned, ["gridcode", "FCode", "Vegetation_Subtype", "ClassName"]) as cur:
        for row in cur:
            fcode, subtype, label = vegetation_map.get(int(row[0]), ("VC1110", 2, "Vegetation"))
            row[1] = fcode
            row[2] = subtype
            row[3] = label
            cur.updateRow(row)

    outputs = {}
    targets = {
        "agriculture": ("V_Vegetation_A", ["VA2060", "VA1060"]),
        "forest": ("V_Forest_A", ["VB0000"]),
        "miscellaneous": ("V_Miscellaneous_A", ["VC1110"]),
    }
    for key, (name, fcodes) in targets.items():
        lyr = arcpy.management.MakeFeatureLayer(cleaned, f"{tag}_{key}").getOutput(0)
        try:
            values = ",".join("'" + f.replace("'", "''") + "'" for f in fcodes)
            arcpy.management.SelectLayerByAttribute(lyr, "NEW_SELECTION", f"FCode IN ({values})")
            out_fc = workspace_path(out_workspace, name)
            if append and arcpy.Exists(out_fc):
                arcpy.management.Append(lyr, out_fc, schema_type="NO_TEST")
            else:
                delete_if_exists(arcpy, out_fc)
                arcpy.management.CopyFeatures(lyr, out_fc)
            outputs[key] = out_fc
        finally:
            arcpy.management.Delete(lyr)
    return outputs
