#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CODATA 2022 reference constants and falsification exclusion-zone benchmark.
Verification Laboratory v3.600

This module evaluates the nine 1L Earth-sphere special bridges at
CODATA-anchored test points. For each bridge it estimates the empirical
convergence order as λ decreases, locates a deterministic falsification
threshold λ_max against a documented reference tolerance, and classifies
sample couplings above and below that threshold.

Exclusion bounds are falsification criteria (`反証基準` /
`FALSIFICATION_BOUND`). A coupling λ > λ_max produces a relative
deviation from the standard 1L formula larger than the reference
tolerance and is therefore excluded at that tolerance
(`EXCLUDED_AT_REFERENCE_TOLERANCE`). A coupling λ < λ_max is only
`NOT_EXCLUDED_AT_REFERENCE_TOLERANCE`. Neither outcome is a proof of
physical validity.

Every bridge remains a hypothesis (`仮説`, `physical_validity:
NOT_VERIFIED`). λ = 0 recovery of the standard 1L formula is a numerical
identity check, not a refutation of established physics.

c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

This module uses only the Python 3.10+ standard library and is
offline-compatible.

Run:
    python3 falsification_benchmark.py --verify --json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from typing import Any, Callable, Mapping

from earth_1l_special_bridge import (
    BRIDGE_COUNT,
    BRIDGE_IDS,
    C_BIAS_ORIGIN,
    C_LIGHT,
    G_NEWTON,
    HISTORY_STATUS,
    HISTORY_VALUE,
    HYPOTHESIS_LABEL,
    KAPPA,
    PHYSICAL_VALIDITY,
    VERIFICATION_STATUS,
    em_coulomb_field_bridged,
    em_coulomb_field_standard,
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

LABORATORY_VERSION = "3.600"
PACKAGE_VERSION = "3.300"
PACKAGE_ID = "FALSIFICATION-BENCHMARK-3.300"
AUTHOR = "Tetsushi Sakagami"

FALSIFICATION_SCOPE = "FALSIFICATION_BOUND"
FALSIFICATION_LABEL_JA = "反証基準"
EXCLUDED_STATUS = "EXCLUDED_AT_REFERENCE_TOLERANCE"
NOT_EXCLUDED_STATUS = "NOT_EXCLUDED_AT_REFERENCE_TOLERANCE"
OFFLINE_COMPATIBLE = True

CODATA_SOURCE = (
    "CODATA 2022 recommended values of the fundamental physical constants, "
    "NIST / CODATA; Tiesinga, Mohr, Newell, and Taylor, "
    "J. Phys. Chem. Ref. Data 54, 033105 (2025)."
)
CODATA_SOURCE_URL = "https://physics.nist.gov/cuu/Constants/"

CONVERGENCE_LAMBDAS = (1.0e-2, 1.0e-4, 1.0e-6)
ORDER_TOLERANCE_COARSE = 0.02
ORDER_TOLERANCE_FINE = 0.05
BISECTION_ITERATIONS = 80
LAMBDA_SEARCH_MIN = 1.0e-18
LAMBDA_SEARCH_MAX = 1.0
ABOVE_FACTOR = 1.01
BELOW_FACTOR = 0.99

# Conventional Earth-sphere scales used only as physically concrete chart
# inputs. They are not CODATA fundamental constants.
EARTH_MASS_KG = 5.9722e24
EARTH_RADIUS_M = 6.3710e6
ROOM_TEMPERATURE_K = 298.15
ELECTRON_BETA = 0.1

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "refutes Einstein",
    "refutes special relativity",
    "proof of the Riemann",
    '"PROVEN"',
    "status\": \"PROVEN\"",
)

Evaluator = Callable[[float], float]


