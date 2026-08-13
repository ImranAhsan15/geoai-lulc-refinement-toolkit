def test_import_package():
    import geoai_lulc_refinement as glr
    assert hasattr(glr, "RefineClass")
    assert hasattr(glr, "BuildLULC")
    assert glr.__version__ == "0.3.0"
