
"""Single-model LULC segmentation refinement workflow.

This module implements the researched post-segmentation sequence:

1. Convert a single LULC segmentation raster to polygons with simplification.
2. Dissolve polygons class-wise using a user-supplied class/name/code field.
3. Eliminate small polygons by longest shared boundary.
4. Eliminate remaining small polygons by largest neighboring area.
5. Eliminate small polygon parts/holes.
6. Smooth polygons while resolving topology errors.
7. Update the final LULC with trusted pond, road and building layers in order.
"""

from pathlib import Path

from ._arcgis import require_arcpy
from .validation import require, positive, choice, ParameterValidationError
from ._paths import timestamp, workspace_path, add_field_if_missing, delete_if_exists

TRUSTED_UPDATE_ORDER = ("POND", "ROAD", "BUILDING")

DEFAULT_TRUSTED_CLASS_VALUES = {
    "POND": "Pond",
    "ROAD": "Road",
    "BUILDING": "Building",
}

def _quote(value):
    if value is None:
        return "None"
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, (int, float)):
        return str(value)
    return repr(str(value))

def _field_names(arcpy, dataset):
    return {field.name for field in arcpy.ListFields(dataset)}

def _detect_class_field(arcpy, dataset, preferred=None):
    fields = _field_names(arcpy, dataset)
    candidates = []
    if preferred:
        candidates.append(preferred)
    candidates.extend([
        "ClassName", "class_name", "CLASS_NAME", "Class", "CLASS",
        "ClassCode", "class_code", "CLASS_CODE", "gridcode", "Gridcode",
        "GRIDCODE", "Value", "VALUE", "OID",
    ])
    for candidate in candidates:
        if candidate in fields:
            return candidate
    raise ParameterValidationError(
        "RefineLULC: could not identify a class field in the polygon output. "
        "Provide 'polygon_class_field' explicitly."
    )

def _selected_count(arcpy, layer):
    try:
        return int(arcpy.management.GetCount(layer)[0])
    except Exception:
        return 0

def _eliminate_small_polygons(arcpy, in_features, out_features, area_threshold, method, tag):
    """Eliminate selected small polygons by LENGTH or AREA neighbor rule."""
    if area_threshold is None or float(area_threshold) <= 0:
        arcpy.management.CopyFeatures(in_features, out_features)
        return out_features

    layer = arcpy.management.MakeFeatureLayer(in_features, f"{tag}_{method.lower()}_lyr").getOutput(0)
    try:
        area_field = "Shape_Area"
        # Most geodatabase polygon layers expose Shape_Area. If a user's
        # source does not, ArcGIS will raise a clear geoprocessing error.
        sql = f"{arcpy.AddFieldDelimiters(layer, area_field)} < {float(area_threshold)}"
        arcpy.management.SelectLayerByAttribute(layer, "NEW_SELECTION", sql)
        if _selected_count(arcpy, layer) > 0:
            arcpy.management.Eliminate(layer, out_features, method)
        else:
            arcpy.management.CopyFeatures(in_features, out_features)
    finally:
        arcpy.management.Delete(layer)
    return out_features

def _eliminate_small_parts(arcpy, in_features, out_features, part_area_threshold, tag):
    if part_area_threshold is None or float(part_area_threshold) <= 0:
        arcpy.management.CopyFeatures(in_features, out_features)
        return out_features
    arcpy.management.EliminatePolygonPart(
        in_features,
        out_features,
        condition="AREA",
        part_area=f"{float(part_area_threshold)} SquareMeters",
        part_area_percent=0,
        part_option="ANY",
    )
    return out_features

def _smooth_topology_safe(arcpy, in_features, out_features, tolerance):
    if tolerance in (None, "", 0, "0"):
        arcpy.management.CopyFeatures(in_features, out_features)
        return out_features
    arcpy.cartography.SmoothPolygon(
        in_features,
        out_features,
        algorithm="PAEK",
        tolerance=tolerance,
        endpoint_option="FIXED_ENDPOINT",
        error_option="RESOLVE_ERRORS",
    )
    return out_features

def _standardize_trusted_layer(
    arcpy,
    in_features,
    out_features,
    *,
    class_field,
    class_value,
    source_field=None,
    source_value=None,
):
    arcpy.management.CopyFeatures(in_features, out_features)
    add_field_if_missing(arcpy, out_features, class_field, "TEXT", field_length=80)
    add_field_if_missing(arcpy, out_features, "GLR_SOURCE", "TEXT", field_length=40)
    arcpy.management.CalculateField(out_features, class_field, _quote(class_value), "PYTHON3")
    arcpy.management.CalculateField(out_features, "GLR_SOURCE", _quote(source_value or class_value), "PYTHON3")
    if source_field and source_field != class_field and source_field in _field_names(arcpy, out_features):
        # Preserve a user-supplied trusted source field when the schema has it.
        pass
    return out_features

