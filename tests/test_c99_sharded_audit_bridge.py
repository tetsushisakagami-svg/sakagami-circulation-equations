"""C99 sharded invariant kernel compile, parity, and scale checks.

Pytest collected test items remain distinct from sharded verified invariant
cases. The 1,111,111 and 11,111,111 figures are case counts, not pytest
collection counts.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from c99_sharded_audit_bridge import (
    GCC_FLAGS,
    KERNEL_SOURCE,
    MILESTONE_REST_GATED,
    ORBIT_ATOL,
    SCALE_CASES,
    SCALE_REST_GATED,
    SCALE_SHARDS,
    compile_command,
    gcc_available,
    python_batch_digest,
    run_c_kernel,
)
from sharded_invariant_scale import (
    DEFAULT_SHARD_SIZE,
    SYMMETRY_ATOL,
    TARGET_MILESTONE,
    expected_rest_gated_cases,
    plan_shards,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def c99_audit_report():
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "c99_sharded_audit_bridge.py"),
            "--verify",
            "--json",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr or completed.stdout or "bridge --verify failed")
    return json.loads(completed.stdout)


def test_strict_c99_compile_with_wall_wextra_werror():
    assert gcc_available()
    assert KERNEL_SOURCE.is_file()
    source = KERNEL_SOURCE.read_text(encoding="utf-8")
    assert "NOT_VERIFIED" in source
    assert "仮説" in source
    assert "0.81649658" in source
    assert "RESOLVED_INPUT_ERROR" in source
    assert "ALL_GREEN" not in source
    assert "111%" not in source
    with tempfile.TemporaryDirectory(prefix="sakagami-c99-compile-") as tmpdir:
        binary = str(Path(tmpdir) / "sharded_invariant_kernel")
        command = compile_command(binary)
        assert command[:1] == ["gcc"]
        for flag in GCC_FLAGS:
            assert flag in command
        assert "-lm" in command
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
        )
        assert completed.returncode == 0, completed.stderr
        assert completed.stderr.strip() == ""
        probe = run_c_kernel(binary, 2500, 1000, 1)
        assert probe["cases_passed"] == 2500
        assert probe["cases_failed"] == 0
        assert probe["physical_validity"] == "NOT_VERIFIED"


def test_python_vs_c99_exact_cross_verification_at_milestone(c99_audit_report):
    report = c99_audit_report
    python_report = report["python_milestone"]
    c_one = report["c99_one_thread"]
    assert report["all_checks_passed"] is True
    assert python_report["cases_passed"] == TARGET_MILESTONE == 1_111_111
    assert c_one["cases_passed"] == 1_111_111
    assert c_one["cases_failed"] == 0
    assert c_one["rest_gated_cases"] == MILESTONE_REST_GATED == 222_215
    assert python_report["rest_gated_cases"] == 222_215
    assert c_one["max_symmetry_residual"] == 0.0
    assert c_one["max_symmetry_residual"] <= SYMMETRY_ATOL
    assert abs(c_one["max_orbit_abs"] - python_report["max_orbit_abs"]) <= ORBIT_ATOL
    assert c_one["batch_digest"] == python_report["batch_digest"]
    assert len(c_one["batch_digest"]) == 64
    names = {item["name"] for item in report["checks"]}
    assert "milestone_batch_digest_exact" in names
    assert all(item["passed"] for item in report["checks"])


def test_one_thread_vs_multi_thread_determinism(c99_audit_report):
    one = c99_audit_report["c99_one_thread"]
    multi = c99_audit_report["c99_multi_thread"]
    assert one["cases_passed"] == multi["cases_passed"] == 1_111_111
    assert one["cases_failed"] == multi["cases_failed"] == 0
    assert one["rest_gated_cases"] == multi["rest_gated_cases"] == 222_215
    assert one["max_symmetry_residual"] == multi["max_symmetry_residual"]
    assert one["max_orbit_abs"] == multi["max_orbit_abs"]
    assert one["batch_digest"] == multi["batch_digest"]
    assert math.isclose(one["orbit_checksum"], multi["orbit_checksum"], rel_tol=1e-8, abs_tol=1e-4)
    assert math.isclose(one["delta_checksum"], multi["delta_checksum"], rel_tol=1e-8, abs_tol=1e-4)
    assert one["threads"] == 1
    assert multi["threads"] >= 2


def test_c99_scale_audit_and_python_batch_digest(c99_audit_report):
    scale = c99_audit_report["c99_scale"]
    shards = plan_shards(SCALE_CASES, shard_size=DEFAULT_SHARD_SIZE)
    recomputed = python_batch_digest(
        SCALE_CASES,
        DEFAULT_SHARD_SIZE,
        scale["cases_passed"],
        scale["rest_gated_cases"],
        scale["max_symmetry_residual"],
        scale["max_orbit_abs"],
    )
    assert scale["cases_passed"] == SCALE_CASES == 11_111_111
    assert scale["cases_failed"] == 0
    assert scale["shards_executed"] == SCALE_SHARDS == 1_112
    assert len(shards) == 1_112
    assert scale["rest_gated_cases"] == SCALE_REST_GATED == 2_222_219
    assert scale["rest_gated_cases"] == expected_rest_gated_cases(SCALE_CASES)
    assert scale["max_symmetry_residual"] <= SYMMETRY_ATOL
    assert scale["batch_digest"] == recomputed
    assert scale["batch_digest"] == c99_audit_report["scale_python_recomputed_batch_digest"]
    assert scale["elapsed_seconds"] > 0.0
    assert scale["peak_rss_kb"] > 0


def test_cli_verify_json_emits_epistemic_disclaimer(c99_audit_report):
    report = c99_audit_report
    assert report["all_checks_passed"] is True
    assert report["laboratory_version"] == "4.106"
    assert report["physical_validity"] == "NOT_VERIFIED"
    assert report["epistemic_label"] == "仮説"
    assert report["mathematical_proof_status"] == "UNPROVEN_THOUGHT_EXPERIMENT"
    assert report["c99_one_thread"]["cases_passed"] == 1_111_111
    assert report["c99_scale"]["cases_passed"] == 11_111_111
    assert report["metrics"]["optional_local_benchmark"]["run_on_every_ci_pr"] is False
    assert report["metrics"]["optional_local_benchmark"]["external_supercomputer_executed"] is False
    assert "pytest" in report["pytest_collection_note"]
    assert "NOT_VERIFIED" in report["epistemic_disclaimer"]
    dumped = json.dumps(report, ensure_ascii=False)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert report["history"][0]["value"] == 0.81649658
    assert report["history"][0]["status"] == "RESOLVED_INPUT_ERROR"


def test_interrupted_python_phase_does_not_start_scale_kernel(monkeypatch, capsys):
    import c99_sharded_audit_bridge as bridge

    calls: list[int] = []

    def fake_compile(tmpdir):
        return "binary"

    def fake_run(binary, total_cases, shard_size, threads):
        calls.append(total_cases)
        return {
            "cases_passed": total_cases,
            "cases_failed": 0,
            "rest_gated_cases": 0,
            "max_symmetry_residual": 0.0,
            "max_orbit_abs": 1.0,
            "batch_digest": "0" * 64,
            "threads": threads,
        }

    def fake_python(**kwargs):
        return {
            "status": "INTERRUPTED",
            "all_checks_passed": False,
            "cases_checked": 5,
            "cases_aborted": 100,
            "shards_done": 0,
            "shards_total": 1,
            "status_note": (
                "INTERRUPTED: the run stopped before the requested shard range finished; "
                "it is not a PASS for the requested range."
            ),
        }

    monkeypatch.setattr(bridge, "compile_sharded_kernel", fake_compile)
    monkeypatch.setattr(bridge, "run_c_kernel", fake_run)
    monkeypatch.setattr(bridge, "verify_sharded_invariant_scale", fake_python)
    code = bridge.main(
        [
            "--verify",
            "--json",
            "--total-cases",
            "100",
            "--shard-size",
            "100",
            "--threads",
            "2",
        ]
    )
    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert code == 130
    assert report["status"] == "INTERRUPTED"
    assert report["all_checks_passed"] is False
    assert report["cases_checked"] == 5
    assert report["cases_aborted"] == 100
    assert report["shards_done"] == 0
    assert report["shards_total"] == 1
    assert SCALE_CASES not in calls
    assert calls == [100, 100]
    assert "INTERRUPTED:" in captured.err


def test_c99_sigterm_returns_130_and_interrupted_json():
    import signal
    import time

    proc = subprocess.Popen(
        [
            sys.executable,
            str(ROOT / "c99_sharded_audit_bridge.py"),
            "--verify",
            "--json",
            "--total-cases",
            "20000",
            "--shard-size",
            "10000",
            "--threads",
            "1",
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(0.2)
    if proc.poll() is None:
        proc.send_signal(signal.SIGTERM)
    stdout, stderr = proc.communicate(timeout=30)
    assert proc.returncode == 130, (proc.returncode, stdout, stderr)
    report = json.loads(stdout)
    assert report["status"] == "INTERRUPTED"
    assert report["all_checks_passed"] is False
    assert report["status"] != "PASS"
    for key in ("cases_checked", "cases_aborted", "shards_done", "shards_total"):
        assert key in report
    assert report["shards_total"] == 2
    assert report["cases_checked"] + report["cases_aborted"] <= 20000
    assert "INTERRUPTED:" in stderr
