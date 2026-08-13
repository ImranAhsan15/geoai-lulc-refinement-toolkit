"""Dangling road-line cleanup utility."""

from ._arcgis import require_arcpy
from .validation import require, positive
from ._paths import timestamp, workspace_path, delete_if_exists


def _chunked(values, size=900):
    values = list(values)
    for i in range(0, len(values), size):
        yield values[i:i + size]


def DeleteDangles(
    in_lines,
    out_lines,
    *,
    max_dangle_length=20,
    scratch_workspace=None,
):
    """Delete dangling line features shorter than a user threshold.

    The tool creates DANGLE endpoint points with FeatureVerticesToPoints,
    identifies source line OIDs through ORIG_FID, and deletes only the lines
    whose total length is less than or equal to max_dangle_length. Longer
    dangling lines are kept because they may be valid cul-de-sacs, tracks or
    incomplete but meaningful roads.
    """
    tool = "DeleteDangles"
    arcpy = require_arcpy()
    require(in_lines, "in_lines", tool)
    require(out_lines, "out_lines", tool)
    max_len = positive(max_dangle_length, "max_dangle_length", tool, allow_zero=True)
    scratch = scratch_workspace or arcpy.env.scratchGDB
    require(scratch, "scratch_workspace", tool)
    arcpy.env.overwriteOutput = True

    if max_len <= 0:
        delete_if_exists(arcpy, out_lines)
        arcpy.management.CopyFeatures(in_lines, out_lines)
        return out_lines

    tag = f"dangles_{timestamp()}"
    working = workspace_path(scratch, f"{tag}_working")
    dangle_points = workspace_path(scratch, f"{tag}_points")
    delete_if_exists(arcpy, working)
    arcpy.management.CopyFeatures(in_lines, working)

    arcpy.management.FeatureVerticesToPoints(working, dangle_points, "DANGLE")
    dangle_oids = set()
    if arcpy.Exists(dangle_points) and int(arcpy.management.GetCount(dangle_points)[0]) > 0:
        with arcpy.da.SearchCursor(dangle_points, ["ORIG_FID"]) as cur:
            for (orig_fid,) in cur:
                if orig_fid is not None:
                    dangle_oids.add(int(orig_fid))

    if dangle_oids:
        desc = arcpy.Describe(working)
        oid_field = desc.OIDFieldName
        to_delete = []
        with arcpy.da.SearchCursor(working, [oid_field, "SHAPE@LENGTH"]) as cur:
            for oid, length in cur:
                if int(oid) in dangle_oids and float(length or 0) <= max_len:
                    to_delete.append(int(oid))

        if to_delete:
            layer = arcpy.management.MakeFeatureLayer(working, f"{tag}_delete_lyr").getOutput(0)
            try:
                for chunk in _chunked(to_delete):
                    sql = f"{arcpy.AddFieldDelimiters(layer, oid_field)} IN (" + ",".join(map(str, chunk)) + ")"
                    arcpy.management.SelectLayerByAttribute(layer, "ADD_TO_SELECTION", sql)
                arcpy.management.DeleteFeatures(layer)
            finally:
                arcpy.management.Delete(layer)

    delete_if_exists(arcpy, out_lines)
    arcpy.management.CopyFeatures(working, out_lines)
    return out_lines
