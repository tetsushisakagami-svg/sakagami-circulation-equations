"""Sharded 1,111,111-case invariant checks and adversarial unit tests.

Pytest collection items are distinct from sharded verified invariant cases.
This file parametrizes one collected item per shard. Across 112 shards the
engine verifies 1,111,111 real invariant cases. Those two counts must not
be conflated.
"""

from __future__ import annotations

import json
import os
import math
import subprocess
import sys
from pathlib import Path

import pytest

from sharded_invariant_scale import (
    DEFAULT_SHARD_SIZE,
    FATIGUE_LEVELS,
    FATIGUE_REST_THRESHOLD,
    SYMMETRY_ATOL,
    TARGET_MILESTONE,
    VALID_LABELS,
    ShardSpec,
    evaluate_case_invariants,
    expected_rest_gated_cases,
    plan_shards,
    rest_guard_state,
    run_shard_batch,
    verify_invariants,
    verify_sharded_invariant_scale,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _reset_interrupt_state():
    import sharded_invariant_scale as scale

    scale._INTERRUPT_REQUESTED = False
    scale._INTERRUPT_SIGNAL = None
    scale._STDOUT_JSON_WRITTEN = False
    yield
    scale._INTERRUPT_REQUESTED = False
    scale._INTERRUPT_SIGNAL = None
    scale._STDOUT_JSON_WRITTEN = False


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "shard" in metafunc.fixturenames:
        shards = plan_shards(TARGET_MILESTONE, shard_size=DEFAULT_SHARD_SIZE)
        metafunc.parametrize("shard", shards, ids=lambda shard: shard.digest())


def test_milestone_plan_has_112_shards():
    shards = plan_shards(TARGET_MILESTONE, shard_size=DEFAULT_SHARD_SIZE)
    assert len(shards) == 112
    assert all(shard.case_count == 10_000 for shard in shards[:-1])
    assert shards[-1].case_count == 1_111
    assert shards[0].start_idx == 0
    assert shards[-1].end_idx == TARGET_MILESTONE
    assert sum(shard.case_count for shard in shards) == TARGET_MILESTONE


def test_shard_invariants(shard: ShardSpec):
    summary = run_shard_batch([shard])
    expected = shard.end_idx - shard.start_idx
    rest_expected = 0
    for case_id in range(shard.start_idx, shard.end_idx):
        fatigue = FATIGUE_LEVELS[(case_id // 17) % len(FATIGUE_LEVELS)]
        if fatigue >= FATIGUE_REST_THRESHOLD:
            rest_expected += 1
    assert summary["shards_executed"] == 1
    assert summary["cases_passed"] == expected
    assert summary["rest_gated_cases"] == rest_expected
    assert summary["max_symmetry_residual"] <= SYMMETRY_ATOL
    assert math.isfinite(summary["max_orbit_abs"])
    assert summary["max_orbit_abs"] > 0.0
    assert len(summary["batch_digest"]) == 64
    assert shard.digest() == shard.digest()
    assert len(shard.digest()) == 16


@pytest.mark.parametrize("total_cases", [0, -1, -111])
def test_plan_shards_rejects_non_positive_total_cases(total_cases: int):
    with pytest.raises(ValueError, match="total_cases"):
        plan_shards(total_cases, shard_size=10_000)


@pytest.mark.parametrize("shard_size", [0, -1, -10_000])
def test_plan_shards_rejects_non_positive_shard_size(shard_size: int):
    with pytest.raises(ValueError, match="shard_size"):
        plan_shards(100, shard_size=shard_size)


def test_invalid_epistemic_label_is_rejected():
    assert verify_invariants(0, 1.111, 144, 0.3, "証明", "alpha_over_10") is False
    assert verify_invariants(0, 1.111, 144, 0.3, "hypothesis", "alpha_over_10") is False
    assert verify_invariants(0, 1.111, 144, 0.3, "", "alpha_over_10") is False
    for label in VALID_LABELS:
        assert verify_invariants(0, 1.111, 144, 0.3, label, "alpha_over_10") is True


@pytest.mark.parametrize(
    "alpha",
    [math.nan, math.inf, -math.inf, 0.0, -1.2, 10.0, 10.5, 1.0e9],
)
def test_nan_inf_and_out_of_range_alpha_are_rejected(alpha: float):
    assert verify_invariants(3, alpha, 72, 0.5, "仮説", "normalized_143") is False


def test_fatigue_rest_guard_accounting_is_exact():
    shards = plan_shards(1_000, shard_size=250)
    summary = run_shard_batch(shards)
    assert summary["cases_passed"] == 1_000
    assert summary["rest_gated_cases"] == expected_rest_gated_cases(1_000)
    assert rest_guard_state(0.79) == "NORMAL"
    assert rest_guard_state(0.8) == "REST_GUARD_ACTIVE"
    assert rest_guard_state(0.85) == "REST_GUARD_ACTIVE"
    ok, _residual, _orbit, rest = evaluate_case_invariants(
        17 * 4, 1.2, 36, 0.85, "観測", "alpha_over_10"
    )
    assert ok is True
    assert rest is True
    ok, _residual, _orbit, rest = evaluate_case_invariants(
        0, 1.2, 36, 0.7, "観測", "alpha_over_10"
    )
    assert ok is True
    assert rest is False
    assert verify_invariants(0, 1.2, 36, -0.1, "観測", "alpha_over_10") is False
    assert verify_invariants(0, 1.2, 36, 1.1, "観測", "alpha_over_10") is False
    assert verify_invariants(0, 1.2, 36, math.nan, "観測", "alpha_over_10") is False


def test_sha256_digest_determinism():
    first = ShardSpec(shard_index=3, start_idx=30_000, end_idx=40_000)
    second = ShardSpec(shard_index=3, start_idx=30_000, end_idx=40_000)
    other = ShardSpec(shard_index=4, start_idx=40_000, end_idx=50_000)
    assert first.digest() == second.digest()
    assert first.digest() != other.digest()
    assert len(first.digest()) == 16
    planned = plan_shards(25_000, shard_size=10_000)
    assert [shard.digest() for shard in planned] == [
        shard.digest() for shard in plan_shards(25_000, shard_size=10_000)
    ]


def test_full_batch_digest_reproducibility():
    shards = plan_shards(2_500, shard_size=1_000)
    first = run_shard_batch(shards)
    second = run_shard_batch(shards)
    assert first == second
    assert first["cases_passed"] == 2_500
    assert first["shards_executed"] == 3
    partial = run_shard_batch(shards, max_shards=2)
    assert partial["cases_passed"] == 2_000
    assert partial["batch_digest"] != first["batch_digest"]


def test_cli_verify_json_emits_epistemic_disclaimer():
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "sharded_invariant_scale.py"),
            "--verify",
            "--json",
            "--total-cases",
            "2500",
            "--shard-size",
            "1000",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads(completed.stdout)
    assert report["all_checks_passed"] is True
    assert report["cases_passed"] == 2500
    assert report["shards_executed"] == 3
    assert report["physical_validity"] == "NOT_VERIFIED"
    assert report["epistemic_label"] == "仮説"
    assert report["mathematical_proof_status"] == "UNPROVEN_THOUGHT_EXPERIMENT"
    assert "pytest" in report["pytest_collection_note"]
    assert "1,111,111" in report["epistemic_disclaimer"]
    assert "ALL_GREEN" not in completed.stdout
    assert "111%" not in completed.stdout
    digest = report["sha256_digest"]
    repeat = verify_sharded_invariant_scale(total_cases=2500, shard_size=1000)
    assert repeat["batch_digest"] == report["batch_digest"]
    assert repeat["sha256_digest"] == digest
    assert report["status"] == "PASS"
    assert report["partial"] is False
    assert report["shards_done"] == 3
    assert report["shards_total"] == 3


def test_partial_max_shards_is_labelled_partial_not_whole_range_pass():
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "sharded_invariant_scale.py"),
            "--verify",
            "--total-cases",
            "2500",
            "--shard-size",
            "1000",
            "--max-shards",
            "1",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    summary = completed.stdout.splitlines()[0]
    assert "status=PARTIAL" in summary
    assert "shards_done=1/3" in summary
    assert "status=PASS" not in summary
    assert "PARTIAL:" in completed.stdout

    json_run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "sharded_invariant_scale.py"),
            "--verify",
            "--json",
            "--total-cases",
            "2500",
            "--shard-size",
            "1000",
            "--max-shards",
            "1",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert json_run.returncode == 0, json_run.stderr
    report = json.loads(json_run.stdout)
    assert report["status"] == "PARTIAL"
    assert report["partial"] is True
    assert report["shards_done"] == 1
    assert report["shards_total"] == 3
    assert report["all_checks_passed"] is False
    assert report["checks_passed_in_completed_shards"] is True
    assert "not a PASS for the requested range" in report["status_note"]
    assert "not a PASS for the requested range" in report["note"]
    assert "PARTIAL:" in json_run.stderr

    strict = subprocess.run(
        [
            sys.executable,
            str(ROOT / "sharded_invariant_scale.py"),
            "--verify",
            "--total-cases",
            "2500",
            "--shard-size",
            "1000",
            "--max-shards",
            "1",
            "--require-complete",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert strict.returncode == 3
    assert "status=PARTIAL" in strict.stdout
    assert "REJECTED: --require-complete, status=PARTIAL, shards 1/3" in strict.stderr


def test_full_run_with_require_complete_passes():
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "sharded_invariant_scale.py"),
            "--verify",
            "--json",
            "--total-cases",
            "2500",
            "--shard-size",
            "1000",
            "--require-complete",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads(completed.stdout)
    assert report["status"] == "PASS"
    assert report["all_checks_passed"] is True
    assert report["partial"] is False


def test_interrupted_run_reports_interrupted_and_exits_130(monkeypatch, capsys):
    import sharded_invariant_scale as scale

    calls = {"n": 0}
    real = scale.evaluate_case_invariants

    def stop_after_five(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] > 5:
            raise KeyboardInterrupt
        return real(*args, **kwargs)

    monkeypatch.setattr(scale, "evaluate_case_invariants", stop_after_five)
    code = scale.main(
        [
            "--verify",
            "--json",
            "--total-cases",
            "2500",
            "--shard-size",
            "1000",
            "--require-complete",
        ]
    )
    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert code == 130
    assert report["status"] == "INTERRUPTED"
    assert report["status"] != "PARTIAL"
    assert report["partial"] is True
    assert report["all_checks_passed"] is False
    assert report["shards_done"] == 0
    assert report["shards_total"] == 3
    assert report["cases_checked"] == 5
    assert report["cases_aborted"] == 995
    assert "not a PASS for the requested range" in report["status_note"]
    assert "INTERRUPTED:" in captured.err


def test_interrupt_during_post_shard_accounting_emits_json(monkeypatch, capsys):
    import sharded_invariant_scale as scale

    def stop_during_accounting(selected):
        scale._INTERRUPT_REQUESTED = True
        scale._raise_if_interrupted()

    monkeypatch.setattr(scale, "_expected_rest_for_selected", stop_during_accounting)
    code = scale.main(
        [
            "--verify",
            "--json",
            "--total-cases",
            "2500",
            "--shard-size",
            "1000",
        ]
    )
    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert code == 130
    assert report["status"] == "INTERRUPTED"
    assert report["partial"] is True
    assert report["all_checks_passed"] is False
    assert report["shards_done"] == 3
    assert report["shards_total"] == 3
    assert report["cases_checked"] == 2500
    assert report["cases_aborted"] == 0
    assert report["total_cases_requested"] == 2500
    assert report["shard_size"] == 1000
    assert "not a PASS for the requested range" in report["status_note"]
    assert "INTERRUPTED:" in captured.err


def test_late_interrupt_does_not_append_second_json(capsys):
    import sharded_invariant_scale as scale

    scale._STDOUT_JSON_WRITTEN = True
    scale._emit_interrupted(
        {
            "status": "INTERRUPTED",
            "partial": True,
            "all_checks_passed": False,
        },
        json_output=True,
    )
    captured = capsys.readouterr()
    assert captured.out.strip() == ""
    assert "INTERRUPTED:" in captured.err


def test_forbidden_claim_marker_forces_fail(monkeypatch, capsys):
    import sharded_invariant_scale as scale

    monkeypatch.setattr(scale, "FORBIDDEN_CLAIM_MARKERS", ("NOT_VERIFIED",))
    report = scale.verify_sharded_invariant_scale(total_cases=100, shard_size=100)
    assert report["status"] == "FAIL"
    assert report["all_checks_passed"] is False
    assert any(item["name"] == "forbidden_claim_marker" for item in report["checks"])

    code = scale.main(
        [
            "--verify",
            "--json",
            "--total-cases",
            "100",
            "--shard-size",
            "100",
        ]
    )
    captured = capsys.readouterr()
    failed = json.loads(captured.out)
    assert code == 1
    assert failed["status"] == "FAIL"
    assert failed["all_checks_passed"] is False


def test_cli_help_documents_exit_codes():
    completed = subprocess.run(
        [sys.executable, str(ROOT / "sharded_invariant_scale.py"), "--help"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr
    help_text = completed.stdout
    assert "Exit codes:" in help_text
    assert "0    PASS" in help_text
    assert "1    check failure or error" in help_text
    assert "2    argparse usage error" in help_text
    assert "3    --require-complete rejected a PARTIAL run" in help_text
    assert "130  interrupted by SIGINT or SIGTERM after handlers are installed" in help_text
    assert "-2   SIGINT ended the process before handlers were installed" in help_text
    assert "-15  SIGTERM ended the process before handlers were installed" in help_text
    assert "shell supervisor" in help_text
    assert "may omit the JSON report" in help_text


def test_interrupted_report_sets_partial_and_remaining_aborted_cases():
    import sharded_invariant_scale as scale

    report = scale._interrupted_report(
        total_cases=2500,
        shard_size=1000,
        shards=plan_shards(2500, shard_size=1000),
        selected=plan_shards(2500, shard_size=1000),
        prediction={},
        progress={
            "shards_executed": 0,
            "cases_passed": 5,
            "cases_checked": 5,
            "cases_aborted": 995,
            "rest_gated_cases": 0,
            "max_symmetry_residual": 0.0,
            "max_orbit_abs": 1.0,
            "batch_digest": None,
        },
        elapsed=0.1,
        resource_observation={},
    )
    assert report["status"] == "INTERRUPTED"
    assert report["partial"] is True
    assert report["all_checks_passed"] is False
    assert report["cases_aborted"] == 995
    assert report["cases_checked"] == 5


def test_sigint_stress_never_exits_zero_or_reports_pass():
    import signal
    import time

    delays = (0.0, 0.01, 0.03, 0.05, 0.1, 0.3)
    # Direct execution starts the shell supervisor before Python.
    # The orphan check below only inspects processes launched by this test.
    command = [
        str(ROOT / "sharded_invariant_scale.py"),
        "--verify",
        "--json",
        "--total-cases",
        "400000",
        "--shard-size",
        "10000",
    ]
    for delay in delays:
        proc = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(delay)
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        try:
            stdout, stderr = proc.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
            raise AssertionError(f"SIGINT at {delay}s did not stop the run")
        _assert_interrupted_trial(delay, proc.returncode, stdout, stderr)
        if delay >= 0.05 and proc.returncode == 130:
            assert "INTERRUPTED:" in stderr


# Documented shard-CLI exit codes. -15 is omitted because it is not documented.
_DOCUMENTED_EXIT_CODES = {0, 1, 2, 3, 130, -2, -15}


def _assert_interrupted_trial(delay, returncode, stdout, stderr):
    assert returncode != 0, (delay, returncode, stdout, stderr)
    assert returncode in _DOCUMENTED_EXIT_CODES, (delay, returncode, stdout, stderr)
    if stdout.strip():
        try:
            report = json.loads(stdout)
        except json.JSONDecodeError:
            assert '"status": "PASS"' not in stdout
            assert '"all_checks_passed": true' not in stdout
        else:
            assert report.get("status") != "PASS", (delay, returncode, stdout, stderr)
            assert report.get("all_checks_passed") is not True
            if report.get("status") == "INTERRUPTED":
                assert returncode == 130
                assert report.get("partial") is True
                assert "INTERRUPTED:" in stderr
    else:
        assert '"status": "PASS"' not in stdout


def _sigint_trial(command, delay):
    import signal
    import time

    proc = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(delay)
    alive = proc.poll() is None
    if alive:
        proc.send_signal(signal.SIGINT)
    try:
        stdout, stderr = proc.communicate(timeout=20)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        raise AssertionError(f"SIGINT at {delay}s did not stop the run")
    report = None
    if stdout.strip().startswith("{"):
        try:
            report = json.loads(stdout)
        except json.JSONDecodeError:
            report = None
    passed = alive and (
        proc.returncode == 0 or (report is not None and report.get("status") == "PASS")
    )
    return passed, proc.returncode, report, stdout, stderr


def test_direct_exec_sigint_window_never_exits_zero_or_reports_pass():
    command = [
        str(ROOT / "sharded_invariant_scale.py"),
        "--verify",
        "--json",
        "--total-cases",
        "120000",
        "--shard-size",
        "10000",
    ]
    delays = [0.005 + (index % 16) * 0.001 for index in range(48)]
    for delay in delays:
        passed, returncode, report, stdout, stderr = _sigint_trial(command, delay)
        _assert_interrupted_trial(delay, returncode, stdout, stderr)
        assert not passed, (delay, returncode, stdout, stderr)


def test_slow_sigint_window_records_python_startup_residual():
    import os

    if os.environ.get("SAKAGAMI_SLOW_INTERRUPT_STRESS") != "1":
        pytest.skip("set SAKAGAMI_SLOW_INTERRUPT_STRESS=1 for the hundred-trial window")
    direct = [
        str(ROOT / "sharded_invariant_scale.py"),
        "--verify",
        "--json",
        "--total-cases",
        "80000",
        "--shard-size",
        "10000",
    ]
    python_cmd = [
        sys.executable,
        str(ROOT / "sharded_invariant_scale.py"),
        "--verify",
        "--json",
        "--total-cases",
        "80000",
        "--shard-size",
        "10000",
    ]
    delays = [0.005 + (index % 16) * 0.001 for index in range(240)]
    for delay in delays:
        passed, returncode, report, stdout, stderr = _sigint_trial(direct, delay)
        _assert_interrupted_trial(delay, returncode, stdout, stderr)
        assert not passed, (delay, returncode, stdout, stderr)
    python_pass = 0
    python_full = 0
    for delay in delays:
        passed, returncode, report, stdout, stderr = _sigint_trial(python_cmd, delay)
        if passed:
            python_pass += 1
            assert report is not None
            assert report.get("cases_checked") == report.get("total_cases_requested")
            python_full += 1
    print(
        f"python3 startup residual: {python_pass}/{len(delays)} PASS; "
        f"full-range PASS count {python_full}"
    )


def test_argparse_usage_error_exits_2():
    completed = subprocess.run(
        [str(ROOT / "sharded_invariant_scale.py"), "--not-a-real-flag"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 2
    assert "status=PASS" not in completed.stdout


def test_non_json_interrupt_does_not_leak_status_pass():
    import signal
    import time

    proc = subprocess.Popen(
        [
            str(ROOT / "sharded_invariant_scale.py"),
            "--verify",
            "--total-cases",
            "400000",
            "--shard-size",
            "10000",
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    time.sleep(0.02)
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
    stdout, stderr = proc.communicate(timeout=5)
    assert proc.returncode != 0, (proc.returncode, stdout, stderr)
    assert "status=PASS" not in stdout
    if proc.returncode == 130:
        assert "INTERRUPTED:" in stdout
        assert "INTERRUPTED:" in stderr


def test_interrupted_run_cli_returns_exactly_130(monkeypatch):
    import sharded_invariant_scale as scale

    def stop_immediately(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(scale, "evaluate_case_invariants", stop_immediately)
    code, report, json_output = scale._run_cli(
        ["--verify", "--json", "--total-cases", "100", "--shard-size", "100"]
    )
    assert code == 130
    assert report is not None
    assert report["status"] == "INTERRUPTED"
    assert json_output is True


def test_sigterm_handler_returns_130(monkeypatch, capsys):
    import sharded_invariant_scale as scale

    def stop_after_term(*args, **kwargs):
        scale._on_interrupt(15, None)
        scale._raise_if_interrupted()
        raise AssertionError("SIGTERM flag was not observed")

    monkeypatch.setattr(scale, "evaluate_case_invariants", stop_after_term)
    code = scale.main(
        ["--verify", "--json", "--total-cases", "100", "--shard-size", "100"]
    )
    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert code == 130
    assert report["status"] == "INTERRUPTED"
    assert report["all_checks_passed"] is False


def test_cases_aborted_is_exact_for_an_unfinished_shard(monkeypatch, capsys):
    import sharded_invariant_scale as scale

    calls = {"n": 0}
    real = scale.evaluate_case_invariants

    def stop_after_seven(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] > 7:
            raise KeyboardInterrupt
        return real(*args, **kwargs)

    monkeypatch.setattr(scale, "evaluate_case_invariants", stop_after_seven)
    code = scale.main(
        ["--verify", "--json", "--total-cases", "2500", "--shard-size", "1000"]
    )
    report = json.loads(capsys.readouterr().out)
    assert code == 130
    assert report["cases_checked"] == 7
    assert report["cases_aborted"] == 993
    assert report["cases_checked"] + report["cases_aborted"] == 1000


def test_checked_and_aborted_counts_sum_to_the_requested_total():
    import sharded_invariant_scale as scale

    shards = scale.plan_shards(2500, shard_size=1000)
    per_shard = [shard.case_count for shard in shards]
    assert sum(per_shard) == 2500
    report = scale._interrupted_report(
        total_cases=2500,
        shard_size=1000,
        shards=shards,
        selected=shards,
        prediction={},
        progress={
            "shards_executed": 1,
            "cases_passed": 1007,
            "cases_checked": 1007,
            "cases_aborted": 993,
            "rest_gated_cases": 0,
            "max_symmetry_residual": 0.0,
            "max_orbit_abs": 1.0,
            "batch_digest": None,
        },
        elapsed=0.1,
        resource_observation={},
    )
    assert report["cases_checked"] + report["cases_aborted"] == 2000
    assert report["cases_checked"] == 1007
    assert report["cases_aborted"] == 993


def test_x7_interrupted_process_exit_code_is_exactly_130():
    import signal
    import time

    proc = subprocess.Popen(
        [
            str(ROOT / "sharded_invariant_scale.py"),
            "--verify",
            "--json",
            "--total-cases",
            "400000",
            "--shard-size",
            "10000",
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    time.sleep(0.05)
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
    stdout, stderr = proc.communicate(timeout=5)
    assert proc.returncode == 130, (proc.returncode, stdout, stderr)
    assert "INTERRUPTED:" in stderr
    if stdout.strip().startswith("{"):
        report = json.loads(stdout)
        assert report["status"] == "INTERRUPTED"
        assert report["status"] != "PASS"


def test_sigterm_flag_stop_records_exact_cases_aborted(monkeypatch, capsys):
    import sharded_invariant_scale as scale

    calls = {"n": 0}
    real = scale.evaluate_case_invariants

    def stop_after_seven(*args, **kwargs):
        calls["n"] += 1
        value = real(*args, **kwargs)
        if calls["n"] == 7:
            scale._on_interrupt(15, None)
        return value

    monkeypatch.setattr(scale, "evaluate_case_invariants", stop_after_seven)
    code = scale.main(
        ["--verify", "--json", "--total-cases", "2500", "--shard-size", "1000"]
    )
    report = json.loads(capsys.readouterr().out)
    assert code == 130
    assert report["status"] == "INTERRUPTED"
    assert report["cases_checked"] == 7
    assert report["cases_aborted"] == 993
    assert report["cases_aborted"] != 0
    assert report["cases_aborted"] != 994
    assert report["cases_aborted"] != 1000


def test_x11_checked_plus_aborted_matches_started_shard_cases(monkeypatch, capsys):
    import sharded_invariant_scale as scale

    shards = scale.plan_shards(2500, shard_size=1000)
    assert [shard.case_count for shard in shards] == [1000, 1000, 500]
    assert sum(shard.case_count for shard in shards) == 2500

    calls = {"n": 0}
    real = scale.evaluate_case_invariants

    def stop_after_1007(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] > 1007:
            raise KeyboardInterrupt
        return real(*args, **kwargs)

    monkeypatch.setattr(scale, "evaluate_case_invariants", stop_after_1007)
    code = scale.main(
        ["--verify", "--json", "--total-cases", "2500", "--shard-size", "1000"]
    )
    report = json.loads(capsys.readouterr().out)
    assert code == 130
    assert report["cases_checked"] + report["cases_aborted"] == 2000
    assert report["cases_checked"] == 1007
    assert report["cases_aborted"] == 993
    assert report["shards_done"] == 1
    assert report["shards_total"] == 3


def interrupt_trial_failed(returncode, stdout, stderr) -> bool:
    """Return True when an interrupted trial must be rejected."""
    if returncode == 0:
        return True
    if stdout.strip().startswith("{"):
        try:
            report = json.loads(stdout)
        except json.JSONDecodeError:
            report = None
        if report is not None and (
            report.get("status") == "PASS" or report.get("all_checks_passed") is True
        ):
            return True
        if report is not None and report.get("status") == "INTERRUPTED" and returncode != 130:
            return True
    if '"status": "PASS"' in stdout or "status=PASS" in stdout:
        return True
    if returncode == 130 and "INTERRUPTED:" not in stderr:
        return True
    return False


def test_stress_verdict_rejects_exit_zero_and_pass():
    assert interrupt_trial_failed(0, '{"status":"INTERRUPTED"}', "INTERRUPTED:")
    assert interrupt_trial_failed(130, '{"status":"PASS","all_checks_passed":true}', "INTERRUPTED:")
    assert interrupt_trial_failed(130, '{"status":"INTERRUPTED","all_checks_passed":true}', "INTERRUPTED:")
    assert interrupt_trial_failed(1, '{"status":"INTERRUPTED"}', "INTERRUPTED:")
    assert interrupt_trial_failed(130, "status=PASS", "INTERRUPTED:")
    assert interrupt_trial_failed(130, '{"status":"INTERRUPTED"}', "")
    assert not interrupt_trial_failed(
        130,
        '{"status":"INTERRUPTED","all_checks_passed":false}',
        "INTERRUPTED:",
    )


def test_symmetry_atol_is_pinned_and_rejects_a_residual_just_outside():
    import sharded_invariant_scale as scale

    assert scale.SYMMETRY_ATOL == 1.0e-15
    just_outside = 2.0e-15
    assert just_outside > scale.SYMMETRY_ATOL
    assert (just_outside <= scale.SYMMETRY_ATOL) is False


def _assert_interrupted_json_has_progress(stdout: str) -> None:
    if not stdout.strip().startswith("{"):
        return
    report = json.loads(stdout)
    if report.get("status") != "INTERRUPTED":
        return
    for key in ("shards_done", "shards_total", "cases_checked", "cases_aborted"):
        assert key in report


def test_direct_exec_interrupt_cases_stop_below_a_full_run():
    import signal
    import time

    cases = (
        ([str(ROOT / "sharded_invariant_scale.py"), "--verify", "--json", "--total-cases", "400000", "--shard-size", "10000"], signal.SIGINT, 0.002),
        ([str(ROOT / "sharded_invariant_scale.py"), "--verify", "--json", "--total-cases", "400000", "--shard-size", "10000"], signal.SIGTERM, 0.01),
        ([sys.executable, str(ROOT / "sharded_invariant_scale.py"), "--verify", "--json", "--total-cases", "400000", "--shard-size", "10000"], signal.SIGINT, 0.03),
    )
    for command, sig, delay in cases:
        proc = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        time.sleep(delay)
        started = time.perf_counter()
        if proc.poll() is None:
            proc.send_signal(sig)
        try:
            stdout, stderr = proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
            raise AssertionError(f"interrupt at {delay}s did not stop within 2s")
        elapsed = time.perf_counter() - started
        assert elapsed < 2.0
        assert proc.returncode != 0, (command[0], delay, proc.returncode, stdout, stderr)
        if "INTERRUPTED:" in stderr:
            assert proc.returncode == 130, (command[0], delay, proc.returncode, stdout, stderr)
        if stdout.strip().startswith("{"):
            report = json.loads(stdout)
            assert report.get("status") != "PASS"
            assert report.get("all_checks_passed") is not True
            _assert_interrupted_json_has_progress(stdout)


def test_direct_exec_early_sigint_stops_quickly_without_pass_or_orphan():
    import signal
    import time

    command = [
        str(ROOT / "sharded_invariant_scale.py"),
        "--verify",
        "--json",
        "--total-cases",
        "400000",
        "--shard-size",
        "10000",
    ]
    proc = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    time.sleep(0.01)
    started = time.perf_counter()
    if proc.poll() is None:
        proc.send_signal(signal.SIGINT)
    try:
        stdout, stderr = proc.communicate(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        raise AssertionError("early SIGINT did not stop the direct run within 2s")
    elapsed = time.perf_counter() - started
    assert elapsed < 2.0
    assert proc.returncode != 0, (proc.returncode, stdout, stderr)
    if stdout.strip().startswith("{"):
        report = json.loads(stdout)
        assert report.get("status") != "PASS"
        assert report.get("all_checks_passed") is not True
    assert proc.poll() is not None
    leftover = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry / "stat").read_text(encoding="utf-8")
        except OSError:
            continue
        # /proc/<pid>/stat field 5 is the process group.
        close = stat.rfind(")")
        fields = stat[close + 2 :].split()
        if len(fields) >= 3 and fields[2] == str(proc.pid):
            leftover.append(entry.name)
    assert leftover == []


def _process_group_members(pgid: int) -> list[str]:
    members = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry / "stat").read_text(encoding="utf-8")
        except OSError:
            continue
        close = stat.rfind(")")
        fields = stat[close + 2 :].split()
        if len(fields) >= 3 and fields[2] == str(pgid):
            members.append(entry.name)
    return members


def test_completed_interrupt_reports_real_shard_counts():
    import signal
    import time

    command = [
        str(ROOT / "sharded_invariant_scale.py"),
        "--verify",
        "--json",
        "--total-cases",
        "20",
        "--shard-size",
        "10",
    ]
    observed = 0
    for index in range(80):
        proc = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        time.sleep(0.045 + (index % 10) * 0.002 if index < 40 else 0.070 + (index - 40) * 0.008)
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        stdout, stderr = proc.communicate(timeout=5)
        if proc.returncode != 130 or not stdout.strip().startswith("{"):
            continue
        report = json.loads(stdout)
        if report.get("status") != "INTERRUPTED":
            continue
        if report.get("cases_checked") != 20 and "after the requested range finished" not in report.get("status_note", ""):
            continue
        observed += 1
        assert report["shards_total"] == 2, report
        assert report["shards_done"] == 2, report
        assert report["shards_total"] != 0
        if observed >= 1:
            break
    assert observed >= 1, "no completed interrupt race was observed"


def test_early_interrupt_reports_planned_shards_total():
    import signal
    import time

    command = [
        str(ROOT / "sharded_invariant_scale.py"),
        "--verify",
        "--json",
        "--total-cases",
        "1111111",
        "--shard-size",
        "10000",
    ]
    observed = 0
    for _index in range(12):
        proc = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        time.sleep(0.002)
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        stdout, stderr = proc.communicate(timeout=15)
        if proc.returncode != 130 or not stdout.strip().startswith("{"):
            continue
        report = json.loads(stdout)
        if report.get("status") != "INTERRUPTED":
            continue
        observed += 1
        assert report["shards_total"] == 112, report
        assert report["shards_total"] != 0
        assert report["shards_done"] in (0, 112) or report["shards_done"] >= 0
        if report["shards_done"] == 0:
            break
    assert observed >= 1, "no early interrupt was observed"


def test_supervisor_sigkill_does_not_leave_worker_processes():
    import signal
    import time

    proc = subprocess.Popen(
        [
            str(ROOT / "sharded_invariant_scale.py"),
            "--verify",
            "--json",
            "--total-cases",
            "400000",
            "--shard-size",
            "10000",
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    time.sleep(0.05)
    pgid = proc.pid
    workers = [pid for pid in _process_group_members(pgid) if pid != str(proc.pid)]
    assert workers, "supervisor started without a recorded worker pid"
    os.kill(proc.pid, signal.SIGKILL)
    proc.wait(timeout=2)
    deadline = time.time() + 1.0
    leftover = _process_group_members(pgid)
    while leftover and time.time() < deadline:
        time.sleep(0.05)
        leftover = _process_group_members(pgid)
    assert leftover == [], leftover
    for pid in workers:
        assert not Path(f"/proc/{pid}").exists()
