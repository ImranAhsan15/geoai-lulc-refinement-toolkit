import pytest
import geoai_lulc_refinement as glr
from geoai_lulc_refinement.lulc import _normalize_trusted_updates
from geoai_lulc_refinement.validation import ParameterValidationError

def test_refine_lulc_is_public():
    assert hasattr(glr, "RefineLULC")

def test_default_trusted_update_order():
    updates = _normalize_trusted_updates(
        pond_layer="ponds",
        road_layer="roads",
        building_layer="buildings",
    )
    assert [u["name"] for u in updates] == ["POND", "ROAD", "BUILDING"]
    assert [u["class_value"] for u in updates] == ["Pond", "Road", "Building"]

def test_custom_trusted_updates_replace_and_append():
    updates = _normalize_trusted_updates(
        pond_layer="ponds",
        road_layer="roads",
        trusted_updates=[
            {"name": "ROAD", "layer": "new_roads", "class_value": "Transportation"},
            {"name": "CANAL", "layer": "canals", "class_value": "Canal"},
        ],
    )
    assert [u["name"] for u in updates] == ["POND", "ROAD", "CANAL"]
    assert updates[1]["layer"] == "new_roads"
    assert updates[2]["class_value"] == "Canal"

def test_bad_trusted_update():
    with pytest.raises(ParameterValidationError):
        _normalize_trusted_updates(trusted_updates={"layer": "x"})
    with pytest.raises(ParameterValidationError):
        _normalize_trusted_updates(trusted_updates=[{"name": "X"}])
