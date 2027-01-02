"""Scaling-recipe checks for laboratory v4.105.

Pytest collected items remain distinct from sharded invariant cases.
The 1,111,111 figure is a case count, not a pytest collection count.
GPU kernel execution is NOT_EXECUTED.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from scaling_recipe import (
    FUTURE_CASE_TARGET,
    PARAM_TUPLE_CARDINALITY,
    TARGET_MILESTONE,
    brute_force_rest_gated_cases,
    closed_form_rest_gated_cases,
    counter_case_params,
    gpu_cpu_emulation,
    merkle_proof,
    merkle_root,
    merkle_subtree_root,
    merkle_verify_proof,
    mixed_radix_decode,
    mixed_radix_encode,
    philox_case_words,
    python_integer_shard_summaries,
    range_partition,
    reduced_orbit_max,
    run_with_checkpoint,
    spot_check_cases,
    verify_step1_symmetry_and_closed_forms,
    verify_step4_counter_indexing,
)
from scaling_recipe_bridge import compile_scaling_kernel, gcc_available, run_scaling_kernel
from sharded_invariant_scale import DEFAULT_SHARD_SIZE, plan_shards


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "total_cases",
    [1, 17, 68, 84, 85, 86, 111, 1111, 10_000, TARGET_MILESTONE],
)
def test_closed_form_rest_gated_equals_brute_force(total_cases: int):
    assert closed_form_rest_gated_cases(total_cases) == brute_force_rest_gated_cases(total_cases)


def test_orbit_reduction_matches_bruteforce_on_small_range():
    reduced = reduced_orbit_max(2000)
    assert reduced["unique_orbit_keys"] <= 275
    assert reduced["all_representatives_ok"] is True
    assert reduced["max_orbit_abs"] > 0.0


def test_step1_report_states_missing_closed_forms_honestly():
    report = verify_step1_symmetry_and_closed_forms(ranges=(1, 85, 1111, 10_000))
    assert report["passed"] is True
    assert report["closed_forms"]["max_symmetry_residual"] is None
    assert report["closed_forms"]["cases_passed"] is None
    names = {item["name"] for item in report["checks"]}
    assert "max_symmetry_residual_has_no_closed_form" in names
    assert "cases_passed_keeps_enumeration" in names


def test_mixed_radix_is_bijective_on_parameter_tuples():
    seen = set()
    for code in range(PARAM_TUPLE_CARDINALITY):
        decoded = mixed_radix_decode(code)
        assert mixed_radix_encode(*decoded) == code
        seen.add(decoded)
    assert len(seen) == PARAM_TUPLE_CARDINALITY


def test_counter_indexing_is_stateless_and_duplicate_free():
    payloads = [counter_case_params(index) for index in range(500)]
    assert len({item["case_index"] for item in payloads}) == 500
    assert counter_case_params(17) == counter_case_params(17)
    words = [philox_case_words(index) for index in range(500)]
    assert len(set(words)) == 500


def test_shard_ranges_do_not_overlap():
    partitions = range_partition(TARGET_MILESTONE, DEFAULT_SHARD_SIZE)
    cursor = 0
    for start, end in partitions:
        assert start == cursor
        assert end > start
        cursor = end
    assert cursor == TARGET_MILESTONE
    shards = plan_shards(TARGET_MILESTONE, shard_size=DEFAULT_SHARD_SIZE)
    assert len(shards) == 112


def test_future_10_pow_20_index_exceeds_uint64():
    payload = counter_case_params(FUTURE_CASE_TARGET - 1)
    assert payload["requires_wider_than_uint64"] is True
    report = verify_step4_counter_indexing(sample_limit=1000)
    assert report["passed"] is True


@pytest.fixture(scope="session")
def compiled_scaling_kernel():
    if not gcc_available():
        pytest.skip("gcc is required")
    tmpdir = tempfile.mkdtemp(prefix="sakagami-scaling-kernel-")
    binary = compile_scaling_kernel(tmpdir)
    yield binary


def test_python_c99_integer_digest_match_on_small_range(compiled_scaling_kernel):
    total = 2500
    python_summaries = python_integer_shard_summaries(total, shard_size=500)
    c_payload = run_scaling_kernel(compiled_scaling_kernel, total, "scalar")
    # Kernel default shard size is 10000, so compare aggregate counters and rerun Python with 10000.
    python_default = python_integer_shard_summaries(total)
    assert int(c_payload["cases_passed"]) == total
    assert [item["digest"] for item in c_payload["shards"]] == [
        item["digest"] for item in python_default
    ]
    assert python_summaries[0]["cases_passed"] == 500


def test_simd_digest_matches_scalar(compiled_scaling_kernel):
    scalar = run_scaling_kernel(compiled_scaling_kernel, 20_000, "scalar")
    simd = run_scaling_kernel(compiled_scaling_kernel, 20_000, "simd")
    assert scalar["integer_batch_digest"] == simd["integer_batch_digest"]
    assert scalar["cases_passed"] == simd["cases_passed"]
    assert scalar["max_orbit_q"] == simd["max_orbit_q"]


def test_merkle_partial_reverification():
    summaries = python_integer_shard_summaries(30_000, shard_size=10_000)
    leaves = [item["digest"] for item in summaries]
    root = merkle_root(leaves)
    proof = merkle_proof(leaves, 1)
    assert merkle_verify_proof(leaves[1], proof, root)
    subtree = merkle_subtree_root(leaves, 0, 2)
    assert subtree == merkle_root(leaves[:2])
    tampered = list(leaves)
    tampered[0] = "0" * 64
    assert merkle_root(tampered) != root


def test_checkpoint_resume_matches_uninterrupted_digest():
    total = 25_000
    uninterrupted = python_integer_shard_summaries(total)
    from scaling_recipe import integer_batch_digest, merkle_root as root_fn

    expected = integer_batch_digest(uninterrupted)
    expected_root = root_fn([item["digest"] for item in uninterrupted])
    with tempfile.TemporaryDirectory(prefix="sakagami-ckpt-test-") as tmpdir:
        path = Path(tmpdir) / "ckpt.json"
        first = run_with_checkpoint(total, path, interrupt_after_shards=1)
        resumed = run_with_checkpoint(total, path)
    assert first["interrupted"] is True
    assert resumed["integer_batch_digest"] == expected
    assert resumed["merkle_root"] == expected_root


def test_gpu_cpu_emulation_matches_sequential():
    report = gpu_cpu_emulation(1500, threads=4)
    assert report["matched_sequential"] is True
    source = (ROOT / "kernels" / "scaling_recipe_kernel.cu").read_text(encoding="utf-8")
    assert "NOT_EXECUTED" in source
    assert "UNVERIFIED" in source


def test_spot_check_seeded_agreement():
    report = spot_check_cases(total_cases=20_000, fraction=0.0001, seed=3900)
    assert report["sample_count"] == max(1, int(round(20_000 * 0.0001)))
    assert report["agreement_rate"] == 1.0


def test_scaling_recipe_bridge_cli_verify_json():
    completed = subprocess.run(
        [sys.executable, str(ROOT / "scaling_recipe_bridge.py"), "--verify", "--json"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr or completed.stdout
    report = json.loads(completed.stdout)
    assert report["laboratory_version"] == "4.105"
    assert report["all_steps_passed"] is True
    assert report["observed_step_order"] == [1, 4, 6, 2, 5, 7, 3, 8]
    assert report["gpu_kernel_execution"] == "NOT_EXECUTED"
    assert report["external_supercomputer_executed"] is False
    assert report["physical_validity"] == "NOT_VERIFIED"
    assert report["estimate_10_pow_20"]["epistemic_label"] == "推論"
    assert report["estimate_10_pow_20"]["gpu_run"] is False
    dumped = json.dumps(report, ensure_ascii=False)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert "0.81649658" in dumped
    assert "RESOLVED_INPUT_ERROR" in dumped
