from pathlib import Path

class ParameterValidationError(ValueError):
    """Raised before geoprocessing when public parameters are invalid."""

def is_missing(value):
    return value is None or (isinstance(value, str) and not value.strip())

def require(value, name, tool):
    if is_missing(value):
        raise ParameterValidationError(f"{tool}: '{name}' is required.")
    return value

def positive(value, name, tool, allow_zero=False):
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ParameterValidationError(
            f"{tool}: '{name}' must be numeric; received {value!r}."
        )
    ok = v >= 0 if allow_zero else v > 0
    op = ">=" if allow_zero else ">"
    if not ok:
        raise ParameterValidationError(
            f"{tool}: '{name}' must be {op} 0; received {value!r}."
        )
    return v

def choice(value, name, allowed, tool):
    require(value, name, tool)
    v = str(value).upper().strip().replace("-", "_").replace(" ", "_")
    if v not in allowed:
        raise ParameterValidationError(
            f"{tool}: invalid '{name}'={value!r}. Choose one of: "
            + ", ".join(sorted(allowed))
            + "."
        )
    return v

def boolish(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"true", "1", "yes", "y"}

def validate_output_format(value, tool):
    return choice(value, "output_type", {"FEATURE_CLASS", "RASTER"}, tool)

def validate_topology_rule(rule, index):
    if not isinstance(rule, dict):
        raise ParameterValidationError(
            f"BuildLULC: conflict rule #{index} must be a dictionary."
        )
    required = {"source", "erase", "target"}
    missing = required - set(rule)
    if missing:
        raise ParameterValidationError(
            f"BuildLULC: conflict rule #{index} missing: {', '.join(sorted(missing))}."
        )
    return dict(rule)
