def require_arcpy():
    try:
        import arcpy
    except ImportError as exc:
        raise RuntimeError(
            "ArcPy is required for this operation. Run this toolkit from the "
            "ArcGIS Pro Python environment."
        ) from exc
    return arcpy
