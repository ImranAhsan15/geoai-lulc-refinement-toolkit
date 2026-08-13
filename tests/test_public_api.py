import pytest
import geoai_lulc_refinement as glr
from geoai_lulc_refinement.validation import ParameterValidationError, choice, positive
from geoai_lulc_refinement.schema import DescribeClass, ListClassTypes
from geoai_lulc_refinement.inference import DEFAULT_ARGUMENTS

def test_class_types():
    assert "BUILDING" in ListClassTypes()
    assert "ROAD_TRACK" in ListClassTypes()
    assert "VEGETATION" in ListClassTypes()
    assert "POND" in ListClassTypes()

def test_describe_class():
    d = DescribeClass("building")
    assert d["output"] == "B_Buildings_A"
    assert d["input_type"] == "feature"

def test_validation_choice_normalizes():
    assert choice("road-track", "class_type", {"ROAD_TRACK"}, "T") == "ROAD_TRACK"

def test_positive():
    assert positive(2, "x", "T") == 2.0
    with pytest.raises(ParameterValidationError):
        positive(0, "x", "T")

def test_default_inference_arguments():
    assert "tile_size" in DEFAULT_ARGUMENTS["BUILDING"]
    assert "padding" in DEFAULT_ARGUMENTS["VEGETATION"]
