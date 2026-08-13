import geoai_lulc_refinement as glr

# Refine one multi-class LULC segmentation raster, then update the result
# with trusted independently refined pond, road and building layers.
clean_lulc = glr.RefineLULC(
    lulc_raster=r"C:\GIS\AFE.gdb\Single_LULC_Model_Output",
    out_workspace=r"C:\GIS\Final_LULC.gdb",
    output_name="Refined_LULC_A",
    scratch_workspace=r"C:\GIS\Scratch.gdb",

    # Use a class-code or class-name field from the raster attribute table.
    raster_class_field="ClassCode",
    polygon_class_field="ClassCode",

    # Your researched cleaning thresholds.
    min_area_boundary=500,
    min_area_no_boundary=300,
    min_part_area=200,
    smooth_tolerance="5 Meters",

    # Trusted individual layers update the LULC one by one.
    pond_layer=r"C:\GIS\Individual.gdb\Pond_A",
    road_layer=r"C:\GIS\Individual.gdb\Road_A",
    building_layer=r"C:\GIS\Individual.gdb\Building_A",

    pond_class_value="Pond",
    road_class_value="Road",
    building_class_value="Building",
)

print(clean_lulc)
