import os
import arcpy
from datetime import datetime as dt
import traceback

def get_time():
    now = dt.now()
    current_time = now.strftime("%m%d%Y%H%M%S")
    report(f"[INFO] Current timestamp: {current_time}")
    return current_time

def report(msg):
    arcpy.AddMessage(msg)
    print(msg)

def detect_objects_building(Input_Raster, model_definition):
    """
    Runs Detect Objects Using Deep Learning on the given raster using the specified model.
    Output will be saved in the scratch GDB with the name <in_raster>_Building.

    Parameters:
        in_raster (str): Path or name of the input raster.
        in_model_definition (str): Path to the deep learning model (.dlpk).

    Returns:
        str: Path to the output detected objects feature class.
    """
    try:
        # Allow overwriting
        arcpy.env.overwriteOutput = True

        # Get scratch workspace
        scratch_gdb = arcpy.env.scratchGDB

        # Create output name
        raster_name = os.path.basename(Input_Raster)
        output_name = f"{raster_name}_Building"

        # Full output path
        out_detected_objects = os.path.join(scratch_gdb, output_name)

        # Run detection
        with arcpy.EnvManager(scratchWorkspace=scratch_gdb):
            out_classified_raster = arcpy.ia.DetectObjectsUsingDeepLearning(
                in_raster=Input_Raster,
                out_detected_objects=out_detected_objects,
                in_model_definition=model_definition,
                arguments="padding 128;batch_size 16;threshold 0.5;return_bboxes False;"
                          "test_time_augmentation False;merge_policy mean;tile_size 512",
                run_nms="NO_NMS",
                confidence_score_field="Confidence",
                class_value_field="Class",
                max_overlap_ratio=0,
                processing_mode="PROCESS_AS_MOSAICKED_IMAGE",
                use_pixelspace="NO_PIXELSPACE",
                in_objects_of_interest=None
            )
            out_classified_raster.save(out_detected_objects)

        arcpy.AddMessage(f"Detection completed: {out_detected_objects}")
        return out_detected_objects

    except Exception as e:
        arcpy.AddError(f"Error in detect_objects_building: {e}")
        raise

def classify_pixels_road_track(Input_Raster, model_definition, out_classified_raster):
    """Deep Learning pixel classification for road/track."""
    arguments = (
        "padding 64;"
        "batch_size 16;"
        "predict_background True;"
        "test_time_augmentation False;"
        "tile_size 256"
    )
    with arcpy.EnvManager(gpuId=0, processorType="GPU", scratchWorkspace=arcpy.env.scratchGDB):
        out_raster = arcpy.ia.ClassifyPixelsUsingDeepLearning(
            in_raster=Input_Raster,
            in_model_definition=model_definition,
            arguments=arguments,
            processing_mode="PROCESS_AS_MOSAICKED_IMAGE",
            out_classified_folder=None,
            out_featureclass=None,
            overwrite_attachments="NO_OVERWRITE",
            use_pixelspace="NO_PIXELSPACE"
        )
        out_raster.save(out_classified_raster)
        return out_raster

def road_track_detection():
    Input_Raster = arcpy.GetParameterAsText(1)
    out_classified_raster = arcpy.GetParameterAsText(2)
    model_definition = arcpy.GetParameterAsText(3)
    arcpy.env.overwriteOutput = True
    report("----- Extracting Road Features -----")
    classify_pixels_road_track(Input_Raster, model_definition, out_classified_raster)

def building_detection():
    Input_Raster = arcpy.GetParameterAsText(1)
    model_definition = arcpy.GetParameterAsText(3)
    arcpy.env.overwriteOutput = True
    report("===== Starting Postprocessing for AFE-Building =====")
    detect_objects_building(Input_Raster, model_definition)

def main():
    process_type = arcpy.GetParameterAsText(0)
    try:
        if process_type == "2 - RoadTrack":
            road_track_detection()
        elif process_type == "1 - Building":
            building_detection()
        else:
            arcpy.AddError(f"Unknown processing type: {process_type}")
    except Exception as e:
        arcpy.AddError(f"Script failed: {e}")
        arcpy.AddMessage(traceback.format_exc())

if __name__ == "__main__":
    main()
