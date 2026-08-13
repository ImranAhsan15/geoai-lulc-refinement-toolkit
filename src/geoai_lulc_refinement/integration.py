from pathlib import Path
from ._arcgis import require_arcpy
from .validation import require, validate_topology_rule
from ._paths import workspace_path, delete_if_exists
from .schema import DEFAULT_TOPO_DATASET

DEFAULT_CONFLICT_RULES = [
    {
        "name": "transportation_surface_minus_buildings",
        "source": "T_LandTransportation_A",
        "erase": "B_Buildings_A",
        "target": "T_LandTransportation_A",
        "where": "Transportation_Subtype IN (1, 4)",
    },
    {
        "name": "vegetation_minus_hydrography",
        "source": "V_Vegetation_A",
        "erase": "H_Hydrography_A",
        "target": "V_Vegetation_A",
    },
    {
        "name": "forest_minus_hydrography",
        "source": "V_Forest_A",
        "erase": "H_Hydrography_A",
        "target": "V_Forest_A",
    },
    {
        "name": "miscellaneous_vegetation_minus_hydrography",
        "source": "V_Miscellaneous_A",
        "erase": "H_Hydrography_A",
        "target": "V_Miscellaneous_A",
    },
]

def _fc(workspace, name, dataset=None):
    if dataset:
        return str(Path(workspace) / dataset / name)
    return str(Path(workspace) / name)

def _replace_features(arcpy, source, target):
    if arcpy.Exists(target):
        layer = arcpy.management.MakeFeatureLayer(target, "glr_replace_target").getOutput(0)
        try:
            if int(arcpy.management.GetCount(layer)[0]) > 0:
                arcpy.management.DeleteFeatures(layer)
        finally:
            arcpy.management.Delete(layer)
        arcpy.management.Append(source, target, schema_type="NO_TEST")
    else:
        arcpy.management.CopyFeatures(source, target)

def BuildLULC(
    individual_workspace,
    final_workspace,
    scratch_workspace,
    *,
    final_dataset=DEFAULT_TOPO_DATASET,
    conflict_rules=None,
    append_remaining=True,
):
    """
    Build a GIS-ready LULC geodatabase from individually refined class outputs.

    The default rules preserve the source workflow idea:
    - road/track surfaces are erased by buildings;
    - vegetation classes are erased by hydrography;
    - hydrography, transportation lines and building layers are appended/replaced.
    """
    tool = "BuildLULC"
    arcpy = require_arcpy()
    require(individual_workspace, "individual_workspace", tool)
    require(final_workspace, "final_workspace", tool)
    require(scratch_workspace, "scratch_workspace", tool)
    conflict_rules = DEFAULT_CONFLICT_RULES if conflict_rules is None else conflict_rules
    conflict_rules = [validate_topology_rule(r, i) for i, r in enumerate(conflict_rules, 1)]

    arcpy.env.overwriteOutput = True
    outputs = {}

    for i, rule in enumerate(conflict_rules, 1):
        source_fc = _fc(individual_workspace, rule["source"])
        erase_fc = _fc(individual_workspace, rule["erase"])
        target_fc = _fc(final_workspace, rule["target"], final_dataset)
        scratch_fc = _fc(scratch_workspace, f"rule_{i}_{rule['target']}_erase")

        source_for_erase = source_fc
        if rule.get("where"):
            layer = arcpy.management.MakeFeatureLayer(source_fc, f"glr_rule_{i}_source", rule["where"]).getOutput(0)
            selected = _fc(scratch_workspace, f"rule_{i}_{rule['target']}_selected")
            arcpy.management.CopyFeatures(layer, selected)
            arcpy.management.Delete(layer)
            source_for_erase = selected

        arcpy.analysis.Erase(source_for_erase, erase_fc, scratch_fc)
        _replace_features(arcpy, scratch_fc, target_fc)
        outputs[rule.get("name", f"rule_{i}")] = target_fc

    if append_remaining:
        passthrough = [
            ("H_Hydrography_A", "H_Hydrography_A"),
            ("T_LandTransportation_L", "T_LandTransportation_L"),
            ("B_Buildings_A", "B_Buildings_A"),
        ]
        for src_name, target_name in passthrough:
            src = _fc(individual_workspace, src_name)
            target = _fc(final_workspace, target_name, final_dataset)
            if arcpy.Exists(src):
                _replace_features(arcpy, src, target)
                outputs[target_name] = target

    return outputs
