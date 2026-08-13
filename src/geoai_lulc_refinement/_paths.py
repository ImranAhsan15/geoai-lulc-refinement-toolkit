from pathlib import Path
import time
import re

def timestamp():
    return time.strftime("%Y%m%d%H%M%S")

def safe_name(value):
    text = "" if value is None else str(value)
    text = re.sub(r'[^A-Za-z0-9_]+', "_", text).strip("_")
    return text or "output"

def workspace_path(workspace, name):
    return str(Path(workspace) / safe_name(name))

def field_exists(arcpy, dataset, field_name):
    return field_name in {f.name for f in arcpy.ListFields(dataset)}

def add_field_if_missing(arcpy, dataset, field_name, field_type, **kwargs):
    if not field_exists(arcpy, dataset, field_name):
        arcpy.management.AddField(dataset, field_name, field_type, **kwargs)

def delete_if_exists(arcpy, path):
    if path and arcpy.Exists(path):
        arcpy.management.Delete(path)

def copy_or_append(arcpy, in_features, out_features, *, append=False, schema_type="NO_TEST"):
    if append and arcpy.Exists(out_features):
        arcpy.management.Append(in_features, out_features, schema_type=schema_type)
    else:
        delete_if_exists(arcpy, out_features)
        arcpy.management.CopyFeatures(in_features, out_features)
    return out_features


def first_existing_field(arcpy, dataset, candidates):
    existing = {f.name for f in arcpy.ListFields(dataset)}
    for name in candidates:
        if name in existing:
            return name
    return None

def shape_area_sql_field(arcpy, layer_or_dataset):
    return first_existing_field(arcpy, layer_or_dataset, ["Shape_Area", "shape_area", "SHAPE_Area", "AREA", "Area"]) or "Shape_Area"