def _erase_and_merge_trusted(
    arcpy,
    current_lulc,
    trusted_layer,
    out_features,
    scratch_workspace,
    tag,
    class_field,
    class_value,
    update_name,
):
    """Erase current LULC by trusted layer and merge trusted layer back."""
    if not trusted_layer or not arcpy.Exists(trusted_layer):
        arcpy.management.CopyFeatures(current_lulc, out_features)
        return out_features

    erased = workspace_path(scratch_workspace, f"{tag}_{update_name.lower()}_erased")
    trusted_std = workspace_path(scratch_workspace, f"{tag}_{update_name.lower()}_trusted")
    arcpy.analysis.Erase(current_lulc, trusted_layer, erased)
    _standardize_trusted_layer(
        arcpy,
        trusted_layer,
        trusted_std,
        class_field=class_field,
        class_value=class_value,
        source_value=update_name,
    )
    delete_if_exists(arcpy, out_features)
    arcpy.management.Merge([erased, trusted_std], out_features)
    return out_features

def _normalize_trusted_updates(
    pond_layer=None,
    road_layer=None,
    building_layer=None,
    *,
    pond_class_value=None,
    road_class_value=None,
    building_class_value=None,
    trusted_updates=None,
):
    """Return ordered trusted update dictionaries.

    This helper is pure-Python so it can be tested without ArcPy. User-supplied
    trusted_updates are appended after the canonical pond -> road -> building
    sequence unless they use the same update name, in which case the explicit
    dictionary replaces the default one.
    """
    base = []
    if pond_layer:
        base.append({"name": "POND", "layer": pond_layer, "class_value": pond_class_value or DEFAULT_TRUSTED_CLASS_VALUES["POND"]})
    if road_layer:
        base.append({"name": "ROAD", "layer": road_layer, "class_value": road_class_value or DEFAULT_TRUSTED_CLASS_VALUES["ROAD"]})
    if building_layer:
        base.append({"name": "BUILDING", "layer": building_layer, "class_value": building_class_value or DEFAULT_TRUSTED_CLASS_VALUES["BUILDING"]})

    if trusted_updates:
        if not isinstance(trusted_updates, (list, tuple)):
            raise ParameterValidationError("RefineLULC: trusted_updates must be a list of dictionaries.")
        by_name = {u["name"].upper(): dict(u) for u in base}
        extras = []
        for i, update in enumerate(trusted_updates, 1):
            if not isinstance(update, dict):
                raise ParameterValidationError(f"RefineLULC: trusted update #{i} must be a dictionary.")
            if "layer" not in update:
                raise ParameterValidationError(f"RefineLULC: trusted update #{i} requires a 'layer'.")
            name = str(update.get("name") or f"TRUSTED_{i}").upper()
            item = {
                "name": name,
                "layer": update["layer"],
                "class_value": update.get("class_value", name.title()),
            }
            if name in by_name:
                by_name[name] = item
            else:
                extras.append(item)
        ordered = [by_name[name] for name in TRUSTED_UPDATE_ORDER if name in by_name]
        ordered.extend(extras)
        return ordered
    return base

