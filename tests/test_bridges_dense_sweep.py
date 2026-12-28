"""Dense 1L bridge sweep: recovery, monotonic deviation, and CODATA classification."""

from __future__ import annotations

import math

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


POINT_INDEXES = tuple(range(300))
INPUT_COUNT = 20
LAMBDA_COUNT = 15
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


def _open_inputs(bridge_id: str) -> tuple[dict, ...]:
    rows = []
    for index in range(INPUT_COUNT):
        frac = (index + 1) / (INPUT_COUNT + 1)
        if bridge_id == "sr_lorentz_gamma":
            rows.append({"v": (0.05 + 0.8 * frac) * C_LIGHT, "c": C_LIGHT})
        elif bridge_id == "sr_energy_momentum":
            rows.append({"p": (0.1 + 1.5 * frac) * C_LIGHT, "m": 0.5 + frac, "c": C_LIGHT})
        elif bridge_id == "sr_proper_time":
            rows.append({"dt": 0.5 + frac, "v": (0.05 + 0.8 * frac) * C_LIGHT, "c": C_LIGHT})
        elif bridge_id == "sr_velocity_addition":
            rows.append(
                {
                    "u": (0.1 + 0.3 * frac) * C_LIGHT,
                    "v": (0.15 + 0.25 * frac) * C_LIGHT,
                    "c": C_LIGHT,
                }
            )
        elif bridge_id == "sr_doppler":
            rows.append({"beta": -0.6 + 1.2 * frac})
        elif bridge_id == "gr_schwarzschild_horizon":
            rows.append({"r": 8_000.0 + 40_000.0 * frac, "mass": 5.972e24, "c": C_LIGHT})
        elif bridge_id == "thermo_entropy_dissipation":
            rows.append({"dQ": 0.5 + 8.0 * frac, "temperature": 250.0 + 80.0 * frac})
        elif bridge_id == "quantum_heisenberg":
            rows.append({"delta_x": 1.0e-11 * (1.0 + 20.0 * frac), "hbar": HBAR})
        elif bridge_id == "em_maxwell_lorentz":
            charge = 1.0e-9 if index % 2 == 0 else -1.0e-9
            rows.append({"charge": charge, "r": 0.02 + 0.2 * frac, "k_e": K_COULOMB})
        else:
            raise AssertionError(bridge_id)
    return tuple(rows)


OPEN_INPUTS = {bridge_id: _open_inputs(bridge_id) for bridge_id in BRIDGE_IDS}


def _lambda_grid(lambda_max: float) -> tuple[float, ...]:
    fractions = (
        0.0,
        1.0e-6,
        1.0e-4,
        1.0e-3,
        1.0e-2,
        0.05,
        0.1,
        0.25,
        0.5,
        0.75,
        0.9,
        0.99,
        1.01,
        1.25,
        2.0,
    )
    values = []
    for fraction in fractions:
        if fraction == 0.0:
            values.append(0.0)
        else:
            values.append(fraction * lambda_max)
    return tuple(values)


def _relative_deviation(bridged: float, standard: float) -> float:
    return abs(bridged - standard) / max(abs(standard), 1.0e-30)


def _call_standard(bridge_id: str, inputs: dict) -> float:
    return float(STANDARD_FNS[bridge_id](**inputs))


def _call_bridged(bridge_id: str, inputs: dict, lam: float) -> float:
    kwargs = dict(inputs)
    kwargs["lambda_coupling"] = lam
    return float(BRIDGED_FNS[bridge_id](**kwargs))


@pytest.fixture(scope="session")
def dense_falsification_rows():
    rows = {}
    for spec in _bridge_specs():
        exclusion = bisect_lambda_max(spec)
        rows[spec["id"]] = {
            "lambda_max": exclusion["lambda_max"],
            "tolerance": spec["tolerance"],
            "lambdas": _lambda_grid(exclusion["lambda_max"]),
        }
    return rows


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
@pytest.mark.parametrize("point_index", POINT_INDEXES)
def test_bridge_dense_recovery_monotonicity_and_codata_classification(
    bridge_id, point_index, dense_falsification_rows
):
    row = dense_falsification_rows[bridge_id]
    input_index = point_index % INPUT_COUNT
    lambda_index = point_index // INPUT_COUNT
    inputs = OPEN_INPUTS[bridge_id][input_index]
    lam = row["lambdas"][lambda_index]
    standard = _call_standard(bridge_id, inputs)
    bridged = _call_bridged(bridge_id, inputs, lam)
    recovered = _call_bridged(bridge_id, inputs, 0.0)
    catalog = get_bridge(bridge_id)

    assert math.isfinite(standard)
    assert math.isfinite(bridged)
    assert math.isfinite(recovered)
    assert not math.isnan(standard)
    assert not math.isnan(bridged)
    recovery_scale = max(abs(standard), abs(recovered), 1.0)
    assert abs(recovered - standard) <= 1.0e-12 * recovery_scale
    assert catalog["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
    assert catalog["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert catalog["verification_status"] == VERIFICATION_STATUS

    rel = _relative_deviation(bridged, standard)
    assert math.isfinite(rel)
    if lam == 0.0:
        assert rel <= 1.0e-12
    else:
        lam_hi = lam * 2.0
        bridged_hi = _call_bridged(bridge_id, inputs, lam_hi)
        rel_hi = _relative_deviation(bridged_hi, standard)
        assert math.isfinite(bridged_hi)
        assert math.isfinite(rel_hi)
        assert rel <= rel_hi + 1.0e-12

    status = classify_lambda(lam, row["lambda_max"])
    assert status != "PROVEN"
    if lam > row["lambda_max"]:
        assert status == EXCLUDED_STATUS == "EXCLUDED_AT_REFERENCE_TOLERANCE"
    else:
        assert status == NOT_EXCLUDED_STATUS == "NOT_EXCLUDED_AT_REFERENCE_TOLERANCE"
        if lam < row["lambda_max"]:
            assert lam < row["lambda_max"]
