CLASS_BUILDING = "BUILDING"
CLASS_ROAD_TRACK = "ROAD_TRACK"
CLASS_RAILWAY = "RAILWAY"
CLASS_HYDROGRAPHY = "HYDROGRAPHY"
CLASS_POND = "POND"
CLASS_VEGETATION = "VEGETATION"

CLASS_TYPES = {
    CLASS_BUILDING: {
        "label": "Building",
        "input_type": "feature",
        "output": "B_Buildings_A",
        "geometry": "Polygon",
        "class_field": "ClassName",
        "subtype_field": "Building_Subtype",
        "subtype_value": 1,
        "description": "Refines detected building polygons by dissolve, regularization, attribution, and area filtering.",
    },
    CLASS_ROAD_TRACK: {
        "label": "Road / Track",
        "input_type": "raster",
        "output": "T_LandTransportation_A",
        "line_output": "T_LandTransportation_L",
        "geometry": "Polygon + Polyline",
        "subtype_field": "Transportation_Subtype",
        "subtype_value": 1,
        "description": "Converts classified transportation rasters into cleaned polygons and centerlines.",
    },
    CLASS_RAILWAY: {
        "label": "Railway",
        "input_type": "raster",
        "output": "T_LandTransportation_A",
        "line_output": "T_LandTransportation_L",
        "geometry": "Polygon + Polyline",
        "subtype_field": "Transportation_Subtype",
        "subtype_value": 5,
        "description": "Converts classified railway rasters into smoothed rail polygons and linework.",
    },
    CLASS_HYDROGRAPHY: {
        "label": "Hydrography",
        "input_type": "raster",
        "output": "H_Hydrography_A",
        "geometry": "Polygon",
        "subtype_field": "Hydrography_Subtype",
        "subtype_value": 1,
        "description": "Converts classified hydrography rasters into cleaned waterbody polygons.",
    },

    CLASS_POND: {
        "label": "Pond",
        "input_type": "raster",
        "output": "P_Pond_A",
        "geometry": "Polygon",
        "class_field": "ClassName",
        "description": "Refines pond segmentation raster into dissolved singlepart pond polygons with small parts removed.",
    },
    CLASS_VEGETATION: {
        "label": "Vegetation",
        "input_type": "raster",
        "outputs": ["V_Vegetation_A", "V_Forest_A", "V_Miscellaneous_A"],
        "geometry": "Polygon",
        "subtype_field": "Vegetation_Subtype",
        "description": "Converts vegetation classification rasters into thematic vegetation polygons.",
    },
}

DEFAULT_VEGETATION_MAP = {
    1: ("VA2060", 6, "Paddy"),
    2: ("VA1060", 3, "OilPalm"),
    3: ("VA2060", 6, "Paddy"),
    4: ("VC1110", 2, "Grass"),
    5: ("VB0000", 1, "Forest"),
}

DEFAULT_RECLASS_VEGETATION = {
    1: 1, 2: 1, 3: 2, 4: 2, 5: 5, 6: 5,
    7: 3, 8: 3, 9: 3, 10: 4, 11: 1, 12: 1,
}

DEFAULT_FINAL_NAMES = {
    CLASS_BUILDING: "B_Buildings_A",
    CLASS_ROAD_TRACK: "T_LandTransportation_A",
    CLASS_RAILWAY: "T_LandTransportation_A",
    CLASS_HYDROGRAPHY: "H_Hydrography_A",
    CLASS_POND: "P_Pond_A",
    CLASS_VEGETATION: "V_Vegetation_A",
}

DEFAULT_TOPO_DATASET = "Topo"

def ListClassTypes():
    return list(CLASS_TYPES)

def DescribeClass(class_type):
    from .validation import choice
    ct = choice(class_type, "class_type", set(CLASS_TYPES), "DescribeClass")
    return dict(CLASS_TYPES[ct])
