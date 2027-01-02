import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from earth_1l_special_bridge import BRIDGE_COUNT, BRIDGE_IDS
from symbolic_verification import (
    C_BIAS_ORIGIN,
    FORBIDDEN_CLAIM_MARKERS,
    HISTORY_STATUS,
    HISTORY_VALUE,
    HYPOTHESIS_LABEL,
    LABORATORY_VERSION,
    NUMERIC_RTOL,
    OBSERVATION_LABEL,
    PACKAGE_VERSION,
    PHYSICAL_VALIDITY,
    SYMBOLIC_LIMIT_STATUS,
    SYMBOLIC_SCOPE,
    SYMPY_AVAILABLE,
    analyze_bridge,
    symbolic_bridge_catalog,
    verify_symbolic_package,
)


ROOT = Path(__file__).resolve().parents[1]
EVEN_O_LAMBDA_IDS = {
    "sr_lorentz_gamma",
    "sr_energy_momentum",
    "sr_proper_time",
    "sr_velocity_addition",
    "sr_doppler",
    "gr_schwarzschild_horizon",
    "em_maxwell_lorentz",
}
LINEAR_O_LAMBDA = {
    "thermo_entropy_dissipation": "-T_ref*dQ*kappa*lam/T**2",
    "quantum_heisenberg": "-L_ref*hbar*kappa*lam/(2*delta_x**2)",
    "gr_weak_field_potential": "G*M*kappa*lam*r_s/r**2",
}


pytestmark = pytest.mark.skipif(not SYMPY_AVAILABLE, reason="sympy is required")


def test_sympy_is_available_for_ci():
    assert SYMPY_AVAILABLE is True


