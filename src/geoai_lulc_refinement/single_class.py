"""Shared single-class raster-to-polygon refinement helpers."""

from ._arcgis import require_arcpy
from .validation import require, ParameterValidationError
from ._paths import timestamp, workspace_path, delete_if_exists, add_field_if_missing


def _normalize_values(values):
    if values is None:
        return []
    if isinstance(values, (str, int, float)):
        return [values]
    return list(values)


def _sql_value(value):
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def _build_value_sql(field_name, *, include_values=None, exclude_values=None):
    """Pure SQL builder used by raster class/background filtering."""
    includes = _normalize_values(include_values)
    excludes = _normalize_values(exclude_values)
    clauses = []
    if includes:
        clauses.append(f"{field_name} IN (" + ", ".join(_sql_value(v) for v in includes) + ")")
    if excludes:
        clauses.append(f"{field_name} NOT IN (" + ", ".join(_sql_value(v) for v in excludes) + ")")
    return " AND ".join(clauses) if clauses else None


def _detect_polygon_value_field(arcpy, dataset, preferred=None):
    existing = {f.name for f in arcpy.ListFields(dataset)}
    candidates = []
    if preferred:
        candidates.append(preferred)
    candidates.extend(["gridcode", "Gridcode", "GRIDCODE", "ClassCode", "ClassName", "Value", "VALUE"])
    for field in candidates:
        if field in existing:
            return field
    raise ParameterValidationError(
        "Single-class refinement could not identify the raster-to-polygon class field. "
        "Provide polygon_class_field explicitly."
    )


def RasterToSingleClassPolygons(
    in_raster,
    out_workspace,
    *,
    scratch_workspace=None,
    output_name="single_class_polygon",
    raster_class_field="Value",
    polygon_class_field=None,
    class_values=None,
    background_values=(0,),
    simplify=False,
    dissolve=True,
    dissolve_singlepart=True,
):
    """Convert a segmented raster to selected single-class polygon objects.

    The dissolve step intentionally uses no dissolve field and SINGLE_PART by
    default. This dissolves touching cells of the selected class but does not
    create one multipart feature for the whole class; disconnected objects stay
    as individual features.
    """
    tool = "RasterToSingleClassPolygons"
    arcpy = require_arcpy()
    require(in_raster, "in_raster", tool)
    require(out_workspace, "out_workspace", tool)
    scratch = scratch_workspace or arcpy.env.scratchGDB
    require(scratch, "scratch_workspace", tool)
    arcpy.env.overwriteOutput = True

    tag = f"single_{timestamp()}"
    raw_polygon = workspace_path(scratch, f"{tag}_raw_polygon")
    selected = workspace_path(scratch, f"{tag}_selected")
    dissolved = workspace_path(scratch, f"{tag}_dissolved")
    out_fc = workspace_path(out_workspace, output_name)

    arcpy.conversion.RasterToPolygon(
        in_raster,
        raw_polygon,
        simplify="SIMPLIFY" if simplify else "NO_SIMPLIFY",
        raster_field=raster_class_field,
        create_multipart_features="SINGLE_OUTER_PART",
    )
    value_field = _detect_polygon_value_field(arcpy, raw_polygon, polygon_class_field or raster_class_field)
    sql = _build_value_sql(value_field, include_values=class_values, exclude_values=background_values)

    layer = arcpy.management.MakeFeatureLayer(raw_polygon, f"{tag}_selected_lyr").getOutput(0)
    try:
        if sql:
            arcpy.management.SelectLayerByAttribute(layer, "NEW_SELECTION", sql)
        else:
            arcpy.management.SelectLayerByAttribute(layer, "CLEAR_SELECTION")
        arcpy.management.CopyFeatures(layer, selected)
    finally:
        arcpy.management.Delete(layer)

    source = selected
    if dissolve:
        arcpy.management.Dissolve(
            selected,
            dissolved,
            dissolve_field=None,
            statistics_fields=None,
            multi_part="SINGLE_PART" if dissolve_singlepart else "MULTI_PART",
            unsplit_lines="DISSOLVE_LINES",
        )
        source = dissolved

    delete_if_exists(arcpy, out_fc)
    arcpy.management.CopyFeatures(source, out_fc)
    return out_fc
