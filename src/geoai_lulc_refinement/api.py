from .schema import CLASS_TYPES, ListClassTypes, DescribeClass
from .schema import CLASS_BUILDING, CLASS_ROAD_TRACK, CLASS_RAILWAY, CLASS_HYDROGRAPHY, CLASS_VEGETATION
try:
    from .schema import CLASS_POND
except ImportError:  # pragma: no cover
    CLASS_POND = "POND"
from .validation import choice
from .building import RefineBuildings
from .transportation import RefineRoadTrack, RefineRailway
from .polygon_refinement import RefineHydrography
from .pond import RefinePond
from .vegetation import RefineVegetation
from .integration import BuildLULC
from .lulc import RefineLULC
from .dangles import DeleteDangles
from .inference import RunSegmentationInference


def RefineClass(
    prediction,
    class_type,
    out_workspace,
    *,
    scratch_workspace=None,
    **kwargs,
):
    """ArcPy-style dispatcher for one segmentation class."""
    tool = "RefineClass"
    ct = choice(class_type, "class_type", set(CLASS_TYPES), tool)
    if ct == CLASS_BUILDING:
        return RefineBuildings(prediction, out_workspace, scratch_workspace=scratch_workspace, **kwargs)
    if ct == CLASS_ROAD_TRACK:
        return RefineRoadTrack(prediction, out_workspace, scratch_workspace=scratch_workspace, **kwargs)
    if ct == CLASS_RAILWAY:
        return RefineRailway(prediction, out_workspace, scratch_workspace=scratch_workspace, **kwargs)
    if ct == CLASS_HYDROGRAPHY:
        return RefineHydrography(prediction, out_workspace, scratch_workspace=scratch_workspace, **kwargs)
    if ct == CLASS_POND:
        return RefinePond(prediction, out_workspace, scratch_workspace=scratch_workspace, **kwargs)
    if ct == CLASS_VEGETATION:
        return RefineVegetation(prediction, out_workspace, scratch_workspace=scratch_workspace, **kwargs)
    raise AssertionError("Unhandled class type.")
