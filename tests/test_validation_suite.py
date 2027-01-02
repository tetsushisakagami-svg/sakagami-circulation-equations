import math

import numpy as np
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


_RESIDUAL_FIELDS = (
    ("gauss_residual", "gauss", "gauss_tolerance"),
    ("div_b_residual", "div_b", "div_b_tolerance"),
    ("continuity_residual", "continuity", "continuity_tolerance"),
    ("poisson_residual", "poisson", "poisson_tolerance"),
    ("energy_drift", "energy", "energy_tolerance"),
)


@pytest.mark.parametrize("field,status_key,tol_name", _RESIDUAL_FIELDS)
def test_residuals_accept_tolerance_boundary_and_reject_just_outside(field, status_key, tol_name):
    cfg = ValidationConfig(**SMALL)
    tolerance = getattr(cfg, tol_name)
    metrics = _passing_residuals()
    setattr(metrics, field, tolerance)
    assert metrics.all_pass(cfg)
    assert metrics.get_status_dict(cfg)[status_key] == "PASS"

    # x1.000001 は既存許容のすぐ外側。許容を緩めない。
    setattr(metrics, field, tolerance * 1.000001)
    assert not metrics.all_pass(cfg)
    assert metrics.get_status_dict(cfg)[status_key] == "FAIL"


@pytest.mark.parametrize("field,status_key,_tol_name", _RESIDUAL_FIELDS)
@pytest.mark.parametrize("bad", ["0.0", "nan", None, True, False])
def test_residuals_reject_non_numeric_without_typeerror(field, status_key, _tol_name, bad):
    cfg = ValidationConfig(**SMALL)
    metrics = _passing_residuals()
    setattr(metrics, field, bad)
    assert metrics.all_pass(cfg) is False
    assert metrics.get_status_dict(cfg)[status_key] == "FAIL"


def test_backend_diff_accepts_just_inside_limit_and_rejects_limit_and_loosened_band():
    just_inside = math.nextafter(1e-14, 0.0)
    ok = SystemReproducibility(
        operator_consistency_pass=True,
        reproducibility_pass=True,
        backend_diff=just_inside,
    )
    assert ok.all_pass()
    assert ok.get_status_dict()["backend_agreement"] == "PASS"

    at_limit = SystemReproducibility(
        operator_consistency_pass=True,
        reproducibility_pass=True,
        backend_diff=1e-14,
    )
    assert not at_limit.all_pass()
    assert at_limit.get_status_dict()["backend_agreement"] == "FAIL"

    # 1e-14 と 1e-13 のあいだ。限度を 1e-13 に緩める変異を落とす。
    loosened_band = SystemReproducibility(
        operator_consistency_pass=True,
        reproducibility_pass=True,
        backend_diff=5e-14,
    )
    assert not loosened_band.all_pass()
    assert loosened_band.get_status_dict()["backend_agreement"] == "FAIL"


@pytest.mark.parametrize("bad", ["0.0", None, True, False])
def test_backend_diff_rejects_non_numeric_without_typeerror(bad):
    repro = SystemReproducibility(
        operator_consistency_pass=True,
        reproducibility_pass=True,
        backend_diff=bad,
    )
    assert repro.all_pass() is False
    assert repro.get_status_dict()["backend_agreement"] == "FAIL"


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


def test_boolean_flags_accept_python_true_and_numpy_true():
    # 実装は Python の True と numpy.bool_ の True を受理する。挙動は変えない。
    for flag in (True, np.True_):
        repro = SystemReproducibility(
            operator_consistency_pass=flag,
            reproducibility_pass=flag,
            backend_diff=0.0,
        )
        assert repro.all_pass()
        status = repro.get_status_dict()
        assert status["operator_consistency"] == "PASS"
        assert status["reproducibility"] == "PASS"


@pytest.mark.parametrize("flag_name", ["operator_consistency_pass", "reproducibility_pass"])
@pytest.mark.parametrize("bad", [2, -1, 1, 1.0, 1.001, float("nan"), np.False_])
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
