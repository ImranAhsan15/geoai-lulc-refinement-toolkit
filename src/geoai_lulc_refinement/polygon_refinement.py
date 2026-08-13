from ._arcgis import require_arcpy
from .validation import require, positive
from ._paths import timestamp, workspace_path, add_field_if_missing, delete_if_exists

def _raster_to_clean_polygons(
    arcpy,
    in_raster,
    scratch,
    tag,
    *,
    gridcode_query="gridcode <> 0",
    fill_gap_area=None,
    simplify_tolerance=None,
    smooth_tolerance=None,
    min_area=None,
):
    copied = workspace_path(scratch, f"{tag}_copy")
    raw_poly = workspace_path(scratch, f"{tag}_raw_poly")
    selected = workspace_path(scratch, f"{tag}_selected")
    simplified = workspace_path(scratch, f"{tag}_simplified")
    smoothed = workspace_path(scratch, f"{tag}_smoothed")

    arcpy.management.CopyRaster(in_raster, copied)
    arcpy.conversion.RasterToPolygon(copied, raw_poly, simplify="NO_SIMPLIFY")
    selected_result = arcpy.conversion.ExportFeatures(raw_poly, selected, gridcode_query)
    current = selected_result.getOutput(0) if hasattr(selected_result, "getOutput") else selected

    if fill_gap_area:
        arcpy.topographic.FillGaps(current, str(fill_gap_area))

    if simplify_tolerance:
        arcpy.cartography.SimplifyPolygon(
            current,
            simplified,
            algorithm="POINT_REMOVE",
            tolerance=simplify_tolerance,
        )
        current = simplified

    if smooth_tolerance:
        arcpy.cartography.SmoothPolygon(
            current,
            smoothed,
            algorithm="PAEK",
            tolerance=smooth_tolerance,
        )
        current = smoothed

    if min_area is not None:
        lyr = arcpy.management.MakeFeatureLayer(current, f"{tag}_area_lyr").getOutput(0)
        try:
            arcpy.management.SelectLayerByAttribute(
                lyr,
                "NEW_SELECTION",
                f"{arcpy.AddFieldDelimiters(lyr, 'Shape_Area')} >= {float(min_area)}",
            )
            area_filtered = workspace_path(scratch, f"{tag}_area_filtered")
            arcpy.management.CopyFeatures(lyr, area_filtered)
            current = area_filtered
        finally:
            arcpy.management.Delete(lyr)
    return current


def RefineHydrography(
    in_raster,
    out_workspace,
    *,
    scratch_workspace=None,
    output_name="H_Hydrography_A",
    smooth_tolerance="1 Meters",
    min_area=20,
    fill_gap_area="20",
    append=False,
):
    """Refine classified hydrography raster into cleaned water polygons."""
    tool = "RefineHydrography"
    arcpy = require_arcpy()
    require(in_raster, "in_raster", tool)
    require(out_workspace, "out_workspace", tool)
    min_area = positive(min_area, "min_area", tool, allow_zero=True)
    scratch = scratch_workspace or arcpy.env.scratchGDB
    require(scratch, "scratch_workspace", tool)
    arcpy.env.overwriteOutput = True

    tag = f"hydro_{timestamp()}"
    cleaned = _raster_to_clean_polygons(
        arcpy,
        in_raster,
        scratch,
        tag,
        gridcode_query="gridcode <> 0",
        fill_gap_area=fill_gap_area,
        smooth_tolerance=smooth_tolerance,
        min_area=min_area,
    )

    add_field_if_missing(arcpy, cleaned, "ClassName", "TEXT", field_length=50)
    add_field_if_missing(arcpy, cleaned, "Hydrography_Subtype", "SHORT")
    add_field_if_missing(arcpy, cleaned, "FCode", "TEXT", field_length=20)
    with arcpy.da.UpdateCursor(cleaned, ["ClassName", "Hydrography_Subtype", "FCode"]) as cur:
        for row in cur:
            row[0] = "Hydrography"
            row[1] = 1
            row[2] = "HA0000"
            cur.updateRow(row)

    out_fc = workspace_path(out_workspace, output_name)
    if append and arcpy.Exists(out_fc):
        arcpy.management.Append(cleaned, out_fc, schema_type="NO_TEST")
    else:
        delete_if_exists(arcpy, out_fc)
        arcpy.management.CopyFeatures(cleaned, out_fc)
    return out_fc
