from geoai_lulc_refinement.integration import DEFAULT_CONFLICT_RULES
from geoai_lulc_refinement.validation import validate_topology_rule, ParameterValidationError
import pytest

def test_default_rules_have_required_keys():
    for i, rule in enumerate(DEFAULT_CONFLICT_RULES, 1):
        out = validate_topology_rule(rule, i)
        assert "source" in out and "erase" in out and "target" in out

def test_bad_rule():
    with pytest.raises(ParameterValidationError):
        validate_topology_rule({"source": "A"}, 1)