def test_catalog_matches_the_nine_numeric_bridges():
    catalog = symbolic_bridge_catalog()
    assert BRIDGE_COUNT == 9
    assert len(catalog) == 9
    assert tuple(entry["id"] for entry in catalog) == BRIDGE_IDS
    for entry in catalog:
        assert entry["standard_formula"]
        assert entry["bridged_formula"]
        assert "lambda" in entry["dimensionless_ratios"] or "lambda" in str(
            entry["dimensionless_ratios"]
        )


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_symbolic_limit_recovers_standard_formula(bridge_id):
    entry = next(item for item in symbolic_bridge_catalog() if item["id"] == bridge_id)
    report = analyze_bridge(entry)
    assert report["symbolic_limit_verified"] is True
    assert report["limit_residual"] == "0"
    assert report["symbolic_limit_status"] == SYMBOLIC_LIMIT_STATUS
    assert report["algebraic_consistency_label"] == OBSERVATION_LABEL
    assert report["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
    assert report["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert report["symbolic_scope"] == SYMBOLIC_SCOPE


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_first_order_series_reports_o_lambda_term(bridge_id):
    entry = next(item for item in symbolic_bridge_catalog() if item["id"] == bridge_id)
    report = analyze_bridge(entry)
    assert report["first_order_series"]
    assert report["o_lambda_term_latex"]
    if bridge_id in EVEN_O_LAMBDA_IDS:
        assert report["o_lambda_term"] == "0"
    else:
        assert report["o_lambda_term"] == LINEAR_O_LAMBDA[bridge_id]
        assert "lam" in report["o_lambda_term"]


def test_weak_field_companion_limit_and_linear_correction():
    entry = next(
        item for item in symbolic_bridge_catalog() if item["id"] == "gr_schwarzschild_horizon"
    )
    report = analyze_bridge(entry)
    companion = report["companions"][0]
    assert companion["id"] == "gr_weak_field_potential"
    assert companion["symbolic_limit_verified"] is True
    assert companion["o_lambda_term"] == LINEAR_O_LAMBDA["gr_weak_field_potential"]
    assert companion["dimensional_consistency"]["passed"] is True
    assert companion["epistemic_label"] == "仮説"
    assert companion["physical_validity"] == "NOT_VERIFIED"


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_dimensional_consistency_keeps_standard_dimensions(bridge_id):
    entry = next(item for item in symbolic_bridge_catalog() if item["id"] == bridge_id)
    report = analyze_bridge(entry)
    dims = report["dimensional_consistency"]
    assert dims["passed"] is True
    assert dims["lambda_dimensionless"] is True
    assert dims["kappa_dimensionless"] is True
    assert dims["dimensionally_identical"] is True
    assert dims["standard_dimension"] == dims["bridged_dimension"]
    joined = " ".join(dims["dimensionless_ratios"])
    assert "lambda" in joined


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_symbolic_numeric_cross_check_matches_bridge_package(bridge_id):
    entry = next(item for item in symbolic_bridge_catalog() if item["id"] == bridge_id)
    report = analyze_bridge(entry)
    cross = report["numeric_cross_check"]
    assert cross["passed"] is True
    assert cross["rtol"] == NUMERIC_RTOL == 1.0e-12
    assert len(cross["samples"]) >= 3
    for sample in cross["samples"]:
        assert sample["passed"] is True
        assert sample["relative_error"] < 1.0e-12
        assert math.isfinite(sample["symbolic_value"])
        assert math.isfinite(sample["numeric_value"])
        assert sample["lambda_coupling"] > 0.0


def test_verify_package_guardrails_and_history():
    report = verify_symbolic_package()
    dumped = json.dumps(report, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        assert marker not in dumped
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert report["all_checks_passed"] is True
    assert report["passed_checks"] == report["total_checks"]
    assert report["bridge_count"] == 9
    assert report["laboratory_version"] == LABORATORY_VERSION == "4.105"
    assert report["package_version"] == PACKAGE_VERSION == "3.100"
    assert report["epistemic_label"] == "仮説"
    assert report["physical_validity"] == "NOT_VERIFIED"
    assert report["physical_validity_established"] is False
    assert report["independent_replication"] is False
    assert report["peer_reviewed"] is False
    assert report["symbolic_scope"] == "ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY"
    assert report["symbolic_limit_status"] == "SYMBOLIC_LIMIT_VERIFIED"
    assert report["algebraic_consistency_label"] == "観測"
    assert report["history"][0]["value"] == HISTORY_VALUE == 0.81649658
    assert report["history"][0]["status"] == HISTORY_STATUS == "RESOLVED_INPUT_ERROR"
    assert report["c_bias"] == "1/(6*sqrt(3))"
    assert report["c_bias_origin"] == C_BIAS_ORIGIN
    assert "unconfirmed" in report["c_bias_origin"]
    for row in report["bridges"]:
        assert row["epistemic_label"] == "仮説"
        assert row["physical_validity"] == "NOT_VERIFIED"
        assert row["symbolic_limit_verified"] is True


def test_cli_verify_json_is_deterministic_and_labeled():
    command = [
        sys.executable,
        str(ROOT / "symbolic_verification.py"),
        "--verify",
        "--json",
    ]
    first = subprocess.run(
        command, cwd=ROOT, check=False, capture_output=True, text=True
    )
    second = subprocess.run(
        command, cwd=ROOT, check=False, capture_output=True, text=True
    )
    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    assert first.stdout == second.stdout
    payload = json.loads(first.stdout)
    assert payload["all_checks_passed"] is True
    assert payload["passed_checks"] == payload["total_checks"]
    assert payload["bridge_count"] == 9
    assert payload["epistemic_label"] == "仮説"
    assert payload["physical_validity"] == "NOT_VERIFIED"
    assert payload["symbolic_scope"] == "ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY"
    assert payload["symbolic_limit_status"] == "SYMBOLIC_LIMIT_VERIFIED"
    assert "ALL_GREEN" not in first.stdout
    assert "111%" not in first.stdout
    ids = [row["id"] for row in payload["bridges"]]
    assert ids == list(BRIDGE_IDS)
    for row in payload["bridges"]:
        assert "symbolic_limit" in row
        assert "o_lambda_term" in row
        assert "dimensional_consistency" in row
        assert "numeric_cross_check" in row
        assert row["epistemic_label"] == "仮説"
        assert row["physical_validity"] == "NOT_VERIFIED"


def test_cli_without_sympy_reports_clear_error(monkeypatch):
    import symbolic_verification as module

    monkeypatch.setattr(module, "SYMPY_AVAILABLE", False)
    monkeypatch.setattr(module, "SYMPY_IMPORT_ERROR", "simulated missing sympy")
    code = module.main(["--verify", "--json"])
    assert code == 2