def _codata_entry(
    *,
    symbol: str,
    value: float,
    unit: str,
    exact: bool,
    relative_standard_uncertainty: float,
    note: str,
) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "value": value,
        "unit": unit,
        "exact": exact,
        "relative_standard_uncertainty": relative_standard_uncertainty,
        "source": CODATA_SOURCE,
        "source_url": CODATA_SOURCE_URL,
        "note": note,
    }


# Exact SI defining constants and CODATA 2022 recommended values.
C_VACUUM = 299792458.0
H_PLANCK = 6.62607015e-34
HBAR = H_PLANCK / (2.0 * math.pi)
K_BOLTZMANN = 1.380649e-23
E_CHARGE = 1.602176634e-19
G_NEWTON_CODATA = 6.67430e-11
EPS0 = 8.8541878188e-12
M_ELECTRON = 9.1093837139e-31
K_COULOMB_CODATA = 1.0 / (4.0 * math.pi * EPS0)
ALPHA_FS = (E_CHARGE * E_CHARGE) / (4.0 * math.pi * EPS0 * HBAR * C_VACUUM)
BOHR_RADIUS = HBAR / (M_ELECTRON * C_VACUUM * ALPHA_FS)
COMPTON_BAR = HBAR / (M_ELECTRON * C_VACUUM)

CODATA_2022: dict[str, dict[str, Any]] = {
    "c": _codata_entry(
        symbol="c",
        value=C_VACUUM,
        unit="m s^-1",
        exact=True,
        relative_standard_uncertainty=0.0,
        note="SI defining constant; exact",
    ),
    "h": _codata_entry(
        symbol="h",
        value=H_PLANCK,
        unit="J Hz^-1",
        exact=True,
        relative_standard_uncertainty=0.0,
        note="SI defining constant; exact",
    ),
    "hbar": _codata_entry(
        symbol="hbar",
        value=HBAR,
        unit="J s",
        exact=True,
        relative_standard_uncertainty=0.0,
        note="derived as h/(2*pi) from the exact Planck constant",
    ),
    "k_B": _codata_entry(
        symbol="k_B",
        value=K_BOLTZMANN,
        unit="J K^-1",
        exact=True,
        relative_standard_uncertainty=0.0,
        note="SI defining constant; exact",
    ),
    "e": _codata_entry(
        symbol="e",
        value=E_CHARGE,
        unit="C",
        exact=True,
        relative_standard_uncertainty=0.0,
        note="SI defining constant; exact",
    ),
    "G": _codata_entry(
        symbol="G",
        value=G_NEWTON_CODATA,
        unit="m^3 kg^-1 s^-2",
        exact=False,
        relative_standard_uncertainty=2.2e-5,
        note="CODATA 2022 recommended value",
    ),
    "eps0": _codata_entry(
        symbol="eps0",
        value=EPS0,
        unit="F m^-1",
        exact=False,
        relative_standard_uncertainty=1.6e-10,
        note="CODATA 2022 recommended value",
    ),
    "m_e": _codata_entry(
        symbol="m_e",
        value=M_ELECTRON,
        unit="kg",
        exact=False,
        relative_standard_uncertainty=3.1e-10,
        note="CODATA 2022 recommended value",
    ),
}


def _relative_deviation(bridged: float, standard: float) -> float:
    if not (math.isfinite(bridged) and math.isfinite(standard)):
        raise ValueError("bridge values must be finite on the open-domain test point")
    scale = abs(standard)
    if scale == 0.0:
        return abs(bridged - standard)
    return abs(bridged - standard) / scale


def _order_estimate(dev_coarse: float, dev_fine: float, lam_coarse: float, lam_fine: float) -> float:
    if dev_coarse <= 0.0 or dev_fine <= 0.0:
        raise ValueError("convergence deviations must be positive")
    return math.log(dev_coarse / dev_fine) / math.log(lam_coarse / lam_fine)


