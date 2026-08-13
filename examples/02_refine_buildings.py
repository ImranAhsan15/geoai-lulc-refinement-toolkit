import geoai_lulc_refinement as glr

buildings = glr.RefineBuildings(
    in_features=r"C:\GIS\AFE.gdb\Detected_Buildings",
    out_workspace=r"C:\GIS\AFE_Individual.gdb",
    scratch_workspace=r"C:\GIS\Scratch.gdb",
    min_area=20,
    regularize=True,
    regularize_tolerance=2,
)

print(buildings)
