# Methods

## Concept

The toolkit begins after segmentation inference. Raw model outputs are treated as candidate thematic features, not final GIS data.

## Class-specific methods

### Buildings

The building workflow dissolves detected polygons, regularizes geometry with right-angle assumptions, populates building class/subtype fields and filters small features.

### Road and track

The transportation workflow converts the classified raster to polygons, removes background pixels, fills small gaps, simplifies and smooths polygons, estimates width from polygon area/length, extracts centerlines, simplifies/smooths lines, extends/trims/unsplits linework, removes short disconnected segments and reconstructs transportation polygons by buffering the refined centerlines.

### Railway

The railway workflow follows the same line-oriented post-processing logic as road/track, but writes railway-related transportation subtype values.

### Hydrography

The hydrography workflow converts classified raster pixels to polygons, removes background, smooths polygons, filters small regions and writes hydrography attributes.

### Vegetation

The vegetation workflow reclassifies model labels into operational vegetation groups, converts raster regions to polygons, smooths/aggregates polygons and writes vegetation subtype and FCode attributes.

## Integrated LULC

The final stage resolves class conflicts. The default rules preserve the operational logic from the uploaded workflow: road/track surfaces are erased by buildings, and vegetation classes are erased by hydrography before writing final LULC outputs.

## Model agnostic usage

The toolkit is deliberately not tied to one DLPK or one segmentation model. Any model can be used if its outputs follow the expected input type for the selected class.


## Single LULC model refinement methodology

This v0.2.0 workflow implements the researched single-LULC post-processing sequence provided by the developer of the tool. The LULC model may detect vegetation, river, lake, urban built-up area, homestead with vegetation, agricultural land and other classes in one raster. The post-processing logic is:

1. Convert the segmented LULC raster to polygons with simplification enabled.
2. Dissolve polygons class-wise using the user-supplied class-name or class-code field.
3. Eliminate small polygons below a user area threshold by merging them with the neighbor that shares the longest boundary.
4. Eliminate remaining small polygons below a second user area threshold by merging them with the largest neighboring polygon.
5. Remove small polygon parts or holes below a user-defined part-area threshold.
6. Smooth polygons with a user-defined tolerance while resolving topology errors.
7. Update the refined LULC using trusted individual pond, road and building layers in a controlled order.

The trusted-layer update step reflects the research idea that some classes are better refined as independent class-specific layers first. Pond, road and building layers can therefore overwrite the broad LULC result after the LULC raster has been cleaned.


## v0.3.0 researched class-specific refinements

### Road / track

Road/track refinement begins from the segmented raster, converts it to polygons, removes the background class and preserves a selected-road intermediate polygon layer. The selected road polygon is buffered using a user-supplied distance with `DISSOLVE ALL`, then smoothed and simplified before centerline extraction. The extracted centerline is extended, trimmed, simplified, smoothed and cleaned using a dangle-deletion threshold.

### Building

Building refinement now supports raster segmentation output directly. The raster is converted to polygons, the background is removed, the selected building class is dissolved as singlepart objects, building footprints are regularized and small polygon parts are eliminated.

### Pond

Pond refinement follows the same raster-to-selected-single-class logic as building, but it does not apply building-footprint regularization by default. The output is dissolved as singlepart pond objects and cleaned using polygon-part elimination.

### Dissolve interpretation

For building and pond, "dissolve single class" means dissolving selected same-class fragments while keeping disconnected objects as separate features. The implementation uses no dissolve field with `SINGLE_PART`, not one multipart feature for the whole class.
