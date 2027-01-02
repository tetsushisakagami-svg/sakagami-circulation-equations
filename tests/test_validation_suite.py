import math

import pytest

from sakagami_core_validation_suite import (
    ConsistencyError,
    ResidualMetrics,
    SakagamiCoreValidator,
    SystemReproducibility,
    ValidationConfig,
    _measure_residuals,
)

SMALL = dict(mesh_grid=(24, 24, 24), output_certificate=False)


def test_residuals_are_measured_and_pass():
    r = _measure_residuals(ValidationConfig(**SMALL))
    assert set(r) == {"gauss", "div_b", "continuity", "poisson", "energy"}
    assert all(v < 1e-6 for v in r.values())


def test_residuals_are_deterministic():
    cfg = ValidationConfig(**SMALL)
    assert _measure_residuals(cfg) == _measure_residuals(cfg)


def test_impossible_tolerance_fails():
    cfg = ValidationConfig(gauss_tolerance=1e-30, **SMALL)
    with pytest.raises(ConsistencyError):
        SakagamiCoreValidator(cfg).validate_residuals()


def test_failed_run_does_not_emit_all_green():
    cfg = ValidationConfig(gauss_tolerance=1e-30, **SMALL)
    validator = SakagamiCoreValidator(cfg)
    with pytest.raises(ConsistencyError):
        validator.run_full_validation()
    assert validator.validation_passed is False


def _passing_residuals():
    return ResidualMetrics(
        gauss_residual=0.0,
        div_b_residual=0.0,
        continuity_residual=0.0,
        poisson_residual=0.0,
        energy_drift=0.0,
    )


@pytest.mark.parametrize("field", ["gauss_residual", "div_b_residual", "continuity_residual", "poisson_residual", "energy_drift"])
@pytest.mark.parametrize("bad", [-1.0, -1e-30, float("nan")])
def test_residuals_reject_negative_or_nan(field, bad):
    cfg = ValidationConfig(**SMALL)
    metrics = _passing_residuals()
    assert metrics.all_pass(cfg)
    setattr(metrics, field, bad)
    assert not metrics.all_pass(cfg)
    status_key = {
        "gauss_residual": "gauss",
        "div_b_residual": "div_b",
        "continuity_residual": "continuity",
        "poisson_residual": "poisson",
        "energy_drift": "energy",
    }[field]
    assert metrics.get_status_dict(cfg)[status_key] == "FAIL"


def test_backend_diff_rejects_negative_stored_value():
    ok = SystemReproducibility(
        operator_consistency_pass=True,
        reproducibility_pass=True,
        backend_diff=0.0,
    )
    assert ok.all_pass()
    bad = SystemReproducibility(
        operator_consistency_pass=True,
        reproducibility_pass=True,
        backend_diff=-1.0,
    )
    assert not bad.all_pass()
    assert bad.get_status_dict()["backend_agreement"] == "FAIL"


@pytest.mark.parametrize("flag_name", ["operator_consistency_pass", "reproducibility_pass"])
@pytest.mark.parametrize("bad", [2, -1, 1.001, float("nan")])
def test_boolean_flags_require_true_not_truthy_values(flag_name, bad):
    values = dict(
        operator_consistency_pass=True,
        reproducibility_pass=True,
        backend_diff=0.0,
    )
    values[flag_name] = bad
    repro = SystemReproducibility(**values)
    assert not repro.all_pass()
    status_key = {
        "operator_consistency_pass": "operator_consistency",
        "reproducibility_pass": "reproducibility",
    }[flag_name]
    assert repro.get_status_dict()[status_key] == "FAIL"
    assert bad is not True
    if isinstance(bad, float):
        assert math.isnan(bad) or bool(bad)
