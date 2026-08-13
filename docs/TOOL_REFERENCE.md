# GeoAI LULC Refinement Toolkit - ArcGIS-style Reference v0.3.0


> **Documentation convention.** This reference follows the organization commonly used in ArcGIS Pro geoprocessing help (for example, Summary, Usage, Parameters, Python syntax, Code sample, Environments, and licensing/requirements). It documents independent portfolio software and is not Esri documentation.

## Summary

The GeoAI LULC Refinement Toolkit converts raw segmentation outputs into cleaner thematic GIS layers and an integrated LULC database. It is intended for post-inference refinement rather than model training.

## Public functions

### RefineClass

#### Summary

Runs the correct class-specific post-processing workflow from one public ArcPy-style dispatcher.

#### Syntax

```python
glr.RefineClass(
    prediction,
    class_type,
    out_workspace,
    scratch_workspace=None,
    **kwargs,
)
```

#### Parameters

| Parameter | Required | Description |
|---|---:|---|
| `prediction` | Yes | Raw segmentation output. Buildings expect polygon features; the other classes expect classified rasters. |
| `class_type` | Yes | `BUILDING`, `ROAD_TRACK`, `RAILWAY`, `HYDROGRAPHY`, or `VEGETATION`. |
| `out_workspace` | Yes | Output geodatabase or feature dataset. |
| `scratch_workspace` | No | Scratch workspace for intermediate outputs. |
| `**kwargs` | No | Class-specific tolerances and thresholds. |

#### Example

```python
glr.RefineClass(
    prediction=road_prediction,
    class_type="ROAD_TRACK",
    out_workspace=individual_gdb,
    scratch_workspace=scratch_gdb,
)
```

---

### RefineBuildings

#### Summary

Refines object-detection building polygons.

#### Workflow

```text
Detected polygons -> Dissolve -> Regularize Building Footprint -> attribute fields -> area filter -> B_Buildings_A
```

#### Syntax

```python
glr.RefineBuildings(
    in_features,
    out_workspace,
    scratch_workspace=None,
    output_name="B_Buildings_A",
    min_area=20,
    regularize=True,
    regularize_tolerance=2,
    regularize_precision=0.25,
    append=False,
)
```

---

### RefineRoadTrack

#### Summary

Refines classified road/track raster outputs into transportation polygons and transportation linework.

#### Workflow

```text
Raster -> Polygon -> remove background -> Fill Gaps -> Simplify/Smooth Polygon
       -> estimate width -> Polygon To Centerline -> Simplify/Smooth Line
       -> Extend/Trim/Unsplit -> remove short lines -> Buffer -> transportation outputs
```

#### Syntax

```python
glr.RefineRoadTrack(
    in_raster,
    out_workspace,
    scratch_workspace=None,
    polygon_output_name="T_LandTransportation_A",
    line_output_name="T_LandTransportation_L",
    transportation_subtype=1,
    simplify_polygon_tolerance="2 Meters",
    smooth_polygon_tolerance="1 Meters",
    simplify_line_tolerance="2 Meters",
    smooth_line_tolerance="1 Meters",
    extend_length="10 Meters",
    trim_length="10 Meters",
    delete_short_lines_below=20,
)
```

---

### RefineRailway

#### Summary

Runs the same raster-to-clean-linework logic for railway segmentation outputs, using railway transportation subtype values.

```python
glr.RefineRailway(
    in_raster,
    out_workspace,
    scratch_workspace=None,
)
```

---

### RefineHydrography

#### Summary

Refines classified hydrography rasters into clean waterbody polygons.

#### Workflow

```text
Raster -> Polygon -> remove background -> Smooth Polygon -> area filter -> H_Hydrography_A
```

#### Syntax

```python
glr.RefineHydrography(
    in_raster,
    out_workspace,
    scratch_workspace=None,
    output_name="H_Hydrography_A",
    smooth_tolerance="1 Meters",
    min_area=20,
    fill_gap_area="20",
)
```

