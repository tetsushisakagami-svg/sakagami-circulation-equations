"""CODATA 2022 falsification exclusion-zone benchmark checks."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from earth_1l_special_bridge import BRIDGE_COUNT, BRIDGE_IDS
from falsification_benchmark import (
    C_BIAS_ORIGIN,
    CODATA_2022,
    EXCLUDED_STATUS,
    FALSIFICATION_LABEL_JA,
    FALSIFICATION_SCOPE,
    FORBIDDEN_CLAIM_MARKERS,
    HISTORY_STATUS,
    HISTORY_VALUE,
    H_PLANCK,
    HYPOTHESIS_LABEL,
    LABORATORY_VERSION,
    NOT_EXCLUDED_STATUS,
    PACKAGE_VERSION,
    PHYSICAL_VALIDITY,
    analyze_bridge,
    classify_lambda,
    main,
    sha256_digest,
    verify_falsification_package,
    _bridge_specs,
)


ROOT = Path(__file__).resolve().parents[1]


def test_codata_2022_constant_values_and_uncertainties():
    assert CODATA_2022["c"]["value"] == 299792458.0
    assert CODATA_2022["c"]["exact"] is True
    assert CODATA_2022["c"]["relative_standard_uncertainty"] == 0.0
    assert CODATA_2022["h"]["value"] == 6.62607015e-34
    assert CODATA_2022["h"]["exact"] is True
    assert CODATA_2022["hbar"]["value"] == H_PLANCK / (2.0 * math.pi)
    assert CODATA_2022["k_B"]["value"] == 1.380649e-23
    assert CODATA_2022["e"]["value"] == 1.602176634e-19
    assert CODATA_2022["G"]["value"] == 6.67430e-11
    assert CODATA_2022["G"]["relative_standard_uncertainty"] == 2.2e-5
    assert CODATA_2022["eps0"]["value"] == 8.8541878188e-12
    assert CODATA_2022["eps0"]["relative_standard_uncertainty"] == 1.6e-10
    assert CODATA_2022["m_e"]["value"] == 9.1093837139e-31
    assert CODATA_2022["m_e"]["relative_standard_uncertainty"] == 3.1e-10
    for entry in CODATA_2022.values():
        assert "CODATA 2022" in entry["source"]
        assert entry["source_url"].startswith("https://physics.nist.gov/")
        assert entry["unit"]
        assert "relative_standard_uncertainty" in entry


def test_nine_bridges_are_evaluated_at_codata_anchored_points():
    specs = _bridge_specs()
    assert BRIDGE_COUNT == 9
    assert tuple(spec["id"] for spec in specs) == BRIDGE_IDS
    report = verify_falsification_package()
    assert report["bridge_count"] == 9
    assert [row["id"] for row in report["bridges"]] == list(BRIDGE_IDS)
    for row in report["bridges"]:
        assert row["constants_used"]
        for name in row["constants_used"]:
            assert name in CODATA_2022
            assert row["codata_constants_used"][name] == CODATA_2022[name]["value"]
        assert row["test_point"]
        assert row["tolerance"] > 0.0


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_convergence_order_for_each_bridge(bridge_id):
    spec = next(item for item in _bridge_specs() if item["id"] == bridge_id)
    row = analyze_bridge(spec)
    convergence = row["convergence"]
    assert [sample["lambda"] for sample in convergence["samples"]] == [1.0e-2, 1.0e-4, 1.0e-6]
    deviations = [sample["relative_deviation"] for sample in convergence["samples"]]
    assert deviations[0] > deviations[1] > deviations[2] > 0.0
    expected = 1.0 if bridge_id in {"thermo_entropy_dissipation", "quantum_heisenberg"} else 2.0
    assert convergence["expected_power"] == expected
    assert abs(convergence["p_est"] - expected) <= 0.02
    assert abs(convergence["p_est_fine"] - expected) <= 0.05
    assert convergence["passed"] is True
    assert convergence["monotone_decrease"] is True


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_lambda_max_bisection_excludes_above_and_not_below(bridge_id):
    spec = next(item for item in _bridge_specs() if item["id"] == bridge_id)
    row = analyze_bridge(spec)
    lambda_max = row["lambda_max"]
    tol = row["tolerance"]
    above = row["falsification_test"]["above"]
    below = row["falsification_test"]["below"]
    assert lambda_max > 0.0
    assert above["lambda"] > lambda_max
    assert below["lambda"] < lambda_max
    assert above["relative_deviation"] > tol
    assert below["relative_deviation"] <= tol
    assert above["status"] == EXCLUDED_STATUS == "EXCLUDED_AT_REFERENCE_TOLERANCE"
    assert below["status"] == NOT_EXCLUDED_STATUS == "NOT_EXCLUDED_AT_REFERENCE_TOLERANCE"
    assert classify_lambda(above["lambda"], lambda_max) == EXCLUDED_STATUS
    assert classify_lambda(below["lambda"], lambda_max) == NOT_EXCLUDED_STATUS
    assert above["status"] != "PROVEN"
    assert below["status"] != "PROVEN"
    assert row["falsification_test"]["passed"] is True


def test_verify_report_keeps_strict_epistemic_labels():
    report = verify_falsification_package()
    dumped = json.dumps(report, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        assert marker not in dumped
    assert "PROVEN" not in dumped
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert report["all_checks_passed"] is True
    assert report["passed_checks"] == report["total_checks"]
    assert report["laboratory_version"] == LABORATORY_VERSION == "3.800"
    assert report["package_version"] == PACKAGE_VERSION == "3.300"
    assert report["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
    assert report["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert report["physical_validity_established"] is False
    assert report["independent_replication"] is False
    assert report["peer_reviewed"] is False
    assert report["falsification_scope"] == FALSIFICATION_SCOPE == "FALSIFICATION_BOUND"
    assert report["falsification_label_ja"] == FALSIFICATION_LABEL_JA == "反証基準"
    assert report["history"][0]["value"] == HISTORY_VALUE == 0.81649658
    assert report["history"][0]["status"] == HISTORY_STATUS == "RESOLVED_INPUT_ERROR"
    assert report["c_bias"] == "1/(6*sqrt(3))"
    assert report["c_bias_origin"] == C_BIAS_ORIGIN
    assert "unconfirmed" in report["c_bias_origin"]
    assert report["epistemic_guardrails"]["below_threshold_is_not_proof"] is True
    assert report["sha256_digest"] == sha256_digest(report)
    assert len(report["sha256_digest"]) == 64
    for row in report["bridges"]:
        assert row["epistemic_label"] == "仮説"
        assert row["physical_validity"] == "NOT_VERIFIED"
        assert row["falsification_scope"] == "FALSIFICATION_BOUND"
        assert row["falsification_test"]["below"]["status"] != "PROVEN"


def test_cli_verify_json_is_deterministic_and_labeled():
    command = [
        sys.executable,
        str(ROOT / "falsification_benchmark.py"),
        "--verify",
        "--json",
    ]
    first = subprocess.run(command, cwd=ROOT, check=False, capture_output=True, text=True)
    second = subprocess.run(command, cwd=ROOT, check=False, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    assert first.stdout == second.stdout
    payload = json.loads(first.stdout)
    assert payload["all_checks_passed"] is True
    assert payload["passed_checks"] == payload["total_checks"]
    assert payload["bridge_count"] == 9
    assert payload["epistemic_label"] == "仮説"
    assert payload["physical_validity"] == "NOT_VERIFIED"
    assert payload["falsification_scope"] == "FALSIFICATION_BOUND"
    assert payload["sha256_digest"]
    assert "PROVEN" not in first.stdout
    assert "ALL_GREEN" not in first.stdout
    assert "111%" not in first.stdout
    ids = [row["id"] for row in payload["bridges"]]
    assert ids == list(BRIDGE_IDS)
    for row in payload["bridges"]:
        assert "lambda_max" in row
        assert "convergence" in row
        assert row["codata_constants_used"]
        assert row["falsification_test"]["above"]["status"] == EXCLUDED_STATUS
        assert row["falsification_test"]["below"]["status"] == NOT_EXCLUDED_STATUS


def test_console_entry_point_and_help_exit_cleanly():
    try:
        code = main(["--help"])
    except SystemExit as exc:
        code = exc.code
    assert code in (0, None)
    code = main(["--verify", "--json"])
    assert code == 0
