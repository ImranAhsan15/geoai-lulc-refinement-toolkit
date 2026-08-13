import geoai_lulc_refinement as glr

# Example: refine only road/track segmentation output.
result = glr.RefineClass(
    prediction=r"C:\GIS\AFE.gdb\RoadTrack_Prediction",
    class_type="ROAD_TRACK",
    out_workspace=r"C:\GIS\AFE_Individual.gdb",
    scratch_workspace=r"C:\GIS\Scratch.gdb",
    simplify_polygon_tolerance="2 Meters",
    smooth_polygon_tolerance="1 Meters",
    simplify_line_tolerance="2 Meters",
    smooth_line_tolerance="1 Meters",
    delete_short_lines_below=20,
)

print(result)