---

### RefineVegetation

#### Summary

Refines vegetation classification output into agriculture/vegetation, forest and miscellaneous vegetation feature classes.

#### Syntax

```python
glr.RefineVegetation(
    in_raster,
    out_workspace,
    scratch_workspace=None,
    reclass_map=None,
    vegetation_map=None,
    smooth_tolerance="5 Meters",
    aggregate_distance=None,
)
```

#### Default outputs

| Output group | Feature class |
|---|---|
| agriculture/vegetation | `V_Vegetation_A` |
| forest | `V_Forest_A` |
| miscellaneous | `V_Miscellaneous_A` |

---



### RefineLULC

#### Summary

Refines a single multi-class LULC segmentation raster into a GIS-ready polygon LULC feature class. This function implements the researched methodology: raster-to-polygon with simplification, class-wise dissolve, two-stage small-polygon elimination, polygon-part elimination, topology-safe smoothing and trusted-layer updating using pond, road and building layers.

#### Intended input classes

The LULC raster can contain classes such as vegetation, river, lake, urban built-up area, homestead with vegetation, agricultural land and others. The exact class codes/names remain user-controlled through the raster and polygon class-field parameters.

#### Workflow

```text
Single LULC segmentation raster
        -> Raster To Polygon (SIMPLIFY)
        -> class-wise dissolve
        -> eliminate small polygons by longest shared boundary
        -> eliminate remaining small polygons by largest neighboring area
        -> eliminate small polygon parts / holes
        -> Smooth Polygon with topology-error resolution
        -> update with trusted pond layer
        -> update with trusted road layer
        -> update with trusted building layer
        -> final refined LULC polygon feature class
```

#### Syntax

```python
glr.RefineLULC(
    lulc_raster,
    out_workspace,
    output_name="Refined_LULC",
    scratch_workspace=None,
    raster_class_field="Value",
    polygon_class_field=None,
    min_area_boundary=500,
    min_area_no_boundary=300,
    min_part_area=200,
    smooth_tolerance="5 Meters",
    pond_layer=None,
    road_layer=None,
    building_layer=None,
    pond_class_value="Pond",
    road_class_value="Road",
    building_class_value="Building",
    trusted_updates=None,
)
```

#### Parameters

| Parameter | Required | Description |
|---|---:|---|
| `lulc_raster` | Yes | Single multi-class segmented LULC raster. |
| `out_workspace` | Yes | Output geodatabase or feature dataset. |
| `output_name` | No | Name of the final refined LULC polygon feature class. |
| `scratch_workspace` | No | Workspace for intermediate feature classes. |
| `raster_class_field` | No | Raster attribute field used by Raster To Polygon. Use a class-code or class-name field when available. |
| `polygon_class_field` | No | Class field used for class-wise dissolve after conversion. If omitted, the tool tries common class fields such as class name/code and gridcode. |
| `min_area_boundary` | No | First small-polygon elimination threshold. Polygons below this area are merged using longest shared boundary. |
| `min_area_no_boundary` | No | Second small-polygon elimination threshold. Remaining small polygons are merged by largest neighbor area. |
| `min_part_area` | No | Polygon parts/holes below this area are removed. |
| `smooth_tolerance` | No | Smooth Polygon tolerance. The workflow uses topology-error resolution. |
| `pond_layer` | No | Trusted pond layer used to update/overwrite the LULC. |
| `road_layer` | No | Trusted road layer used to update/overwrite the LULC after pond. |
| `building_layer` | No | Trusted building layer used to update/overwrite the LULC after road. |
| `trusted_updates` | No | Optional list of additional update dictionaries with `layer`, `name` and `class_value`. |

#### Example

