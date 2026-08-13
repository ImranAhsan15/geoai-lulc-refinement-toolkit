# GeoAI LULC Refinement Toolkit

**ArcGIS Pro / ArcPy post-segmentation refinement for converting raw GeoAI predictions into GIS-ready land-use/land-cover features.**

The repository addresses a common gap between model inference and operational GIS production: semantic-segmentation output can contain fragmentation, small artifacts, irregular boundaries, class conflicts, and topology problems that make direct database use difficult. The toolkit applies class-aware post-processing and optional trusted-layer updates without prescribing a specific deep-learning architecture.

## Methodological scope

```text
Segmentation output
      ↓
vectorization / class selection
      ↓
geometry and morphology refinement
      ↓
topology / conflict handling
      ↓
trusted-layer updates (optional)
      ↓
GIS-ready thematic features / LULC
```

| Workflow | Primary output |
|---|---|
| `RefineLULC` | Refined multi-class polygon LULC |
| `RefineBuildings` | Regularized building polygons |
| `RefineRoadTrack` | Clean transportation polygons/centerlines |
| `RefineRailway` | Refined railway linework |
| `RefineHydrography` / `RefinePond` | Clean water features |
| `RefineVegetation` | Refined vegetation classes |
| `BuildLULC` | Integrated thematic LULC database |

## Public API

```python
import geoai_lulc_refinement as glr

glr.RefineClass(...)
glr.RefineLULC(...)
glr.RefineBuildings(...)
glr.RefineRoadTrack(...)
glr.RefineRailway(...)
glr.RefineHydrography(...)
glr.RefinePond(...)
glr.RefineVegetation(...)
glr.BuildLULC(...)
```

### Example: refine a multi-class LULC prediction

```python
outputs = glr.RefineLULC(
    lulc_raster=prediction,
    out_workspace=output_gdb,
    output_name="Refined_LULC",
    raster_class_field="Class",
    min_area_boundary=500,
    min_area_no_boundary=300,
    min_part_area=200,
    smooth_tolerance="100 Meters",
    pond_layer=trusted_ponds,
)
```

## Model independence

The post-processing API can be used with outputs from ArcGIS deep-learning tools or external segmentation workflows such as U-Net-, DeepLab-, Mask R-CNN-, or SAM-derived products, provided the resulting raster/vector inputs satisfy the documented schema.

## Installation

Use an ArcGIS Pro Python environment:

```bash
python -m pip install -e .
```

ArcPy is supplied by ArcGIS Pro and is not declared as a PyPI dependency.

## Validation and testing

The repository includes pure-Python tests for public API behavior, validation, integration rules, and methodology helpers. Geoprocessing operations must be validated inside ArcGIS Pro with representative rasters, feature classes, and geodatabases.

```bash
pytest -q
```

## Repository structure

```text
src/geoai_lulc_refinement/   maintained package
examples/                    focused usage examples
tests/                       validation and methodology tests
docs/TOOL_REFERENCE.md       ArcGIS-style function reference
docs/METHODS.md              processing methodology
docs/WORKFLOW.md             workflow overview
docs/LEGACY_PROVENANCE.md    modernization notes
legacy/                      two representative historical source artifacts
CITATION.cff                 software citation metadata
```

## Documentation

- [ArcGIS-style tool reference](docs/TOOL_REFERENCE.md)
- [Methods](docs/METHODS.md)
- [Workflow](docs/WORKFLOW.md)
- [Legacy provenance](docs/LEGACY_PROVENANCE.md)

## Legacy provenance

Only two representative source artifacts are retained under `legacy/`. Duplicate Word documents and binary toolbox copies are intentionally excluded from the public portfolio version. The supported interface is the package under `src/`.

## Citation

Citation metadata are provided in [`CITATION.cff`](CITATION.cff).