def RefineLULC(
    lulc_raster,
    out_workspace,
    *,
    output_name="Refined_LULC",
    scratch_workspace=None,
    raster_class_field="Value",
    polygon_class_field=None,
    min_area_boundary=500,
    min_area_no_boundary=300,
    min_part_area=200,
    smooth_tolerance="5 Meters",
    pond_layer=None,
    road_layer=None,
    building_layer=None,
    pond_class_value="Pond",
    road_class_value="Road",
    building_class_value="Building",
    trusted_updates=None,
    create_multipart_features="SINGLE_OUTER_PART",
    max_vertices_per_feature=None,
):
    """Refine a single multi-class LULC segmentation raster.

    Parameters
    ----------
    lulc_raster:
        Segmented LULC raster from a single model. Classes may represent
        vegetation, river, lake, urban built-up, homestead with vegetation,
        agricultural land and other classes.
    out_workspace:
        Geodatabase/feature-dataset where the final LULC feature class is written.
    output_name:
        Name of the final LULC polygon feature class.
    raster_class_field:
        Raster attribute field to send to RasterToPolygon. Use a class code
        or class name field when available.
    polygon_class_field:
        Class field to dissolve after polygon conversion. If omitted, the
        function tries raster_class_field, gridcode/GRIDCODE, ClassName and
        common variants.
    min_area_boundary:
        First elimination threshold. Small polygons are merged into the
        neighbor with the longest shared boundary.
    min_area_no_boundary:
        Second elimination threshold. Remaining small polygons are merged
        into the neighbor with the largest area.
    min_part_area:
        Small interior parts/holes below this area are removed.
    smooth_tolerance:
        PAEK smoothing tolerance with topology-error resolution.
    pond_layer, road_layer, building_layer:
        Trusted independently refined layers that update/overwrite the LULC
        after polygon refinement, in this order: pond -> road -> building.
    trusted_updates:
        Optional list of additional or replacement trusted update dictionaries,
        each with keys: layer, name, class_value.

    Returns
    -------
    str
        Path to the final refined LULC feature class.
    """
    tool = "RefineLULC"
    arcpy = require_arcpy()
    require(lulc_raster, "lulc_raster", tool)
    require(out_workspace, "out_workspace", tool)
    require(output_name, "output_name", tool)
    min_area_boundary = positive(min_area_boundary, "min_area_boundary", tool, allow_zero=True)
    min_area_no_boundary = positive(min_area_no_boundary, "min_area_no_boundary", tool, allow_zero=True)
    min_part_area = positive(min_part_area, "min_part_area", tool, allow_zero=True)
    scratch = scratch_workspace or arcpy.env.scratchGDB
    require(scratch, "scratch_workspace", tool)

    arcpy.env.overwriteOutput = True
    tag = f"lulc_{timestamp()}"

    raw_polygon = workspace_path(scratch, f"{tag}_raw_polygon")
    dissolved = workspace_path(scratch, f"{tag}_class_dissolved")
    eliminated_boundary = workspace_path(scratch, f"{tag}_eliminate_boundary")
    eliminated_area = workspace_path(scratch, f"{tag}_eliminate_area")
    parts_removed = workspace_path(scratch, f"{tag}_parts_removed")
    smoothed = workspace_path(scratch, f"{tag}_smoothed")
    final_output = workspace_path(out_workspace, output_name)

    # Raster to polygon with simplification enabled, as specified by the methodology.
    kwargs = {}
    if max_vertices_per_feature:
        kwargs["max_vertices_per_feature"] = max_vertices_per_feature
    arcpy.conversion.RasterToPolygon(
        lulc_raster,
        raw_polygon,
        simplify="SIMPLIFY",
        raster_field=raster_class_field,
        create_multipart_features=create_multipart_features,
        **kwargs,
    )

    class_field = _detect_class_field(arcpy, raw_polygon, polygon_class_field or raster_class_field)

    # Class-wise dissolve. SINGLE_PART keeps the later elimination/smoothing stages
    # predictable and avoids multipart sliver retention.
    arcpy.management.Dissolve(
        raw_polygon,
        dissolved,
        dissolve_field=[class_field],
        statistics_fields=None,
        multi_part="SINGLE_PART",
        unsplit_lines="DISSOLVE_LINES",
    )

    class_field = _detect_class_field(arcpy, dissolved, class_field)

    _eliminate_small_polygons(
        arcpy,
        dissolved,
        eliminated_boundary,
        min_area_boundary,
        "LENGTH",
        tag,
    )
    _eliminate_small_polygons(
        arcpy,
        eliminated_boundary,
        eliminated_area,
        min_area_no_boundary,
        "AREA",
        tag,
    )
    _eliminate_small_parts(arcpy, eliminated_area, parts_removed, min_part_area, tag)
    _smooth_topology_safe(arcpy, parts_removed, smoothed, smooth_tolerance)

    updates = _normalize_trusted_updates(
        pond_layer,
        road_layer,
        building_layer,
        pond_class_value=pond_class_value,
        road_class_value=road_class_value,
        building_class_value=building_class_value,
        trusted_updates=trusted_updates,
    )

    current = smoothed
    for i, update in enumerate(updates, 1):
        next_fc = workspace_path(scratch, f"{tag}_trusted_update_{i}_{update['name'].lower()}")
        current = _erase_and_merge_trusted(
            arcpy,
            current,
            update["layer"],
            next_fc,
            scratch,
            tag,
            class_field,
            update.get("class_value", update["name"].title()),
            update["name"],
        )

    delete_if_exists(arcpy, final_output)
    arcpy.management.CopyFeatures(current, final_output)
    return final_output
