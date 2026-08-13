# Workflow

## Single-class refinement

```python
import geoai_lulc_refinement as glr

glr.RefineClass(
    prediction=prediction,
    class_type="HYDROGRAPHY",
    out_workspace=individual_gdb,
    scratch_workspace=scratch_gdb,
)
```

## Complete LULC workflow

```python
glr.RefineClass(building_prediction, "BUILDING", individual_gdb, scratch_workspace=scratch_gdb)
glr.RefineClass(road_prediction, "ROAD_TRACK", individual_gdb, scratch_workspace=scratch_gdb)
glr.RefineClass(rail_prediction, "RAILWAY", individual_gdb, scratch_workspace=scratch_gdb)
glr.RefineClass(hydro_prediction, "HYDROGRAPHY", individual_gdb, scratch_workspace=scratch_gdb)
glr.RefineClass(vegetation_prediction, "VEGETATION", individual_gdb, scratch_workspace=scratch_gdb)

glr.BuildLULC(
    individual_workspace=individual_gdb,
    final_workspace=final_gdb,
    scratch_workspace=scratch_gdb,
)
```

## Legacy tools

Original `.atbx`, `.pyt`, Python scripts and available documentation are preserved in `legacy_tools/` for provenance.


## Single LULC model refinement

```python
import geoai_lulc_refinement as glr

glr.RefineLULC(
    lulc_raster=single_lulc_prediction,
    out_workspace=final_gdb,
    output_name="Refined_LULC_A",
    scratch_workspace=scratch_gdb,
    raster_class_field="ClassCode",
    polygon_class_field="ClassCode",
    min_area_boundary=500,
    min_area_no_boundary=300,
    min_part_area=200,
    smooth_tolerance="5 Meters",
    pond_layer=clean_pond,
    road_layer=clean_road,
    building_layer=clean_buildings,
)
```
