import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from earth_1l_special_bridge import (
    BRIDGE_COUNT,
    BRIDGE_IDS,
    C_BIAS,
    C_BIAS_ORIGIN,
    DEFAULT_LAMBDA,
    FORBIDDEN_CLAIM_MARKERS,
    HISTORY_STATUS,
    HISTORY_VALUE,
    HYPOTHESIS_LABEL,
    KAPPA,
    LABORATORY_VERSION,
    PHYSICAL_VALIDITY,
    VERIFICATION_STATUS,
    circulation_parameters,
    evaluate_all,
    evaluate_bridge,
    export_catalog,
    family_breakdown,
    get_bridge,
    list_bridges,
    sr_lorentz_gamma_bridged,
    sr_lorentz_gamma_standard,
    standard_1l_limit_verified,
    standard_limit_residual,
    verify_package,
)


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FIELDS = (
    "id",
    "name_ja",
    "name_en",
    "family",
    "standard_formula",
    "correction_formula",
    "bridged_formula",
    "epistemic_label",
    "verification_status",
    "physical_validity",
    "regime_gap_addressed",
    "limitations",
)


def test_catalog_has_balanced_hypothesis_bridges():
    records = list_bridges()
    assert BRIDGE_COUNT == 9
    assert len(records) == 9
    assert [record["id"] for record in records] == list(BRIDGE_IDS)
    families = family_breakdown()
    assert families["special_relativity"] == 5
    assert families["general_relativity"] == 1
    assert families["thermodynamics"] == 1
    assert families["quantum"] == 1
    assert families["electromagnetism"] == 1
    assert sum(families.values()) == 9
    for record in records:
        for field in REQUIRED_FIELDS:
            assert record[field] not in (None, "")
        assert "standard_1l_limit_verified" not in record


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_standard_1l_limit_recovery_at_lambda_zero(bridge_id):
    record = get_bridge(bridge_id)
    residual = standard_limit_residual(bridge_id)
    assert residual == 0.0 or residual <= 1.0e-12 * max(
        abs(sr_lorentz_gamma_standard(0.6 * 299_792_458.0)), 1.0
    )
    assert standard_1l_limit_verified(bridge_id) is True
    row = evaluate_bridge(bridge_id, lambda_coupling=0.0)
    assert row["standard_1l_limit_verified"] is True
    assert row["lambda_coupling"] == 0.0
    assert row["bridged_is_finite"] is True
    assert math.isclose(
        row["bridged_value"],
        row["standard_value"],
        rel_tol=1.0e-12,
        abs_tol=0.0,
    )
    assert record["default_inputs"]


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_nonzero_coupling_is_finite_and_changes_the_value(bridge_id):
    row = evaluate_bridge(bridge_id, lambda_coupling=DEFAULT_LAMBDA)
    assert row["bridged_is_finite"] is True
    assert math.isfinite(row["bridged_value"])
    assert row["correction_delta_sakagami"] is not None
    assert math.isfinite(row["correction_delta_sakagami"])
    assert row["correction_delta_sakagami"] != 0.0
    assert row["bridged_value"] != row["standard_value"]


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_boundary_guard_returns_finite_values(bridge_id):
    row = evaluate_bridge(
        bridge_id, lambda_coupling=DEFAULT_LAMBDA, guarded_boundary=True
    )
    assert row["bridged_is_finite"] is True
    assert math.isfinite(row["bridged_value"])
    dumped = json.dumps(row, allow_nan=False)
    assert "NaN" not in dumped
    assert "Infinity" not in dumped


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_reversibility_round_trip(bridge_id):
    for lam in (0.0, DEFAULT_LAMBDA):
        row = evaluate_bridge(bridge_id, lambda_coupling=lam)
        reverse = row["reversibility"]
        assert reverse["checked"] is True
        assert reverse["reversible"] is True
        assert math.isfinite(reverse["residual"])


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_epistemic_label_invariants(bridge_id):
    record = get_bridge(bridge_id)
    row = evaluate_bridge(bridge_id)
    for payload in (record, row):
        assert payload["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
        assert payload["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
        assert payload["verification_status"] == VERIFICATION_STATUS
    assert record["physical_validity_established"] is False
    assert record["independent_replication"] is False
    assert record["peer_reviewed"] is False
    assert "仮説" in record["limitations"] or "Hypothesis" in record["limitations"]
    assert record["regime_gap_addressed"]
    assert "standard_1l_limit_verified" not in record


def test_package_rejects_forbidden_claims_and_keeps_history():
    catalog = export_catalog()
    summary = evaluate_all()
    report = verify_package()
    dumped = json.dumps(
        {"catalog": catalog, "summary": summary, "report": report},
        ensure_ascii=False,
    )
    for marker in FORBIDDEN_CLAIM_MARKERS:
        assert marker not in dumped
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert catalog["history"][0]["value"] == HISTORY_VALUE == 0.81649658
    assert catalog["history"][0]["status"] == HISTORY_STATUS == "RESOLVED_INPUT_ERROR"
    params = circulation_parameters()
    assert params["c_bias_formula"] == "1/(6*sqrt(3))"
    assert params["c_bias_origin"] == C_BIAS_ORIGIN
    assert "unconfirmed" in params["c_bias_origin"]
    assert abs(C_BIAS * math.sqrt(3.0) - KAPPA) <= 1.0e-15
    assert abs(KAPPA - 1.0 / 6.0) <= 1.0e-15
    assert summary["physical_validity_established"] is False
    assert summary["independent_replication"] is False
    assert summary["peer_reviewed"] is False
    assert summary["laboratory_version"] == LABORATORY_VERSION == "3.900"
    assert report["all_checks_passed"] is True
    assert report["passed_checks"] == report["total_checks"]
    assert report["physical_validity"] == "NOT_VERIFIED"


def test_lorentz_standard_matches_closed_form():
    gamma = sr_lorentz_gamma_standard(0.6 * 299_792_458.0)
    assert math.isclose(gamma, 1.25, rel_tol=0.0, abs_tol=1.0e-12)
    assert sr_lorentz_gamma_bridged(0.6 * 299_792_458.0, lambda_coupling=0.0) == gamma
    guarded = sr_lorentz_gamma_bridged(299_792_458.0, lambda_coupling=DEFAULT_LAMBDA)
    assert math.isfinite(guarded)
    assert guarded == 1.0 / (DEFAULT_LAMBDA * KAPPA)


def test_unknown_bridge_and_negative_lambda_are_rejected():
    with pytest.raises(ValueError):
        get_bridge("not-a-bridge")
    with pytest.raises(ValueError):
        evaluate_bridge("sr_lorentz_gamma", lambda_coupling=-0.1)
    with pytest.raises(ValueError):
        verify_package(lambda_coupling=0.0)


def test_cli_summary_json_and_verify():
    summary = subprocess.run(
        [sys.executable, str(ROOT / "earth_1l_special_bridge.py"), "--summary"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert summary.returncode == 0, summary.stderr
    assert "仮説" in summary.stdout
    assert "NOT_VERIFIED" in summary.stdout
    assert "ALL_GREEN" not in summary.stdout
    assert "111%" not in summary.stdout

    json_run = subprocess.run(
        [sys.executable, str(ROOT / "earth_1l_special_bridge.py"), "--json"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert json_run.returncode == 0, json_run.stderr
    payload = json.loads(json_run.stdout)
    assert payload["bridge_count"] == 9
    assert payload["finite_count"] == 9
    assert payload["standard_1l_limit_verified_count"] == 9
    assert payload["epistemic_label"] == "仮説"
    assert payload["physical_validity"] == "NOT_VERIFIED"
    assert payload["circulation_parameters"]["history_status"] == "RESOLVED_INPUT_ERROR"
    for row in payload["results"]:
        assert row["epistemic_label"] == "仮説"
        assert row["standard_1l_limit_verified"] is True
        assert "standard_1l_limit_verified" in row

    verify = subprocess.run(
        [
            sys.executable,
            str(ROOT / "earth_1l_special_bridge.py"),
            "--verify",
            "--json",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert verify.returncode == 0, verify.stderr
    report = json.loads(verify.stdout)
    assert report["all_checks_passed"] is True
    assert report["passed_checks"] == report["total_checks"]
    assert report["physical_validity"] == "NOT_VERIFIED"

    catalog = subprocess.run(
        [sys.executable, str(ROOT / "earth_1l_special_bridge.py"), "--catalog"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert catalog.returncode == 0, catalog.stderr
    exported = json.loads(catalog.stdout)
    assert exported["bridge_count"] == 9
    assert exported["history"][0]["value"] == 0.81649658
