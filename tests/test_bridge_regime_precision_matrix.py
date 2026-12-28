"""Regime, falsification, interval, and C99 parity matrix for the 9 bridges."""

from __future__ import annotations

import math
from decimal import Decimal

import pytest

from earth_1l_special_bridge import (
    BRIDGE_IDS,
    C_LIGHT,
    HBAR,
    HYPOTHESIS_LABEL,
    K_COULOMB,
    PHYSICAL_VALIDITY,
    VERIFICATION_STATUS,
    em_coulomb_field_bridged,
    em_coulomb_field_standard,
    evaluate_bridge,
    get_bridge,
    gr_schwarzschild_redshift_bridged,
    gr_schwarzschild_redshift_standard,
    quantum_min_momentum_bridged,
    quantum_min_momentum_standard,
    sr_doppler_bridged,
    sr_doppler_standard,
    sr_energy_momentum_bridged,
    sr_energy_momentum_standard,
    sr_lorentz_gamma_bridged,
    sr_lorentz_gamma_standard,
    sr_proper_time_bridged,
    sr_proper_time_standard,
    sr_velocity_addition_bridged,
    sr_velocity_addition_standard,
    thermo_clausius_entropy_bridged,
    thermo_clausius_entropy_standard,
)
from falsification_benchmark import (
    EXCLUDED_STATUS,
    NOT_EXCLUDED_STATUS,
    _bridge_specs,
    bisect_lambda_max,
    classify_lambda,
)
from precision_and_interval_audit import (
    decimal_bridge_intervals,
    hp_bridge_values,
    python_float64_bridge_values,
    rounding_error_record,
)


