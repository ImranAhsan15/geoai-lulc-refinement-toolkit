import geoai_lulc_refinement as glr

prediction = glr.RunSegmentationInference(
    in_raster=r"C:\GIS\Image.tif",
    model_definition=r"C:\GIS\Models\roadtrack.dlpk",
    class_type="ROAD_TRACK",
    out_workspace=r"C:\GIS\AFE.gdb",
)

cleaned = glr.RefineClass(
    prediction=prediction,
    class_type="ROAD_TRACK",
    out_workspace=r"C:\GIS\AFE_Individual.gdb",
    scratch_workspace=r"C:\GIS\Scratch.gdb",
)

print(cleaned)