def _canonical_json(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_digest(payload: Mapping[str, Any]) -> str:
    body = {key: value for key, value in payload.items() if key != "sha256_digest"}
    return hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()


def _bridge_specs() -> tuple[dict[str, Any], ...]:
    c = C_VACUUM
    v_electron = ELECTRON_BETA * c
    d_q = K_BOLTZMANN * ROOM_TEMPERATURE_K
    return (
        {
            "id": "sr_lorentz_gamma",
            "domain": "SR Lorentz",
            "expected_power": 2.0,
            "tolerance": 1.0e-8,
            "tolerance_note": "reference SR Lorentz relative bound used as a falsification criterion",
            "constants_used": ("c",),
            "test_point": {
                "v": v_electron,
                "c": c,
                "beta": ELECTRON_BETA,
                "chart": "electron mildly relativistic Lorentz factor at beta=0.1",
            },
            "standard": lambda: sr_lorentz_gamma_standard(v_electron, c),
            "bridged": lambda lam: sr_lorentz_gamma_bridged(v_electron, c, lam),
        },
        {
            "id": "sr_energy_momentum",
            "domain": "SR dispersion",
            "expected_power": 2.0,
            "tolerance": 1.0e-8,
            "tolerance_note": "reference SR energy-momentum relative bound used as a falsification criterion",
            "constants_used": ("c", "m_e"),
            "test_point": {
                "p": M_ELECTRON * c,
                "m": M_ELECTRON,
                "c": c,
                "chart": "electron energy-momentum dispersion at p = m_e c",
            },
            "standard": lambda: sr_energy_momentum_standard(M_ELECTRON * c, M_ELECTRON, c),
            "bridged": lambda lam: sr_energy_momentum_bridged(M_ELECTRON * c, M_ELECTRON, c, lam),
        },
        {
            "id": "sr_proper_time",
            "domain": "SR Lorentz",
            "expected_power": 2.0,
            "tolerance": 1.0e-8,
            "tolerance_note": "reference SR proper-time relative bound used as a falsification criterion",
            "constants_used": ("c",),
            "test_point": {
                "dt": 1.0,
                "v": v_electron,
                "c": c,
                "chart": "one-second coordinate interval at electron beta=0.1",
            },
            "standard": lambda: sr_proper_time_standard(1.0, v_electron, c),
            "bridged": lambda lam: sr_proper_time_bridged(1.0, v_electron, c, lam),
        },
        {
            "id": "sr_velocity_addition",
            "domain": "SR Lorentz",
            "expected_power": 2.0,
            "tolerance": 1.0e-8,
            "tolerance_note": "reference SR velocity-addition relative bound used as a falsification criterion",
            "constants_used": ("c",),
            "test_point": {
                "u": 0.3 * c,
                "v": 0.4 * c,
                "c": c,
                "chart": "collinear electron-scale speeds 0.3c and 0.4c",
            },
            "standard": lambda: sr_velocity_addition_standard(0.3 * c, 0.4 * c, c),
            "bridged": lambda lam: sr_velocity_addition_bridged(0.3 * c, 0.4 * c, c, lam),
        },
        {
            "id": "sr_doppler",
            "domain": "SR Doppler",
            "expected_power": 2.0,
            "tolerance": 1.0e-8,
            "tolerance_note": "reference SR longitudinal Doppler relative bound used as a falsification criterion",
            "constants_used": ("c",),
            "test_point": {
                "beta": ELECTRON_BETA,
                "v": v_electron,
                "c": c,
                "chart": "electron-scale longitudinal Doppler ratio at beta=0.1",
            },
            "standard": lambda: sr_doppler_standard(ELECTRON_BETA),
            "bridged": lambda lam: sr_doppler_bridged(ELECTRON_BETA, lam),
        },
        {
            "id": "gr_schwarzschild_horizon",
            "domain": "GR weak-field",
            "expected_power": 2.0,
            "tolerance": 1.0e-4,
            "tolerance_note": "reference GR weak-field redshift relative bound used as a falsification criterion",
            "constants_used": ("c", "G"),
            "test_point": {
                "r": EARTH_RADIUS_M,
                "mass": EARTH_MASS_KG,
                "c": c,
                "G": G_NEWTON_CODATA,
                "chart": "Earth-surface Schwarzschild redshift with CODATA G and c",
            },
            "standard": lambda: gr_schwarzschild_redshift_standard(EARTH_RADIUS_M, EARTH_MASS_KG, c),
            "bridged": lambda lam: gr_schwarzschild_redshift_bridged(
                EARTH_RADIUS_M, EARTH_MASS_KG, c, lam
            ),
        },
        {
            "id": "thermo_entropy_dissipation",
            "domain": "thermodynamics",
            "expected_power": 1.0,
            "tolerance": 1.0e-4,
            "tolerance_note": "reference Clausius relative bound used as a falsification criterion",
            "constants_used": ("k_B",),
            "test_point": {
                "dQ": d_q,
                "temperature": ROOM_TEMPERATURE_K,
                "t_ref": ROOM_TEMPERATURE_K,
                "chart": "room-temperature Clausius entropy for heat k_B T",
            },
            "standard": lambda: thermo_clausius_entropy_standard(d_q, ROOM_TEMPERATURE_K),
            "bridged": lambda lam: thermo_clausius_entropy_bridged(
                d_q, ROOM_TEMPERATURE_K, lam, ROOM_TEMPERATURE_K
            ),
        },
        {
            "id": "quantum_heisenberg",
            "domain": "Heisenberg",
            "expected_power": 1.0,
            "tolerance": 1.0e-3,
            "tolerance_note": "reference Heisenberg relative bound used as a falsification criterion",
            "constants_used": ("h", "hbar", "m_e", "c"),
            "test_point": {
                "delta_x": COMPTON_BAR,
                "hbar": HBAR,
                "length_ref": COMPTON_BAR,
                "chart": "electron reduced Compton wavelength Heisenberg floor",
            },
            "standard": lambda: quantum_min_momentum_standard(COMPTON_BAR, HBAR),
            "bridged": lambda lam: quantum_min_momentum_bridged(
                COMPTON_BAR, HBAR, lam, COMPTON_BAR
            ),
        },
        {
            "id": "em_maxwell_lorentz",
            "domain": "Maxwell-Lorentz",
            "expected_power": 2.0,
            "tolerance": 1.0e-6,
            "tolerance_note": "reference Coulomb / Maxwell-Lorentz relative bound used as a falsification criterion",
            "constants_used": ("e", "eps0", "h", "hbar", "m_e", "c"),
            "test_point": {
                "charge": E_CHARGE,
                "r": BOHR_RADIUS,
                "k_e": K_COULOMB_CODATA,
                "r_ref": BOHR_RADIUS,
                "chart": "elementary-charge Coulomb field at the Bohr radius",
            },
            "standard": lambda: em_coulomb_field_standard(E_CHARGE, BOHR_RADIUS, K_COULOMB_CODATA),
            "bridged": lambda lam: em_coulomb_field_bridged(
                E_CHARGE, BOHR_RADIUS, K_COULOMB_CODATA, lam, BOHR_RADIUS
            ),
        },
    )


def classify_lambda(lambda_coupling: float, lambda_max: float) -> str:
    """Classify a coupling against the falsification threshold.

    Values above λ_max are excluded at the reference tolerance.
    Values at or below λ_max are not yet excluded at that tolerance.
    Neither flag is a proof of physical validity.
    """
    if lambda_coupling > lambda_max:
        return EXCLUDED_STATUS
    return NOT_EXCLUDED_STATUS


def estimate_convergence(spec: Mapping[str, Any]) -> dict[str, Any]:
    standard = float(spec["standard"]())
    samples = []
    deviations = []
    for lam in CONVERGENCE_LAMBDAS:
        bridged = float(spec["bridged"](lam))
        deviation = _relative_deviation(bridged, standard)
        samples.append(
            {
                "lambda": lam,
                "bridged_value": bridged,
                "relative_deviation": deviation,
            }
        )
        deviations.append(deviation)
    p_coarse = _order_estimate(deviations[0], deviations[1], CONVERGENCE_LAMBDAS[0], CONVERGENCE_LAMBDAS[1])
    p_fine = _order_estimate(deviations[1], deviations[2], CONVERGENCE_LAMBDAS[1], CONVERGENCE_LAMBDAS[2])
    expected = float(spec["expected_power"])
    monotone = deviations[0] > deviations[1] > deviations[2] > 0.0
    passed = (
        monotone
        and abs(p_coarse - expected) <= ORDER_TOLERANCE_COARSE
        and abs(p_fine - expected) <= ORDER_TOLERANCE_FINE
    )
    return {
        "standard_value": standard,
        "samples": samples,
        "p_est": p_coarse,
        "p_est_fine": p_fine,
        "expected_power": expected,
        "monotone_decrease": monotone,
        "order_tolerance_coarse": ORDER_TOLERANCE_COARSE,
        "order_tolerance_fine": ORDER_TOLERANCE_FINE,
        "passed": passed,
        "note": (
            "p_est is the empirical order from λ=1e-2 to λ=1e-4. "
            "p_est_fine continues to λ=1e-6. Smooth O(λ) or the expected "
            "even power is a numerical recovery check, not a physical proof."
        ),
    }


def _bracket_lambda_max(deviation_fn: Callable[[float], float], tolerance: float) -> tuple[float, float]:
    lo = LAMBDA_SEARCH_MIN
    hi = LAMBDA_SEARCH_MAX
    dev_lo = deviation_fn(lo)
    dev_hi = deviation_fn(hi)
    if dev_lo > tolerance:
        raise ValueError("relative deviation already exceeds tolerance at the search floor")
    expand = 0
    while dev_hi <= tolerance:
        hi *= 2.0
        expand += 1
        if expand > 20:
            raise ValueError("could not bracket lambda_max within the search ceiling")
        dev_hi = deviation_fn(hi)
    return lo, hi


def bisect_lambda_max(spec: Mapping[str, Any]) -> dict[str, Any]:
    standard = float(spec["standard"]())
    tolerance = float(spec["tolerance"])

    def deviation_fn(lam: float) -> float:
        return _relative_deviation(float(spec["bridged"](lam)), standard)

    lo, hi = _bracket_lambda_max(deviation_fn, tolerance)
    log_lo = math.log(lo)
    log_hi = math.log(hi)
    for _ in range(BISECTION_ITERATIONS):
        mid_log = 0.5 * (log_lo + log_hi)
        mid = math.exp(mid_log)
        if deviation_fn(mid) > tolerance:
            log_hi = mid_log
        else:
            log_lo = mid_log
    # λ_max is the smallest λ at which the search reports a crossing of tol.
    # After log-bisection, hi is on the excluded side and lo is on the
    # not-yet-excluded side.
    lambda_max = math.exp(log_hi)
    deviation_at_max = deviation_fn(lambda_max)
    return {
        "lambda_max": lambda_max,
        "tolerance": tolerance,
        "relative_deviation_at_lambda_max": deviation_at_max,
        "search_min": LAMBDA_SEARCH_MIN,
        "search_max_initial": LAMBDA_SEARCH_MAX,
        "bisection_iterations": BISECTION_ITERATIONS,
        "method": "deterministic log-space bisection",
        "definition": (
            "lambda_max is the smallest λ > 0 located by deterministic "
            "bisection at which |bridge(λ) - std| / |std| exceeds the "
            "reference tolerance tol"
        ),
    }


def falsification_test(spec: Mapping[str, Any], lambda_max: float) -> dict[str, Any]:
    standard = float(spec["standard"]())
    tolerance = float(spec["tolerance"])
    lambda_above = lambda_max * ABOVE_FACTOR
    lambda_below = lambda_max * BELOW_FACTOR
    bridged_above = float(spec["bridged"](lambda_above))
    bridged_below = float(spec["bridged"](lambda_below))
    dev_above = _relative_deviation(bridged_above, standard)
    dev_below = _relative_deviation(bridged_below, standard)
    status_above = classify_lambda(lambda_above, lambda_max)
    status_below = classify_lambda(lambda_below, lambda_max)
    passed = (
        status_above == EXCLUDED_STATUS
        and status_below == NOT_EXCLUDED_STATUS
        and dev_above > tolerance
        and dev_below <= tolerance
        and status_above != "PROVEN"
        and status_below != "PROVEN"
    )
    return {
        "above": {
            "lambda": lambda_above,
            "bridged_value": bridged_above,
            "relative_deviation": dev_above,
            "status": status_above,
            "exceeds_tolerance": dev_above > tolerance,
        },
        "below": {
            "lambda": lambda_below,
            "bridged_value": bridged_below,
            "relative_deviation": dev_below,
            "status": status_below,
            "exceeds_tolerance": dev_below > tolerance,
        },
        "passed": passed,
        "interpretation": (
            "λ above λ_max is excluded at the reference tolerance. "
            "λ below λ_max is not yet excluded at that tolerance. "
            "Neither flag is a proof of physical validity."
        ),
    }


def analyze_bridge(spec: Mapping[str, Any]) -> dict[str, Any]:
    convergence = estimate_convergence(spec)
    exclusion = bisect_lambda_max(spec)
    test = falsification_test(spec, exclusion["lambda_max"])
    return {
        "id": spec["id"],
        "domain": spec["domain"],
        "constants_used": list(spec["constants_used"]),
        "codata_constants_used": {
            name: CODATA_2022[name]["value"] for name in spec["constants_used"]
        },
        "test_point": dict(spec["test_point"]),
        "tolerance": spec["tolerance"],
        "tolerance_note": spec["tolerance_note"],
        "standard_value": convergence["standard_value"],
        "convergence": convergence,
        "lambda_max": exclusion["lambda_max"],
        "exclusion": exclusion,
        "falsification_test": test,
        "epistemic_label": HYPOTHESIS_LABEL,
        "verification_status": VERIFICATION_STATUS,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "falsification_scope": FALSIFICATION_SCOPE,
        "falsification_label_ja": FALSIFICATION_LABEL_JA,
        "independent_replication": False,
        "peer_reviewed": False,
    }


def _epistemic_guardrails() -> dict[str, Any]:
    return {
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "falsification_scope": FALSIFICATION_SCOPE,
        "falsification_label_ja": FALSIFICATION_LABEL_JA,
        "excluded_status": EXCLUDED_STATUS,
        "not_excluded_status": NOT_EXCLUDED_STATUS,
        "below_threshold_is_not_proof": True,
        "mathematical_proof_of_physical_reality": False,
        "experimental_confirmation": False,
        "riemann_hypothesis_proof": False,
        "external_supercomputer_executed": False,
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": C_BIAS_ORIGIN,
        "history_value": HISTORY_VALUE,
        "history_status": HISTORY_STATUS,
        "note": (
            "Exclusion bounds are falsification criteria. λ > λ_max is "
            "excluded at the stated reference tolerance. λ < λ_max is only "
            "not yet excluded at that tolerance. Bridge entries remain "
            "hypotheses with physical_validity NOT_VERIFIED."
        ),
    }


def verify_falsification_package() -> dict[str, Any]:
    """Run CODATA, convergence, exclusion, and epistemic checks."""
    checks: list[dict[str, Any]] = []

    def _add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    _add("bridge_count", BRIDGE_COUNT == 9, f"bridge_count={BRIDGE_COUNT}")
    _add("offline_stdlib", OFFLINE_COMPATIBLE is True, "stdlib-only offline benchmark")
    _add(
        "codata_c_exact",
        CODATA_2022["c"]["value"] == 299792458.0 and CODATA_2022["c"]["exact"] is True,
        str(CODATA_2022["c"]["value"]),
    )
    _add(
        "codata_h_exact",
        CODATA_2022["h"]["value"] == 6.62607015e-34 and CODATA_2022["h"]["exact"] is True,
        str(CODATA_2022["h"]["value"]),
    )
    _add(
        "codata_hbar_from_h",
        abs(CODATA_2022["hbar"]["value"] - (H_PLANCK / (2.0 * math.pi))) == 0.0,
        str(CODATA_2022["hbar"]["value"]),
    )
    _add(
        "codata_k_B_exact",
        CODATA_2022["k_B"]["value"] == 1.380649e-23 and CODATA_2022["k_B"]["exact"] is True,
        str(CODATA_2022["k_B"]["value"]),
    )
    _add(
        "codata_e_exact",
        CODATA_2022["e"]["value"] == 1.602176634e-19 and CODATA_2022["e"]["exact"] is True,
        str(CODATA_2022["e"]["value"]),
    )
    _add(
        "codata_G",
        CODATA_2022["G"]["value"] == 6.67430e-11
        and CODATA_2022["G"]["relative_standard_uncertainty"] == 2.2e-5,
        str(CODATA_2022["G"]["value"]),
    )
    _add(
        "codata_eps0",
        CODATA_2022["eps0"]["value"] == 8.8541878188e-12
        and CODATA_2022["eps0"]["relative_standard_uncertainty"] == 1.6e-10,
        str(CODATA_2022["eps0"]["value"]),
    )
    _add(
        "codata_m_e",
        CODATA_2022["m_e"]["value"] == 9.1093837139e-31
        and CODATA_2022["m_e"]["relative_standard_uncertainty"] == 3.1e-10,
        str(CODATA_2022["m_e"]["value"]),
    )
    _add(
        "bridge_c_matches_codata",
        C_LIGHT == C_VACUUM,
        f"bridge_c={C_LIGHT}",
    )
    _add(
        "bridge_G_matches_codata",
        G_NEWTON == G_NEWTON_CODATA,
        f"bridge_G={G_NEWTON}",
    )
    _add(
        "history_kept",
        HISTORY_VALUE == 0.81649658 and HISTORY_STATUS == "RESOLVED_INPUT_ERROR",
        HISTORY_STATUS,
    )
    _add(
        "c_bias_origin_unconfirmed",
        "unconfirmed" in C_BIAS_ORIGIN,
        C_BIAS_ORIGIN,
    )
    _add(
        "kappa_identity",
        abs(KAPPA - 1.0 / 6.0) <= 1.0e-15,
        f"kappa={KAPPA}",
    )

    specs = _bridge_specs()
    _add(
        "nine_bridge_ids",
        tuple(spec["id"] for spec in specs) == BRIDGE_IDS,
        ",".join(spec["id"] for spec in specs),
    )

    bridges = []
    for spec in specs:
        row = analyze_bridge(spec)
        bridges.append(row)
        _add(
            f"{row['id']}.codata_constants",
            all(name in CODATA_2022 for name in row["constants_used"]),
            ",".join(row["constants_used"]),
        )
        _add(
            f"{row['id']}.convergence_order",
            row["convergence"]["passed"],
            (
                f"p_est={row['convergence']['p_est']:.6f} "
                f"p_est_fine={row['convergence']['p_est_fine']:.6f} "
                f"expected={row['convergence']['expected_power']}"
            ),
        )
        _add(
            f"{row['id']}.lambda_max",
            row["lambda_max"] > 0.0
            and row["falsification_test"]["above"]["relative_deviation"] > row["tolerance"]
            and row["falsification_test"]["below"]["relative_deviation"] <= row["tolerance"],
            f"lambda_max={row['lambda_max']:.16e} tol={row['tolerance']}",
        )
        _add(
            f"{row['id']}.falsification_test",
            row["falsification_test"]["passed"]
            and row["falsification_test"]["above"]["status"] == EXCLUDED_STATUS
            and row["falsification_test"]["below"]["status"] == NOT_EXCLUDED_STATUS,
            (
                f"above={row['falsification_test']['above']['status']} "
                f"below={row['falsification_test']['below']['status']}"
            ),
        )
        _add(
            f"{row['id']}.epistemic",
            row["epistemic_label"] == HYPOTHESIS_LABEL
            and row["physical_validity"] == PHYSICAL_VALIDITY
            and row["falsification_scope"] == FALSIFICATION_SCOPE
            and row["physical_validity_established"] is False,
            row["epistemic_label"],
        )

    passed = sum(1 for item in checks if item["passed"])
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "offline_compatible": OFFLINE_COMPATIBLE,
        "bridge_count": len(bridges),
        "passed_checks": passed,
        "total_checks": len(checks),
        "all_checks_passed": passed == len(checks),
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "falsification_scope": FALSIFICATION_SCOPE,
        "falsification_label_ja": FALSIFICATION_LABEL_JA,
        "codata_2022": CODATA_2022,
        "codata_source": CODATA_SOURCE,
        "codata_source_url": CODATA_SOURCE_URL,
        "derived_scales": {
            "k_e": K_COULOMB_CODATA,
            "alpha": ALPHA_FS,
            "bohr_radius_m": BOHR_RADIUS,
            "electron_reduced_compton_m": COMPTON_BAR,
            "earth_mass_kg": EARTH_MASS_KG,
            "earth_radius_m": EARTH_RADIUS_M,
            "note": (
                "k_e, alpha, Bohr radius, and the electron Compton wavelength "
                "are derived from CODATA 2022 constants. Earth mass and radius "
                "are conventional Earth-sphere chart scales, not CODATA "
                "fundamental constants."
            ),
        },
        "epistemic_guardrails": _epistemic_guardrails(),
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": C_BIAS_ORIGIN,
        "history": [
            {
                "value": HISTORY_VALUE,
                "status": HISTORY_STATUS,
                "note": "sqrt3 was checked as sqrt2; record kept",
            }
        ],
        "bridges": bridges,
        "checks": checks,
        "note": (
            "CODATA 2022 constants anchor the test points. Convergence order "
            "and λ_max are numerical falsification diagnostics. Values of λ "
            "above λ_max are excluded at the reference tolerance. Values below "
            "λ_max are not yet excluded at that tolerance. This is not a proof "
            "of physical validity, independent replication, or peer review."
        ),
    }
    dumped = json.dumps(payload, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in dumped:
            payload["all_checks_passed"] = False
            payload["checks"].append(
                {
                    "name": "forbidden_claim_marker",
                    "passed": False,
                    "detail": marker,
                }
            )
            payload["total_checks"] = len(payload["checks"])
            payload["passed_checks"] = sum(1 for item in payload["checks"] if item["passed"])
    payload["sha256_digest"] = sha256_digest(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = verify_falsification_package()
        if args.json or args.verify:
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(
                    f"verify passed_checks={report['passed_checks']}/"
                    f"{report['total_checks']} physical_validity={report['physical_validity']} "
                    f"falsification_scope={report['falsification_scope']} "
                    f"sha256={report['sha256_digest']}"
                )
                for item in report["checks"]:
                    mark = "PASS" if item["passed"] else "FAIL"
                    print(f"  {mark} {item['name']}: {item['detail']}")
        else:
            print(
                f"falsification benchmark laboratory v{LABORATORY_VERSION} "
                f"bridges={report['bridge_count']} "
                f"passed={report['passed_checks']}/{report['total_checks']}"
            )
            print("仮説 / NOT_VERIFIED / FALSIFICATION_BOUND / 反証基準")
        return 0 if report["all_checks_passed"] else 1
    except (TypeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