REGIME_LAMBDAS = (0.0, 1.0e-12, 1.0e-9, 1.0e-6, 1.0e-4, 1.0e-2)
POSITIVE_LAMBDAS = REGIME_LAMBDAS[1:]
OPEN_POINTS = {
    "sr_lorentz_gamma": (
        {"v": 0.0, "c": C_LIGHT},
        {"v": 0.3 * C_LIGHT, "c": C_LIGHT},
        {"v": 0.6 * C_LIGHT, "c": C_LIGHT},
    ),
    "sr_energy_momentum": (
        {"p": 0.0, "m": 1.0, "c": C_LIGHT},
        {"p": 0.5 * C_LIGHT, "m": 1.0, "c": C_LIGHT},
        {"p": C_LIGHT, "m": 2.0, "c": C_LIGHT},
    ),
    "sr_proper_time": (
        {"dt": 1.0, "v": 0.0, "c": C_LIGHT},
        {"dt": 2.0, "v": 0.3 * C_LIGHT, "c": C_LIGHT},
        {"dt": 1.0, "v": 0.6 * C_LIGHT, "c": C_LIGHT},
    ),
    "sr_velocity_addition": (
        {"u": 0.0, "v": 0.0, "c": C_LIGHT},
        {"u": 0.3 * C_LIGHT, "v": 0.4 * C_LIGHT, "c": C_LIGHT},
        {"u": 0.4 * C_LIGHT, "v": 0.5 * C_LIGHT, "c": C_LIGHT},
    ),
    "sr_doppler": (
        {"beta": 0.0},
        {"beta": 0.1},
        {"beta": 0.3},
    ),
    "gr_schwarzschild_horizon": (
        {"r": 10_000.0, "mass": 5.972e24, "c": C_LIGHT},
        {"r": 20_000.0, "mass": 5.972e24, "c": C_LIGHT},
        {"r": 6.371e6, "mass": 5.972e24, "c": C_LIGHT},
    ),
    "thermo_entropy_dissipation": (
        {"dQ": 1.0, "temperature": 273.15},
        {"dQ": 10.0, "temperature": 300.0},
        {"dQ": 4.116e-21, "temperature": 298.15},
    ),
    "quantum_heisenberg": (
        {"delta_x": 1.0e-10, "hbar": HBAR},
        {"delta_x": 1.0e-9, "hbar": HBAR},
        {"delta_x": 5.29177210903e-11, "hbar": HBAR},
    ),
    "em_maxwell_lorentz": (
        {"charge": 1.0e-9, "r": 0.05, "k_e": K_COULOMB},
        {"charge": 1.602176634e-19, "r": 5.29177210903e-11, "k_e": K_COULOMB},
        {"charge": -1.0e-9, "r": 0.1, "k_e": K_COULOMB},
    ),
}
O_LAMBDA_RELATIVE_FACTOR = {
    "sr_lorentz_gamma": 1.0e-2,
    "sr_energy_momentum": 1.0e-2,
    "sr_proper_time": 1.0e-2,
    "sr_velocity_addition": 1.0e-2,
    "sr_doppler": 1.0e-2,
    "gr_schwarzschild_horizon": 4.0e2,
    "thermo_entropy_dissipation": 1.0e-2,
    "quantum_heisenberg": 2.0e9,
    "em_maxwell_lorentz": 1.0,
}
DEFAULT_EVALUATORS = {
    "sr_lorentz_gamma": (
        lambda: sr_lorentz_gamma_standard(0.6 * C_LIGHT, C_LIGHT),
        lambda lam: sr_lorentz_gamma_bridged(0.6 * C_LIGHT, C_LIGHT, lam),
    ),
    "sr_energy_momentum": (
        lambda: sr_energy_momentum_standard(0.5 * C_LIGHT, 1.0, C_LIGHT),
        lambda lam: sr_energy_momentum_bridged(0.5 * C_LIGHT, 1.0, C_LIGHT, lam),
    ),
    "sr_proper_time": (
        lambda: sr_proper_time_standard(1.0, 0.6 * C_LIGHT, C_LIGHT),
        lambda lam: sr_proper_time_bridged(1.0, 0.6 * C_LIGHT, C_LIGHT, lam),
    ),
    "sr_velocity_addition": (
        lambda: sr_velocity_addition_standard(0.4 * C_LIGHT, 0.5 * C_LIGHT, C_LIGHT),
        lambda lam: sr_velocity_addition_bridged(0.4 * C_LIGHT, 0.5 * C_LIGHT, C_LIGHT, lam),
    ),
    "sr_doppler": (
        lambda: sr_doppler_standard(0.3),
        lambda lam: sr_doppler_bridged(0.3, lam),
    ),
    "gr_schwarzschild_horizon": (
        lambda: gr_schwarzschild_redshift_standard(10_000.0, 5.972e24, C_LIGHT),
        lambda lam: gr_schwarzschild_redshift_bridged(10_000.0, 5.972e24, C_LIGHT, lam),
    ),
    "thermo_entropy_dissipation": (
        lambda: thermo_clausius_entropy_standard(10.0, 300.0),
        lambda lam: thermo_clausius_entropy_bridged(10.0, 300.0, lam),
    ),
    "quantum_heisenberg": (
        lambda: quantum_min_momentum_standard(1.0e-10, HBAR),
        lambda lam: quantum_min_momentum_bridged(1.0e-10, HBAR, lam),
    ),
    "em_maxwell_lorentz": (
        lambda: em_coulomb_field_standard(1.0e-9, 0.05, K_COULOMB),
        lambda lam: em_coulomb_field_bridged(1.0e-9, 0.05, K_COULOMB, lam),
    ),
}
STANDARD_FNS = {
    "sr_lorentz_gamma": sr_lorentz_gamma_standard,
    "sr_energy_momentum": sr_energy_momentum_standard,
    "sr_proper_time": sr_proper_time_standard,
    "sr_velocity_addition": sr_velocity_addition_standard,
    "sr_doppler": sr_doppler_standard,
    "gr_schwarzschild_horizon": gr_schwarzschild_redshift_standard,
    "thermo_entropy_dissipation": thermo_clausius_entropy_standard,
    "quantum_heisenberg": quantum_min_momentum_standard,
    "em_maxwell_lorentz": em_coulomb_field_standard,
}
BRIDGED_FNS = {
    "sr_lorentz_gamma": sr_lorentz_gamma_bridged,
    "sr_energy_momentum": sr_energy_momentum_bridged,
    "sr_proper_time": sr_proper_time_bridged,
    "sr_velocity_addition": sr_velocity_addition_bridged,
    "sr_doppler": sr_doppler_bridged,
    "gr_schwarzschild_horizon": gr_schwarzschild_redshift_bridged,
    "thermo_entropy_dissipation": thermo_clausius_entropy_bridged,
    "quantum_heisenberg": quantum_min_momentum_bridged,
    "em_maxwell_lorentz": em_coulomb_field_bridged,
}


