import geoai_lulc_refinement as glr

# Road / track: exact researched sequence
road = glr.RefineRoadTrack(
    in_raster=r"C:\GIS\Prediction.gdb\Road_Segmentation",
    out_workspace=r"C:\GIS\Individual.gdb",
    scratch_workspace=r"C:\GIS\Scratch.gdb",
    class_values=[1],               # optional road code; omit to remove background only
    background_values=[0],
    road_buffer_distance="3 Meters",
    smooth_polygon_tolerance="1 Meters",
    simplify_polygon_tolerance="2 Meters",
    extend_length="10 Meters",
    trim_length="10 Meters",
    simplify_line_tolerance="2 Meters",
    smooth_line_tolerance="1 Meters",
    delete_dangle_length=20,
)

# Building: raster -> polygon -> remove background -> dissolve singlepart -> regularize -> eliminate parts
building = glr.RefineBuildings(
    prediction=r"C:\GIS\Prediction.gdb\Building_Segmentation",
    out_workspace=r"C:\GIS\Individual.gdb",
    scratch_workspace=r"C:\GIS\Scratch.gdb",
    class_values=[1],
    background_values=[0],
    regularize_tolerance=2,
    eliminate_part_area=10,
)

# Pond: raster -> polygon -> remove background -> dissolve singlepart -> eliminate parts
pond = glr.RefinePond(
    in_raster=r"C:\GIS\Prediction.gdb\Pond_Segmentation",
    out_workspace=r"C:\GIS\Individual.gdb",
    scratch_workspace=r"C:\GIS\Scratch.gdb",
    class_values=[1],
    background_values=[0],
    eliminate_part_area=20,
)

print(road, building, pond)
