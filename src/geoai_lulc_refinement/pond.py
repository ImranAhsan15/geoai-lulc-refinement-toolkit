from ._arcgis import require_arcpy
from .validation import require, positive
from ._paths import timestamp, workspace_path, add_field_if_missing, delete_if_exists
from .single_class import RasterToSingleClassPolygons
from .building import _eliminate_parts


def RefinePond(
    in_raster,
    out_workspace,
    *,
    scratch_workspace=None,
    output_name="P_Pond_A",
    raster_class_field="Value",
    polygon_class_field=None,
    class_values=None,
    background_values=(0,),
    min_area=0,
    eliminate_part_area=10,
    smooth_tolerance=None,
    simplify_tolerance=None,
    append=False,
):
    """Refine pond/waterbody single-class segmentation output.

    Methodology: raster-to-polygon -> remove background -> dissolve selected
    pond class as SINGLE_PART objects -> eliminate small polygon parts/holes ->
    optional smoothing/simplification -> pond polygon output. Regularized
    building-footprint geometry is intentionally not applied by default because
    pond boundaries are not expected to be right-angled.
    """
    tool = "RefinePond"
    arcpy = require_arcpy()
    require(in_raster, "in_raster", tool)
    require(out_workspace, "out_workspace", tool)
    min_area = positive(min_area, "min_area", tool, allow_zero=True)
    eliminate_part_area = positive(eliminate_part_area, "eliminate_part_area", tool, allow_zero=True)
    scratch = scratch_workspace or arcpy.env.scratchGDB
    require(scratch, "scratch_workspace", tool)
    arcpy.env.overwriteOutput = True

    tag = f"pond_{timestamp()}"
    selected = RasterToSingleClassPolygons(
        in_raster,
        scratch,
        scratch_workspace=scratch,
        output_name=f"{tag}_selected",
        raster_class_field=raster_class_field,
        polygon_class_field=polygon_class_field,
        class_values=class_values,
        background_values=background_values,
        simplify=False,
        dissolve=True,
        dissolve_singlepart=True,
    )
    parts_removed = workspace_path(scratch, f"{tag}_parts_removed")
    smoothed = workspace_path(scratch, f"{tag}_smoothed")
    simplified = workspace_path(scratch, f"{tag}_simplified")
    area_filtered = workspace_path(scratch, f"{tag}_area_filtered")
    out_fc = workspace_path(out_workspace, output_name)

    source = _eliminate_parts(arcpy, selected, parts_removed, eliminate_part_area)
    if smooth_tolerance:
        arcpy.cartography.SmoothPolygon(
            source,
            smoothed,
            algorithm="PAEK",
            tolerance=smooth_tolerance,
            endpoint_option="FIXED_ENDPOINT",
            error_option="RESOLVE_ERRORS",
        )
        source = smoothed
    if simplify_tolerance:
        arcpy.cartography.SimplifyPolygon(
            source,
            simplified,
            algorithm="POINT_REMOVE",
            tolerance=simplify_tolerance,
            error_option="RESOLVE_ERRORS",
        )
        source = simplified

    add_field_if_missing(arcpy, source, "ClassName", "TEXT", field_length=50)
    add_field_if_missing(arcpy, source, "Hydrography_Subtype", "SHORT")
    with arcpy.da.UpdateCursor(source, ["ClassName", "Hydrography_Subtype"]) as cur:
        for row in cur:
            row[0] = "Pond"
            row[1] = 2
            cur.updateRow(row)

    if min_area and float(min_area) > 0:
        layer = arcpy.management.MakeFeatureLayer(source, f"{tag}_area_lyr").getOutput(0)
        try:
            arcpy.management.SelectLayerByAttribute(
                layer,
                "NEW_SELECTION",
                f"{arcpy.AddFieldDelimiters(layer, 'Shape_Area')} >= {float(min_area)}",
            )
            arcpy.management.CopyFeatures(layer, area_filtered)
            source = area_filtered
        finally:
            arcpy.management.Delete(layer)

    if append and arcpy.Exists(out_fc):
        arcpy.management.Append(source, out_fc, schema_type="NO_TEST")
    else:
        delete_if_exists(arcpy, out_fc)
        arcpy.management.CopyFeatures(source, out_fc)
    return out_fc
