"""Guards, resume policy, and lock release for sharded verification."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from scaling_recipe import (
    python_integer_shard_summaries,
    read_checkpoint,
    run_with_checkpoint,
    run_with_checkpoint_retries,
    write_checkpoint,
)
from sharded_invariant_scale import TARGET_MILESTONE, plan_shards, verify_sharded_invariant_scale
from sharded_run_guard import (
    STATUS_FINALIZED,
    STATUS_IN_PROGRESS,
    STATUS_RESOURCE_STOPPED,
    STATUS_VERIFICATION_FAILED,
    CheckpointFileLock,
    ResourceStop,
    ResumeRejected,
    evaluate_resource_guard,
    host_mem_available_bytes,
    validate_contiguous_unique_ranges,
)


def test_mem_available_is_diagnostic_only():
    observation = evaluate_resource_guard()
    assert observation["mem_available_is_abort_condition"] is False
    assert observation["abort_metric"] == "process_rss_bytes"
    assert observation["fired"] is False
    available = host_mem_available_bytes()
    if available is not None:
        assert available > 0
        # A 10% host-available threshold is not used as an abort condition.
        assert observation["rss_limit_bytes"] is None


def test_process_rss_limit_records_the_fired_condition():
    observation = evaluate_resource_guard(rss_limit_bytes=1)
    if observation["process_rss_bytes"] is None:
        pytest.skip("process RSS is not available on this host")
    assert observation["fired"] is True
    assert observation["condition"] == "PROCESS_RSS_LIMIT"
    assert observation["retryable"] is True
    assert "process_rss_bytes=" in observation["detail"]


def test_contiguous_unique_milestone_plan():
    shards = plan_shards(TARGET_MILESTONE, shard_size=10_000)
    report = validate_contiguous_unique_ranges(
        [
            {
                "shard_index": shard.shard_index,
                "start_idx": shard.start_idx,
                "end_idx": shard.end_idx,
            }
            for shard in shards
        ],
        expected_start=0,
        expected_end=TARGET_MILESTONE,
    )
    assert report["contiguous_unique"] is True
    assert report["shard_count"] == 112
    assert report["case_count"] == TARGET_MILESTONE


def test_non_contiguous_ranges_are_rejected():
    with pytest.raises(ValueError, match="contiguous unique"):
        validate_contiguous_unique_ranges(
            [
                {"shard_index": 0, "start_idx": 0, "end_idx": 10},
                {"shard_index": 1, "start_idx": 12, "end_idx": 20},
            ]
        )


def test_checkpoint_lock_is_released_for_resume_in_same_interpreter():
    with tempfile.TemporaryDirectory(prefix="sakagami-lock-") as tmpdir:
        path = Path(tmpdir) / "ckpt.json"
        with CheckpointFileLock(path) as lock:
            assert lock.held is True
        assert lock.held is False
        with CheckpointFileLock(path) as lock_again:
            assert lock_again.held is True
        first = run_with_checkpoint(3_000, path, interrupt_after_shards=1, shard_size=1_000)
        resumed = run_with_checkpoint(3_000, path, shard_size=1_000)
    assert first["status"] == STATUS_IN_PROGRESS
    assert resumed["status"] == STATUS_FINALIZED
    assert resumed["integer_batch_digest"]


def test_resume_rejects_finalized_and_failed_ledgers():
    total = 4_000
    with tempfile.TemporaryDirectory(prefix="sakagami-resume-") as tmpdir:
        path = Path(tmpdir) / "ckpt.json"
        finished = run_with_checkpoint(total, path)
        assert finished["status"] == STATUS_FINALIZED
        with pytest.raises(ResumeRejected, match="FINALIZED"):
            run_with_checkpoint(total, path)

        failed_path = Path(tmpdir) / "failed.json"
        summaries = python_integer_shard_summaries(total)
        summaries[0]["cases_passed"] = summaries[0]["end_idx"] - summaries[0]["start_idx"] - 1
        write_checkpoint(
            failed_path,
            {
                "total_cases": total,
                "shard_size": 10_000,
                "completed_shards": summaries[:1],
                "next_shard": 1,
                "status": STATUS_VERIFICATION_FAILED,
                "cases_failed": 1,
                "cases_aborted": 0,
            },
        )
        with pytest.raises(ResumeRejected, match="VERIFICATION_FAILED"):
            run_with_checkpoint(total, failed_path)


def test_resource_stop_is_retryable_and_not_counted_as_failed_cases():
    total = 5_000
    fires = {"count": 0}

    def flaky_guard():
        fires["count"] += 1
        return fires["count"] == 1

    with tempfile.TemporaryDirectory(prefix="sakagami-resource-") as tmpdir:
        path = Path(tmpdir) / "ckpt.json"
        stopped = run_with_checkpoint(total, path, resource_guard=flaky_guard)
        assert stopped["status"] == STATUS_RESOURCE_STOPPED
        assert stopped["cases_failed"] == 0
        assert stopped["cases_aborted"] == total
        assert stopped["guard_condition"] == "INJECTED_RESOURCE_GUARD"
        ledger = read_checkpoint(path)
        assert ledger["status"] == STATUS_RESOURCE_STOPPED
        assert ledger["cases_failed"] == 0
        assert ledger["cases_aborted"] == total
        resumed = run_with_checkpoint_retries(
            total,
            path,
            resource_guard=lambda: False,
            max_resource_retries=2,
        )
    expected = python_integer_shard_summaries(total)
    from scaling_recipe import integer_batch_digest

    assert resumed["status"] == STATUS_FINALIZED
    assert resumed["cases_failed"] == 0
    assert resumed["cases_aborted"] == 0
    assert resumed["integer_batch_digest"] == integer_batch_digest(expected)


def test_resource_retries_are_bounded():
    with tempfile.TemporaryDirectory(prefix="sakagami-retry-bound-") as tmpdir:
        path = Path(tmpdir) / "ckpt.json"
        with pytest.raises(ResourceStop, match="bounded attempts"):
            run_with_checkpoint_retries(
                2_000,
                path,
                resource_guard=lambda: True,
                max_resource_retries=1,
            )
        ledger = json.loads(path.read_text(encoding="utf-8"))
        assert ledger["status"] == STATUS_RESOURCE_STOPPED
        assert ledger["cases_failed"] == 0
        assert ledger["guard_condition"] == "INJECTED_RESOURCE_GUARD"


def test_python_sharded_report_separates_counts_and_records_prediction():
    report = verify_sharded_invariant_scale(total_cases=2_000, shard_size=1_000)
    assert report["all_checks_passed"] is True
    assert report["cases_passed"] == 2_000
    assert report["cases_failed"] == 0
    assert report["cases_aborted"] == 0
    assert report["pre_run_prediction"]["predicted_cases"] == 2_000
    assert report["pre_run_prediction"]["predicted_shards"] == 2
    assert report["cases_per_second"] > 0.0
    assert report["resource_guard"]["mem_available_is_abort_condition"] is False
    assert "pytest collected test items" in report["pytest_collection_note"]
