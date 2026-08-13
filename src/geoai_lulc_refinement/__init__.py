"""GeoAI LULC Refinement Toolkit.

ArcPy-style Python package for converting raw segmentation outputs into
clean thematic features and GIS-ready LULC layers.
"""

from .api import (
    RefineClass,
    RefineLULC,
    RefineBuildings,
    RefineRoadTrack,
    RefineRailway,
    RefineHydrography,
    RefinePond,
    RefineVegetation,
    BuildLULC,
    DeleteDangles,
    RunSegmentationInference,
    ListClassTypes,
    DescribeClass,
)
from .validation import ParameterValidationError

__version__ = "0.3.0"

__all__ = [
    "RefineClass",
    "RefineLULC",
    "RefineBuildings",
    "RefineRoadTrack",
    "RefineRailway",
    "RefineHydrography",
    "RefinePond",
    "RefineVegetation",
    "BuildLULC",
    "DeleteDangles",
    "RunSegmentationInference",
    "ListClassTypes",
    "DescribeClass",
    "ParameterValidationError",
]