def _relative_deviation(bridged: float, standard: float) -> float:
    return abs(bridged - standard) / max(abs(standard), 1.0e-30)


def _call_standard(bridge_id: str, inputs: dict) -> float:
    return float(STANDARD_FNS[bridge_id](**inputs))


def _call_bridged(bridge_id: str, inputs: dict, lam: float) -> float:
    kwargs = dict(inputs)
    kwargs["lambda_coupling"] = lam
    return float(BRIDGED_FNS[bridge_id](**kwargs))


@pytest.fixture(scope="session")
def falsification_rows():
    rows = {}
    for spec in _bridge_specs():
        exclusion = bisect_lambda_max(spec)
        rows[spec["id"]] = {
            "spec": spec,
            "lambda_max": exclusion["lambda_max"],
            "tolerance": spec["tolerance"],
            "standard": float(spec["standard"]()),
        }
    return rows


@pytest.fixture(scope="session")
def precision_regime_cache():
    cache = {}
    for lam in REGIME_LAMBDAS:
        cache[lam] = {
            "hp": hp_bridge_values(lam),
            "intervals": decimal_bridge_intervals(lam),
            "float64": python_float64_bridge_values(lam),
        }
    return cache


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
@pytest.mark.parametrize("point_index", (0, 1, 2))
def test_lambda_zero_recovers_standard_1l_formula(bridge_id, point_index):
    inputs = OPEN_POINTS[bridge_id][point_index]
    standard = _call_standard(bridge_id, inputs)
    bridged = _call_bridged(bridge_id, inputs, 0.0)
    assert math.isfinite(standard)
    assert math.isfinite(bridged)
    abs_err = abs(bridged - standard)
    assert abs_err == 0.0 or abs_err <= 1.0e-15
    record = get_bridge(bridge_id)
    assert record["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
    assert record["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert record["verification_status"] == VERIFICATION_STATUS


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
@pytest.mark.parametrize("lam", REGIME_LAMBDAS)
def test_regime_evaluation_is_finite_and_hypothesis_labeled(bridge_id, lam):
    standard_fn, bridged_fn = DEFAULT_EVALUATORS[bridge_id]
    standard = float(standard_fn())
    bridged = float(bridged_fn(lam))
    assert math.isfinite(standard)
    assert math.isfinite(bridged)
    row = evaluate_bridge(bridge_id, lambda_coupling=0.0)
    assert row["epistemic_label"] == "仮説"
    assert row["physical_validity"] == "NOT_VERIFIED"
    assert row["verification_status"] == "HYPOTHESIS_BRIDGE"
    if lam == 0.0:
        assert abs(bridged - standard) == 0.0 or abs(bridged - standard) <= 1.0e-15
    else:
        assert bridged != standard or abs(bridged - standard) <= 1.0e-18


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
@pytest.mark.parametrize("lam", POSITIVE_LAMBDAS)
def test_positive_coupling_deviation_is_bounded_by_o_lambda(bridge_id, lam):
    standard_fn, bridged_fn = DEFAULT_EVALUATORS[bridge_id]
    standard = float(standard_fn())
    bridged = float(bridged_fn(lam))
    rel = _relative_deviation(bridged, standard)
    factor = O_LAMBDA_RELATIVE_FACTOR[bridge_id]
    assert math.isfinite(rel)
    assert rel <= factor * lam + 1.0e-12
    coarser = min(1.0e-2, lam * 10.0) if lam < 1.0e-2 else lam
    if coarser > lam:
        rel_coarse = _relative_deviation(float(bridged_fn(coarser)), standard)
        if rel > 1.0e-15 or rel_coarse > 1.0e-15:
            assert rel <= rel_coarse + 1.0e-12


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
@pytest.mark.parametrize("factor, expected_status", ((0.5, NOT_EXCLUDED_STATUS), (2.0, EXCLUDED_STATUS)))
def test_codata_falsification_threshold_classification(bridge_id, factor, expected_status, falsification_rows):
    row = falsification_rows[bridge_id]
    spec = row["spec"]
    lam = factor * row["lambda_max"]
    standard = row["standard"]
    bridged = float(spec["bridged"](lam))
    rel = _relative_deviation(bridged, standard)
    status = classify_lambda(lam, row["lambda_max"])
    assert lam > 0.0
    assert math.isfinite(bridged)
    assert status == expected_status
    assert status != "PROVEN"
    if factor < 1.0:
        assert rel <= row["tolerance"]
        assert status == "NOT_EXCLUDED_AT_REFERENCE_TOLERANCE"
    else:
        assert rel > row["tolerance"]
        assert status == "EXCLUDED_AT_REFERENCE_TOLERANCE"
    catalog = get_bridge(bridge_id)
    assert catalog["epistemic_label"] == "仮説"
    assert catalog["physical_validity"] == "NOT_VERIFIED"


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
@pytest.mark.parametrize("lam", REGIME_LAMBDAS)
def test_decimal_interval_enclosure_and_ulp_error_bound(bridge_id, lam, precision_regime_cache):
    bundle = precision_regime_cache[lam]
    hp_value = bundle["hp"][bridge_id]
    enclosure = bundle["intervals"][bridge_id]
    float64_value = bundle["float64"][bridge_id]
    error = rounding_error_record(float64_value, hp_value)
    assert enclosure.lo <= enclosure.hi
    assert enclosure.lo <= hp_value <= enclosure.hi
    reported = Decimal(str(float(hp_value)))
    envelope = Decimal(str(error["error_envelope"]))
    widened_lo = enclosure.lo - envelope
    widened_hi = enclosure.hi + envelope
    float_decimal = Decimal.from_float(float64_value)
    # Directed-rounding intervals track the 50-digit value; float64 must lie
    # inside that enclosure widened by the verified ULP/relative envelope.
    assert widened_lo <= float_decimal <= widened_hi
    assert error["within_envelope"] is True
    assert error["absolute_error"] >= 0.0
    assert error["relative_error"] >= 0.0
    assert math.isfinite(float64_value)
    assert reported == Decimal(str(float(hp_value)))


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
@pytest.mark.parametrize("lam", REGIME_LAMBDAS)
def test_c99_kernel_matches_python_float64(bridge_id, lam, c_kernel_payloads, precision_regime_cache):
    payload = c_kernel_payloads[lam]
    python_value = precision_regime_cache[lam]["float64"][bridge_id]
    c_value = float(payload["bridges"][bridge_id])
    rel = abs(c_value - python_value) / max(abs(python_value), 1.0e-30)
    assert math.isfinite(c_value)
    assert math.isfinite(python_value)
    assert rel <= 1.0e-12
    assert payload["epistemic_label"] == "仮説"
    assert payload["physical_validity"] == "NOT_VERIFIED"
    assert payload["physical_validity_established"] is False
    assert "ALL_GREEN" not in str(payload)
    assert "111%" not in str(payload)