```python
clean_lulc = glr.RefineLULC(
    lulc_raster=single_lulc_prediction,
    out_workspace=final_lulc_gdb,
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

### BuildLULC

#### Summary

Builds an integrated LULC geodatabase from individually refined class outputs and applies cross-class conflict handling.

#### Default conflict logic

| Rule | Meaning |
|---|---|
| transportation surface minus buildings | Removes building overlap from road/track polygons. |
| vegetation minus hydrography | Removes water overlap from vegetation. |
| forest minus hydrography | Removes water overlap from forest. |
| miscellaneous vegetation minus hydrography | Removes water overlap from miscellaneous vegetation. |

#### Syntax

```python
glr.BuildLULC(
    individual_workspace,
    final_workspace,
    scratch_workspace,
    final_dataset="Topo",
    conflict_rules=None,
    append_remaining=True,
)
```

---

### RunSegmentationInference

#### Summary

Optional helper for users who also want to run ArcGIS deep-learning inference before refinement. The refinement library itself is model-agnostic and can accept outputs from any segmentation workflow.

```python
glr.RunSegmentationInference(
    in_raster,
    model_definition,
    class_type,
    out_workspace=None,
)
```

## Environments

The package uses ArcGIS Pro/Python 3 and ArcPy. Depending on selected class, the workflow may require Spatial Analyst, Image Analyst, 3D Analyst, Cartography, Topographic Production, Defense Mapping and/or Foundation capabilities.

## Related topics

- post-classification refinement
- semantic-segmentation cleanup
- LULC production
- building-footprint regularization
- transportation centerline extraction
- raster-to-vector conversion
- cross-class conflict resolution


---

## RefineRoadTrack - researched road workflow

### Summary

Refines a road/track segmentation raster into both a cleaned road-surface polygon and cleaned road centerline output.

### Methodology

```text
Segmented raster
  -> Raster To Polygon
  -> remove background / select road class
  -> selected road intermediate polygon
  -> Buffer using user distance with DISSOLVE ALL
  -> Smooth Polygon using user tolerance
  -> Simplify Polygon using user tolerance
  -> Polygon To Centerline
  -> Extend Line using user value
  -> Trim Line using user value
  -> Simplify Line using user tolerance
  -> Smooth Line using user tolerance
  -> Delete Dangles using user max dangle length
```

### Syntax

```python
glr.RefineRoadTrack(
    in_raster,
    out_workspace,
    scratch_workspace=None,
    class_values=None,
    background_values=(0,),
    road_buffer_distance="3 Meters",
    smooth_polygon_tolerance="1 Meters",
    simplify_polygon_tolerance="2 Meters",
    extend_length="10 Meters",
    trim_length="10 Meters",
    simplify_line_tolerance="2 Meters",
    smooth_line_tolerance="1 Meters",
    delete_dangle_length=20,
)
```

---

## RefineBuildings - raster building workflow

### Summary

Refines building segmentation raster or object-detection building polygons into regularized building footprints.

### Methodology

```text
Segmented raster
  -> Raster To Polygon
  -> remove background / select building class
  -> dissolve selected class as SINGLE_PART objects
  -> Regularize Building Footprint
  -> Eliminate Polygon Part
  -> optional small-area filter
```

### Important dissolve behavior

Dissolve uses no dissolve field with `SINGLE_PART`. This means connected cells/polygons are cleaned as objects, but disconnected buildings remain as separate features.

---

## RefinePond

### Summary

Refines a pond segmentation raster into cleaned pond polygons.

### Methodology

```text
Segmented raster
  -> Raster To Polygon
  -> remove background / select pond class
  -> dissolve selected pond class as SINGLE_PART objects
  -> Eliminate Polygon Part
  -> optional smooth/simplify
```

By default, pond polygons are not regularized to right angles, so waterbody boundary shape is preserved.

---

## DeleteDangles

### Summary

Deletes dangling line features shorter than a user-defined maximum length. Longer dangling lines are retained because they may be valid tracks, cul-de-sacs or unfinished but meaningful road segments.

### Syntax

```python
glr.DeleteDangles(
    in_lines,
    out_lines,
    max_dangle_length=20,
    scratch_workspace=None,
)
```
