"""Arbitrary-precision, interval-enclosure, and C99 kernel checks."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

from earth_1l_special_bridge import BRIDGE_COUNT, BRIDGE_IDS, C_BIAS, HISTORY_STATUS, HISTORY_VALUE
from precision_and_interval_audit import (
    AUDIT_SCOPE,
    BENCHMARK_SCOPE,
    C_BIAS_ORIGIN,
    C_RELATIVE_TOLERANCE,
    FORBIDDEN_CLAIM_MARKERS,
    GCC_FLAGS,
    HYPOTHESIS_LABEL,
    KERNEL_SOURCE,
    LABORATORY_VERSION,
    MPMATH_AVAILABLE,
    OBSERVATION_LABEL,
    PACKAGE_VERSION,
    PHYSICAL_VALIDITY,
    REPORT_DIGITS,
    WORK_PREC,
    compile_c_kernel,
    decimal_bridge_intervals,
    decimal_constant_intervals,
    gcc_available,
    hp_bridge_values,
    hp_constants,
    main,
    mpmath_bridge_intervals,
    python_float64_bridge_values,
    report_50,
    run_c_kernel,
    sha256_digest,
    verify_precision_package,
)


ROOT = Path(__file__).resolve().parents[1]


def test_fifty_digit_decimal_constants_and_history():
    constants = hp_constants()
    assert WORK_PREC == 60
    assert REPORT_DIGITS == 50
    c_bias_text = report_50(constants["c_bias"])
    sqrt_text = report_50(constants["sqrt_2_3"])
    assert c_bias_text.startswith("9.6225044864937627418191463416992909274600291878354e-2")
    assert sqrt_text.startswith("8.1649658092772603273242802490196379732198249355222e-1")
    assert abs(float(constants["sqrt_2_3"]) - HISTORY_VALUE) < 5.0e-9
    assert HISTORY_VALUE == 0.81649658
    assert HISTORY_STATUS == "RESOLVED_INPUT_ERROR"
    assert "unconfirmed" in C_BIAS_ORIGIN
    sixth = Decimal(1) / Decimal(6)
    # kappa = 1/6 is an identity of the chosen normalization, checked at 50 digits.
    assert report_50(constants["kappa"]).startswith("1.6666666666666666666666666666666666666666666666667e-1")
    assert abs(constants["c_bias"] - Decimal(str(C_BIAS))) < Decimal("1e-15")
    assert sixth > 0


def test_decimal_interval_enclosures_contain_high_precision_values():
    constants = hp_constants()
    intervals = decimal_constant_intervals()
    for name in ("c_bias", "kappa", "sqrt_2_3", "sqrt3"):
        enclosure = intervals[name]
        assert enclosure.lo <= enclosure.hi
        assert enclosure.lo <= constants[name] <= enclosure.hi

    hp_bridges = hp_bridge_values()
    bridge_intervals = decimal_bridge_intervals()
    assert tuple(hp_bridges) == BRIDGE_IDS
    for bridge_id in BRIDGE_IDS:
        enclosure = bridge_intervals[bridge_id]
        value = hp_bridges[bridge_id]
        assert enclosure.lo <= value <= enclosure.hi
        float64_value = python_float64_bridge_values()[bridge_id]
        assert math.isfinite(float64_value)


@pytest.mark.skipif(not MPMATH_AVAILABLE, reason="mpmath is optional")
def test_mpmath_iv_enclosures_when_installed():
    pytest.importorskip("mpmath")
    report = verify_precision_package(include_c_kernel=False)
    assert report["mpmath_available"] is True
    for name, row in report["constants"].items():
        assert row["mpmath_iv"] is not None
        assert row["mpmath_iv_contains_hp"] is True
        lo = Decimal(row["mpmath_iv"]["lo"])
        hi = Decimal(row["mpmath_iv"]["hi"])
        assert lo <= hi
    mp_bridges = mpmath_bridge_intervals()
    assert mp_bridges is not None
    hp_bridges = hp_bridge_values()
    for bridge_id in BRIDGE_IDS:
        lo = Decimal(mp_bridges[bridge_id]["lo"])
        hi = Decimal(mp_bridges[bridge_id]["hi"])
        assert lo <= hp_bridges[bridge_id] <= hi


def test_float64_outputs_lie_inside_verified_error_envelopes():
    report = verify_precision_package(include_c_kernel=False)
    for row in report["bridges"]:
        error = row["rounding_error"]
        assert error["within_envelope"] is True
        assert error["absolute_error"] >= 0.0
        assert error["relative_error"] >= 0.0
        assert "ulp" in error
        lo = Decimal(row["decimal_interval"]["lo"])
        hi = Decimal(row["decimal_interval"]["hi"])
        assert lo <= hi


@pytest.mark.skipif(not gcc_available(), reason="gcc is required for the C99 kernel check")
def test_c99_kernel_compiles_with_wall_wextra_werror_and_matches_python(tmp_path):
    assert KERNEL_SOURCE.is_file()
    binary = compile_c_kernel(str(tmp_path))
    completed = subprocess.run(
        ["gcc", *GCC_FLAGS, str(KERNEL_SOURCE), "-lm", "-o", str(tmp_path / "strict_kernel")],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    payload = run_c_kernel(binary, ["--verify"])
    python_values = python_float64_bridge_values()
    rel_bias = abs(float(payload["c_bias"]) - float(C_BIAS)) / abs(float(C_BIAS))
    assert rel_bias <= C_RELATIVE_TOLERANCE
    for bridge_id in BRIDGE_IDS:
        c_value = float(payload["bridges"][bridge_id])
        py_value = python_values[bridge_id]
        rel = abs(c_value - py_value) / max(abs(py_value), 1.0e-30)
        assert rel <= C_RELATIVE_TOLERANCE
    dumped = json.dumps(payload, ensure_ascii=False)
    assert "NOT_VERIFIED" in dumped
    assert "仮説" in dumped
    for marker in FORBIDDEN_CLAIM_MARKERS:
        assert marker not in dumped


def test_cli_verify_json_reports_precision_audit_and_epistemic_guardrails(capsys):
    code = main(["--verify", "--json"])
    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert code == 0
    assert report["all_checks_passed"] is True
    assert report["passed_checks"] == report["total_checks"]
    assert report["laboratory_version"] == LABORATORY_VERSION == "4.106"
    assert report["package_version"] == PACKAGE_VERSION == "4.106"
    assert report["bridge_count"] == BRIDGE_COUNT == 9
    assert report["audit_scope"] == AUDIT_SCOPE == "NUMERICAL_PRECISION_AUDIT"
    assert report["benchmark_scope"] == BENCHMARK_SCOPE == "LOCAL_BENCHMARK_ONLY"
    assert report["observation_label"] == OBSERVATION_LABEL == "観測"
    assert report["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
    assert report["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert report["physical_validity_established"] is False
    assert report["independent_replication"] is False
    assert report["peer_reviewed"] is False
    assert report["c_kernel_available"] is gcc_available()
    assert report["history"][0]["value"] == 0.81649658
    assert report["history"][0]["status"] == "RESOLVED_INPUT_ERROR"
    assert "unconfirmed" in report["c_bias_origin"]
    digest = sha256_digest(report)
    assert report["sha256_digest"] == digest
    dumped = json.dumps(report, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        assert marker not in dumped
    guardrails = report["epistemic_guardrails"]
    assert guardrails["rounding_bounds_are_not_physical_truth"] is True
    assert guardrails["c_python_parity_is_not_physical_truth"] is True
    assert guardrails["mathematical_proof_of_physical_reality"] is False
    assert guardrails["riemann_hypothesis_proof"] is False
    assert guardrails["external_supercomputer_executed"] is False


def test_verify_cli_subprocess_json():
    completed = subprocess.run(
        [sys.executable, str(ROOT / "precision_and_interval_audit.py"), "--verify", "--json"],
        check=False,
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads(completed.stdout)
    assert report["all_checks_passed"] is True
    assert report["audit_scope"] == "NUMERICAL_PRECISION_AUDIT"


def test_source_keeps_precision_guardrails():
    text = (ROOT / "precision_and_interval_audit.py").read_text(encoding="utf-8")
    kernel = KERNEL_SOURCE.read_text(encoding="utf-8")
    for blob in (text, kernel):
        assert "NOT_VERIFIED" in blob
        assert "仮説" in blob
        assert "0.81649658" in blob
        assert "RESOLVED_INPUT_ERROR" in blob
        assert "unconfirmed" in blob
    assert "ALL_GREEN" not in kernel
    assert "111%" not in kernel
    assert "NUMERICAL_PRECISION_AUDIT" in text
    assert "LOCAL_BENCHMARK_ONLY" in text
    report = verify_precision_package(include_c_kernel=False)
    dumped = json.dumps(report, ensure_ascii=False)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert shutil.which("python3") is not None
