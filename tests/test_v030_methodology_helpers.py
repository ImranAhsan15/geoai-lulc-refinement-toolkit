from geoai_lulc_refinement.single_class import _build_value_sql, _normalize_values
from geoai_lulc_refinement.lulc import _normalize_trusted_updates


def test_single_class_sql_include_exclude():
    sql = _build_value_sql("gridcode", include_values=[1, 2], exclude_values=[0])
    assert "gridcode IN (1, 2)" in sql
    assert "gridcode NOT IN (0)" in sql


def test_string_class_sql():
    sql = _build_value_sql("ClassName", include_values=["Road", "Track"], exclude_values=["Background"])
    assert "'Road'" in sql and "'Track'" in sql and "'Background'" in sql


def test_normalize_single_value():
    assert _normalize_values(1) == [1]
    assert _normalize_values("Road") == ["Road"]


def test_trusted_order_still_pond_road_building():
    updates = _normalize_trusted_updates("pond", "road", "building")
    assert [u["name"] for u in updates] == ["POND", "ROAD", "BUILDING"]
