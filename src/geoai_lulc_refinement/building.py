from ._arcgis import require_arcpy
from .validation import require, positive
from ._paths import timestamp, workspace_path, add_field_if_missing, delete_if_exists
from .single_class import RasterToSingleClassPolygons


def _describe_shape_type(arcpy, dataset):
    try:
        return str(arcpy.Describe(dataset).shapeType).lower()
    except Exception:
        return ""


def _is_raster(arcpy, dataset):
    try:
        desc = arcpy.Describe(dataset)
        return str(getattr(desc, "dataType", "")).lower() in {"rasterdataset", "raster layer", "rastercatalog"}
    except Exception:
        return False


def _eliminate_parts(arcpy, in_features, out_features, area):
    if area is None or float(area) <= 0:
        arcpy.management.CopyFeatures(in_features, out_features)
    else:
        arcpy.management.EliminatePolygonPart(
            in_features,
            out_features,
            condition="AREA",
            part_area=f"{float(area)} SquareMeters",
            part_area_percent=0,
            part_option="ANY",
        )
    return out_features


def RefineBuildings(
    prediction,
    out_workspace,
    *,
    scratch_workspace=None,
    output_name="B_Buildings_A",
    raster_class_field="Value",
    polygon_class_field=None,
    class_values=None,
    background_values=(0,),
    min_area=0,
    regularize=True,
    regularize_tolerance=2,
    regularize_precision=0.25,
    eliminate_part_area=10,
    append=False,
):
    """Refine building segmentation output into clean building polygons.

    Methodology: raster-to-polygon if required -> remove background -> dissolve
    single class as SINGLE_PART objects -> regularize building footprints ->
    eliminate small polygon parts/holes -> optional small-area filter.
    """
    tool = "RefineBuildings"
    arcpy = require_arcpy()
    require(prediction, "prediction", tool)
    require(out_workspace, "out_workspace", tool)
    min_area = positive(min_area, "min_area", tool, allow_zero=True)
    eliminate_part_area = positive(eliminate_part_area, "eliminate_part_area", tool, allow_zero=True)
    scratch = scratch_workspace or arcpy.env.scratchGDB
    require(scratch, "scratch_workspace", tool)
    arcpy.env.overwriteOutput = True

    tag = f"building_{timestamp()}"
    selected = workspace_path(scratch, f"{tag}_selected")
    regularized = workspace_path(scratch, f"{tag}_regularized")
    parts_removed = workspace_path(scratch, f"{tag}_parts_removed")
    area_filtered = workspace_path(scratch, f"{tag}_area_filtered")
    out_fc = workspace_path(out_workspace, output_name)

    if _is_raster(arcpy, prediction):
        selected = RasterToSingleClassPolygons(
            prediction,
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
    else:
        # Feature input remains supported for object-detection building polygons.
        arcpy.management.Dissolve(
            prediction,
            selected,
            dissolve_field=None,
            statistics_fields=None,
            multi_part="SINGLE_PART",
            unsplit_lines="DISSOLVE_LINES",
        )

    source = selected
    if regularize:
        arcpy.ddd.RegularizeBuildingFootprint(
            in_features=selected,
            out_feature_class=regularized,
            method="RIGHT_ANGLES_AND_DIAGONALS",
            tolerance=regularize_tolerance,
            densification=None,
            precision=regularize_precision,
            diagonal_penalty=1.5,
            min_radius=0.1,
            max_radius=1000000,
            alignment_feature=None,
            alignment_tolerance=None,
            tolerance_type="DISTANCE",
        )
        source = regularized

    _eliminate_parts(arcpy, source, parts_removed, eliminate_part_area)
    add_field_if_missing(arcpy, parts_removed, "ClassName", "TEXT", field_length=50)
    add_field_if_missing(arcpy, parts_removed, "Building_Subtype", "SHORT")
    with arcpy.da.UpdateCursor(parts_removed, ["ClassName", "Building_Subtype"]) as cur:
        for row in cur:
            row[0] = "Building"
            row[1] = 1
            cur.updateRow(row)

    source = parts_removed
    if min_area and float(min_area) > 0:
        layer = arcpy.management.MakeFeatureLayer(parts_removed, f"{tag}_area_lyr").getOutput(0)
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
