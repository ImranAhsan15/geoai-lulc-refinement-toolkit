from ._arcgis import require_arcpy
from .validation import require, choice
from .schema import CLASS_TYPES, CLASS_BUILDING, CLASS_ROAD_TRACK, CLASS_RAILWAY, CLASS_HYDROGRAPHY, CLASS_POND, CLASS_VEGETATION
from ._paths import safe_name, workspace_path

DEFAULT_ARGUMENTS = {
    CLASS_BUILDING: "padding 128;batch_size 4;threshold 0.5;tile_size 512",
    CLASS_ROAD_TRACK: "padding 64;batch_size 16;tile_size 256",
    CLASS_RAILWAY: "padding 64;batch_size 16;threshold 0.5;tile_size 256",
    CLASS_HYDROGRAPHY: "padding 64;batch_size 16;tile_size 256",
    CLASS_POND: "padding 64;batch_size 16;tile_size 256",
    CLASS_VEGETATION: "padding 64;batch_size 4;predict_background False;tile_size 256",
}

def RunSegmentationInference(
    in_raster,
    model_definition,
    class_type,
    *,
    out_workspace=None,
    output_name=None,
    arguments=None,
    processor_type="GPU",
    gpu_id=0,
    processing_mode="PROCESS_AS_MOSAICKED_IMAGE",
    add_to_map=False,
):
    """
    Optional convenience runner for ArcGIS deep-learning inference.

    The post-processing/refinement tools do not require this function. Use it
    only when the user also wants to run the ArcGIS model from Python.
    """
    tool = "RunSegmentationInference"
    arcpy = require_arcpy()
    require(in_raster, "in_raster", tool)
    require(model_definition, "model_definition", tool)
    ct = choice(class_type, "class_type", set(CLASS_TYPES), tool)

    workspace = out_workspace or arcpy.mp.ArcGISProject("CURRENT").defaultGeodatabase
    base = output_name or safe_name(f"{safe_name(in_raster)}_{ct.title().replace('_', '')}")
    arguments = arguments or DEFAULT_ARGUMENTS[ct]

    with arcpy.EnvManager(
        gpuId=int(gpu_id),
        processorType=processor_type,
        scratchWorkspace=arcpy.env.scratchGDB,
    ):
        if ct == CLASS_BUILDING:
            out_fc = workspace_path(workspace, base)
            arcpy.ia.DetectObjectsUsingDeepLearning(
                in_raster=in_raster,
                out_detected_objects=out_fc,
                in_model_definition=model_definition,
                arguments=arguments,
                run_nms="NMS",
                confidence_score_field="Confidence",
                class_value_field="Class",
                processing_mode=processing_mode,
            )
            out = out_fc
        else:
            out_raster = arcpy.ia.ClassifyPixelsUsingDeepLearning(
                in_raster=in_raster,
                in_model_definition=model_definition,
                arguments=arguments,
                processing_mode=processing_mode,
                use_pixelspace="NO_PIXELSPACE",
            )
            final_raster = workspace_path(workspace, base)
            out_raster.save(final_raster)
            out = final_raster

    if add_to_map:
        try:
            arcpy.mp.ArcGISProject("CURRENT").activeMap.addDataFromPath(out)
        except Exception:
            arcpy.AddWarning("Could not add output to the active map.")
    return out
