from ._arcgis import require_arcpy
from .validation import require, positive
from ._paths import timestamp, workspace_path, add_field_if_missing, delete_if_exists
from .single_class import RasterToSingleClassPolygons
from .dangles import DeleteDangles


def _transportation_core(
    in_raster,
    out_workspace,
    *,
    class_label,
    polygon_output_name,
    line_output_name,
    subtype_value,
    scratch_workspace=None,
    raster_class_field="Value",
    polygon_class_field=None,
    class_values=None,
    background_values=(0,),
    road_buffer_distance="3 Meters",
    smooth_polygon_tolerance="1 Meters",
    simplify_polygon_tolerance="2 Meters",
    extend_length="10 Meters",
    trim_length="10 Meters",
    simplify_line_tolerance="2 Meters",
    smooth_line_tolerance="1 Meters",
    delete_dangle_length=20,
    append=False,
):
    """Core road/rail post-processing following the researched road sequence.

    raster -> polygon -> remove background -> selected class layer -> buffer
    dissolve ALL -> smooth polygon -> simplify polygon -> polygon to centerline
    -> extend -> trim -> simplify line -> smooth line -> delete dangles.
    """
    tool = f"Refine{class_label.replace(' ', '')}"
    arcpy = require_arcpy()
    require(in_raster, "in_raster", tool)
    require(out_workspace, "out_workspace", tool)
    positive(delete_dangle_length, "delete_dangle_length", tool, allow_zero=True)
    scratch = scratch_workspace or arcpy.env.scratchGDB
    require(scratch, "scratch_workspace", tool)
    arcpy.env.overwriteOutput = True

    tag = f"{class_label.lower().replace(' ', '_')}_{timestamp()}"

    selected_polygon = RasterToSingleClassPolygons(
        in_raster,
        scratch,
        scratch_workspace=scratch,
        output_name=f"{tag}_selected_polygon",
        raster_class_field=raster_class_field,
        polygon_class_field=polygon_class_field,
        class_values=class_values,
        background_values=background_values,
        simplify=False,
        dissolve=False,
    )

    buffered = workspace_path(scratch, f"{tag}_buffer_dissolve_all")
    smoothed_poly = workspace_path(scratch, f"{tag}_smooth_polygon")
    simplified_poly = workspace_path(scratch, f"{tag}_simplify_polygon")
    centerline = workspace_path(scratch, f"{tag}_centerline")
    extended_line = workspace_path(scratch, f"{tag}_extended_line")
    trimmed_line = workspace_path(scratch, f"{tag}_trimmed_line")
    simplified_line = workspace_path(scratch, f"{tag}_simplify_line")
    smoothed_line = workspace_path(scratch, f"{tag}_smooth_line")
    dangle_clean_line = workspace_path(scratch, f"{tag}_dangle_clean_line")

    arcpy.analysis.Buffer(
        selected_polygon,
        buffered,
        road_buffer_distance,
        line_side="FULL",
        line_end_type="ROUND",
        dissolve_option="ALL",
    )
    arcpy.cartography.SmoothPolygon(
        buffered,
        smoothed_poly,
        algorithm="PAEK",
        tolerance=smooth_polygon_tolerance,
        endpoint_option="FIXED_ENDPOINT",
        error_option="RESOLVE_ERRORS",
    )
    arcpy.cartography.SimplifyPolygon(
        smoothed_poly,
        simplified_poly,
        algorithm="POINT_REMOVE",
        tolerance=simplify_polygon_tolerance,
        minimum_area="0 SquareMeters",
        error_option="RESOLVE_ERRORS",
    )
    arcpy.topographic.PolygonToCenterline(simplified_poly, centerline)

    # Extend Line and Trim Line modify input features in place.
    arcpy.management.CopyFeatures(centerline, extended_line)
    arcpy.edit.ExtendLine(extended_line, extend_length, "EXTENSION")
    arcpy.management.CopyFeatures(extended_line, trimmed_line)
    arcpy.edit.TrimLine(trimmed_line, trim_length, "DELETE_SHORT")
    arcpy.cartography.SimplifyLine(
        trimmed_line,
        simplified_line,
        algorithm="POINT_REMOVE",
        tolerance=simplify_line_tolerance,
    )
    arcpy.cartography.SmoothLine(
        simplified_line,
        smoothed_line,
        algorithm="PAEK",
        tolerance=smooth_line_tolerance,
    )
    DeleteDangles(
        smoothed_line,
        dangle_clean_line,
        max_dangle_length=delete_dangle_length,
        scratch_workspace=scratch,
    )

    add_field_if_missing(arcpy, simplified_poly, "Transportation_Subtype", "SHORT")
    add_field_if_missing(arcpy, simplified_poly, "ClassName", "TEXT", field_length=50)
    with arcpy.da.UpdateCursor(simplified_poly, ["Transportation_Subtype", "ClassName"]) as cur:
        for row in cur:
            row[0] = int(subtype_value)
            row[1] = class_label
            cur.updateRow(row)

    add_field_if_missing(arcpy, dangle_clean_line, "Transportation_Subtype", "SHORT")
    add_field_if_missing(arcpy, dangle_clean_line, "ClassName", "TEXT", field_length=50)
    with arcpy.da.UpdateCursor(dangle_clean_line, ["Transportation_Subtype", "ClassName"]) as cur:
        for row in cur:
            row[0] = int(subtype_value)
            row[1] = class_label
            cur.updateRow(row)

    out_poly = workspace_path(out_workspace, polygon_output_name)
    out_line = workspace_path(out_workspace, line_output_name)
    if append and arcpy.Exists(out_poly):
        arcpy.management.Append(simplified_poly, out_poly, schema_type="NO_TEST")
    else:
        delete_if_exists(arcpy, out_poly)
        arcpy.management.CopyFeatures(simplified_poly, out_poly)
    if append and arcpy.Exists(out_line):
        arcpy.management.Append(dangle_clean_line, out_line, schema_type="NO_TEST")
    else:
        delete_if_exists(arcpy, out_line)
        arcpy.management.CopyFeatures(dangle_clean_line, out_line)

    return {
        "selected_polygon": selected_polygon,
        "buffer_polygon": out_poly,
        "line": out_line,
    }


def RefineRoadTrack(
    in_raster,
    out_workspace,
    *,
    scratch_workspace=None,
    polygon_output_name="T_LandTransportation_A",
    line_output_name="T_LandTransportation_L",
    transportation_subtype=1,
    **kwargs,
):
    """Refine road/track segmentation raster into road polygons and cleaned centerlines."""
    return _transportation_core(
        in_raster,
        out_workspace,
        class_label="RoadTrack",
        polygon_output_name=polygon_output_name,
        line_output_name=line_output_name,
        subtype_value=transportation_subtype,
        scratch_workspace=scratch_workspace,
        **kwargs,
    )


def RefineRailway(
    in_raster,
    out_workspace,
    *,
    scratch_workspace=None,
    polygon_output_name="T_LandTransportation_A",
    line_output_name="T_LandTransportation_L",
    transportation_subtype=5,
    **kwargs,
):
    """Refine railway segmentation raster using the same centerline-cleaning sequence."""
    return _transportation_core(
        in_raster,
        out_workspace,
        class_label="Railway",
        polygon_output_name=polygon_output_name,
        line_output_name=line_output_name,
        subtype_value=transportation_subtype,
        scratch_workspace=scratch_workspace,
        **kwargs,
    )
