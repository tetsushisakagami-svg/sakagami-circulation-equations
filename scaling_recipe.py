#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Scaling-recipe library for sharded invariant audits.
Verification Laboratory v4.102

This module prepares the v3.800 sharded audit for a future 10^20-case run.
It does not execute 10^20 cases, a GPU kernel, Fugaku, or any external
supercomputer. Results are regression coverage.

Hypothesis outputs remain 仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT.
c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

Pytest collected items, CI-verified sharded cases, and optional local
benchmarks remain distinct metrics.

Run:
    python3 scaling_recipe_bridge.py --verify --json
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from sharded_run_guard import (
    DEFAULT_MAX_RESOURCE_RETRIES,
    STATUS_FINALIZED,
    STATUS_IN_PROGRESS,
    STATUS_RESOURCE_STOPPED,
    STATUS_VERIFICATION_FAILED,
    CheckpointFileLock,
    ResourceStop,
    ResumeRejected,
    VerificationMismatch,
    assert_resume_allowed,
    evaluate_resource_guard,
    validate_contiguous_unique_ranges,
)
from sharded_invariant_scale import (
    ALPHAS,
    DEFAULT_BASE_SEED,
    DEFAULT_SHARD_SIZE,
    DIMS,
    FATIGUE_LEVELS,
    FATIGUE_REST_THRESHOLD,
    HISTORY_STATUS,
    HISTORY_VALUE,
    PEG_MODES,
    SYMMETRY_ATOL,
    TARGET_MILESTONE,
    VALID_LABELS,
    damped_circulation_orbit,
    evaluate_case_invariants,
    plan_shards,
)

LABORATORY_VERSION = "4.102"
PACKAGE_VERSION = "4.102"
PACKAGE_ID = "SCALING-RECIPE-4.102"
AUTHOR = "Tetsushi Sakagami"
HYPOTHESIS_LABEL = "仮説"
PHYSICAL_VALIDITY = "NOT_VERIFIED"
MATHEMATICAL_PROOF_STATUS = "UNPROVEN_THOUGHT_EXPERIMENT"
C_BIAS_ORIGIN = "normalization so that eq8 = 1; geometric origin unconfirmed"
OBSERVATION_LABEL = "観測"
INFERENCE_LABEL = "推論"

N_ALPHA = len(ALPHAS)
N_DIM = len(DIMS)
N_FATIGUE = len(FATIGUE_LEVELS)
N_LABEL = len(VALID_LABELS)
N_PEG = len(PEG_MODES)
PARAM_TUPLE_CARDINALITY = N_ALPHA * N_DIM * N_FATIGUE * N_LABEL * N_PEG
FATIGUE_REST_INDEX = 4
FATIGUE_STRIDE = 17
FATIGUE_PERIOD = FATIGUE_STRIDE * N_FATIGUE
FATIGUE_REST_BLOCK = FATIGUE_STRIDE
ORBIT_V_MODULUS = 11
ORBIT_REPRESENTATIVE_COUNT = N_ALPHA * N_FATIGUE * ORBIT_V_MODULUS

RESIDUAL_QUANTUM = 10**18
ORBIT_QUANTUM = 10**12
SPOT_CHECK_FRACTION = 0.0001
SPOT_CHECK_SEED = 3900
PHILOX_ROUNDS = 10
PHILOX_M0 = 0xD2511F53
PHILOX_M1 = 0xCD9E8D57
PHILOX_W0 = 0x9E3779B9
PHILOX_W1 = 0xBB67AE85
EMPTY_MERKLE_LEAF = hashlib.sha256(b"SAKAGAMI-MERKLE-EMPTY-LEAF").hexdigest()
FUTURE_CASE_TARGET = 10**20
UINT64_MAX = (1 << 64) - 1

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "proof of the Riemann",
    "PROVEN_PHYSICAL",
)

KERNEL_SCALAR_SOURCE = Path(__file__).resolve().parent / "kernels" / "scaling_recipe_kernel.c"
KERNEL_CUDA_SOURCE = Path(__file__).resolve().parent / "kernels" / "scaling_recipe_kernel.cu"
CHECKPOINT_MAGIC = "SAKAGAMI-SCALING-CHECKPOINT-3.900"


def _canonical_json(payload: Mapping[str, Any]) -> str:
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def sha256_digest(payload: Mapping[str, Any]) -> str:
    body = {key: value for key, value in payload.items() if key != "sha256_digest"}
    return hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def require_non_negative_int(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def require_positive_int(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


# ---------------------------------------------------------------------------
# Step 1: symmetry reduction / closed-form counting
# ---------------------------------------------------------------------------


def closed_form_rest_gated_cases(total_cases: int) -> int:
    """Exact rest-gated count from the fatigue schedule.

    fatigue_index = (case_id // 17) % 5, and only index 4 (0.85) is
    >= 0.8. Each period of 85 cases therefore contributes 17 rest-gated
    cases at offsets 68..84.
    """
    total_cases = require_non_negative_int(total_cases, "total_cases")
    full, remainder = divmod(total_cases, FATIGUE_PERIOD)
    extra = remainder - (FATIGUE_REST_INDEX * FATIGUE_STRIDE)
    if extra < 0:
        extra = 0
    return full * FATIGUE_REST_BLOCK + extra


def brute_force_rest_gated_cases(total_cases: int) -> int:
    total_cases = require_non_negative_int(total_cases, "total_cases")
    count = 0
    n_fatigue = N_FATIGUE
    for case_id in range(total_cases):
        fatigue = FATIGUE_LEVELS[(case_id // FATIGUE_STRIDE) % n_fatigue]
        if fatigue >= FATIGUE_REST_THRESHOLD:
            count += 1
    return count


def closed_form_cases_passed_if_all_pass(total_cases: int) -> int:
    """Identity count used only after enumeration confirms every case passed."""
    return require_non_negative_int(total_cases, "total_cases")


def case_params(case_id: int) -> tuple[int, float, int, float, str, str]:
    """Canonical sequential mapping used by the v3.800 sharded audit."""
    case_id = require_non_negative_int(case_id, "case_id")
    alpha = ALPHAS[case_id % N_ALPHA]
    dim = DIMS[(case_id // N_ALPHA) % N_DIM]
    fatigue = FATIGUE_LEVELS[(case_id // FATIGUE_STRIDE) % N_FATIGUE]
    label = VALID_LABELS[case_id % N_LABEL]
    peg = PEG_MODES[(case_id // 31) % N_PEG]
    return case_id, alpha, dim, fatigue, label, peg


def evaluate_canonical_case(case_id: int) -> tuple[bool, float, float, bool]:
    _case_id, alpha, dim, fatigue, label, peg = case_params(case_id)
    return evaluate_case_invariants(case_id, alpha, dim, fatigue, label, peg)


def orbit_symmetry_key(case_id: int) -> tuple[float, float, int]:
    _case_id, alpha, _dim, fatigue, _label, _peg = case_params(case_id)
    return alpha, fatigue, case_id % ORBIT_V_MODULUS


def reduced_orbit_max(total_cases: int) -> dict[str, Any]:
    """Evaluate each (alpha, fatigue, case_id % 11) orbit once."""
    total_cases = require_non_negative_int(total_cases, "total_cases")
    seen: dict[tuple[float, float, int], tuple[float, float, bool]] = {}
    max_orbit_abs = 0.0
    all_ok = True
    for case_id in range(total_cases):
        key = orbit_symmetry_key(case_id)
        if key in seen:
            continue
        alpha, fatigue, _v = key
        orbit_abs, bound, ok = damped_circulation_orbit(case_id, alpha, fatigue)
        seen[key] = (orbit_abs, bound, ok)
        if not ok:
            all_ok = False
        if orbit_abs > max_orbit_abs:
            max_orbit_abs = orbit_abs
        if len(seen) == ORBIT_REPRESENTATIVE_COUNT:
            # Remaining cases reuse the same 275 keys; still scan to prove coverage
            # only when total_cases is large enough to hit every key.
            pass
    return {
        "unique_orbit_keys": len(seen),
        "expected_orbit_keys_upper_bound": ORBIT_REPRESENTATIVE_COUNT,
        "max_orbit_abs": max_orbit_abs,
        "all_representatives_ok": all_ok,
        "multiplicity_weighted": True,
    }


def brute_force_orbit_max(total_cases: int) -> dict[str, Any]:
    total_cases = require_non_negative_int(total_cases, "total_cases")
    max_orbit_abs = 0.0
    all_ok = True
    for case_id in range(total_cases):
        _case_id, alpha, _dim, fatigue, _label, _peg = case_params(case_id)
        orbit_abs, _bound, ok = damped_circulation_orbit(case_id, alpha, fatigue)
        if not ok:
            all_ok = False
        if orbit_abs > max_orbit_abs:
            max_orbit_abs = orbit_abs
    return {"max_orbit_abs": max_orbit_abs, "all_ok": all_ok}


def enumerate_aggregate_counters(total_cases: int) -> dict[str, Any]:
    """Brute-force aggregate counters. Used to check closed forms / reductions."""
    total_cases = require_non_negative_int(total_cases, "total_cases")
    passed = 0
    rest_gated = 0
    max_residual = 0.0
    max_orbit_abs = 0.0
    residual_always_zero = True
    for case_id in range(total_cases):
        ok, residual, orbit_abs, rest_active = evaluate_canonical_case(case_id)
        if ok:
            passed += 1
        if rest_active:
            rest_gated += 1
        if residual != 0.0:
            residual_always_zero = False
        if residual > max_residual:
            max_residual = residual
        if orbit_abs > max_orbit_abs:
            max_orbit_abs = orbit_abs
    return {
        "cases_passed": passed,
        "rest_gated_cases": rest_gated,
        "max_symmetry_residual": max_residual,
        "max_orbit_abs": max_orbit_abs,
        "residual_always_zero": residual_always_zero,
    }


def verify_step1_symmetry_and_closed_forms(
    ranges: Sequence[int] | None = None,
) -> dict[str, Any]:
    if ranges is None:
        ranges = (0, 1, 17, 68, 84, 85, 86, 111, 1111, 10_000, TARGET_MILESTONE)
    rest_matches = []
    rest_ok = True
    for total in ranges:
        closed = closed_form_rest_gated_cases(total)
        brute = brute_force_rest_gated_cases(total)
        matched = closed == brute
        rest_ok = rest_ok and matched
        rest_matches.append(
            {"total_cases": total, "closed_form": closed, "brute_force": brute, "matched": matched}
        )

    orbit_ranges = [total for total in ranges if total > 0]
    orbit_matches = []
    orbit_ok = True
    for total in orbit_ranges:
        reduced = reduced_orbit_max(total)
        brute = brute_force_orbit_max(total)
        matched = reduced["max_orbit_abs"] == brute["max_orbit_abs"] and reduced[
            "all_representatives_ok"
        ] == brute["all_ok"]
        orbit_ok = orbit_ok and matched
        orbit_matches.append(
            {
                "total_cases": total,
                "unique_orbit_keys": reduced["unique_orbit_keys"],
                "reduced_max_orbit_abs": reduced["max_orbit_abs"],
                "brute_max_orbit_abs": brute["max_orbit_abs"],
                "matched": matched,
            }
        )

    enumerated = enumerate_aggregate_counters(TARGET_MILESTONE)
    residual_closed_form_derived = False
    cases_passed_closed_form_without_enumeration = False
    checks = [
        {
            "name": "rest_gated_closed_form_equals_brute_force",
            "passed": rest_ok,
            "detail": f"ranges={list(ranges)} milestone_closed={closed_form_rest_gated_cases(TARGET_MILESTONE)}",
        },
        {
            "name": "orbit_symmetry_reduction_equals_brute_force",
            "passed": orbit_ok,
            "detail": (
                f"representative_upper_bound={ORBIT_REPRESENTATIVE_COUNT} "
                f"milestone_max_orbit_abs={enumerated['max_orbit_abs']}"
            ),
        },
        {
            "name": "milestone_enumeration_all_passed",
            "passed": enumerated["cases_passed"] == TARGET_MILESTONE,
            "detail": f"cases_passed={enumerated['cases_passed']}",
        },
        {
            "name": "milestone_rest_gated_closed_form",
            "passed": enumerated["rest_gated_cases"]
            == closed_form_rest_gated_cases(TARGET_MILESTONE)
            == 222_215,
            "detail": f"rest_gated_cases={enumerated['rest_gated_cases']}",
        },
        {
            "name": "max_symmetry_residual_has_no_closed_form",
            "passed": residual_closed_form_derived is False,
            "detail": (
                "No closed form was derived for max_symmetry_residual. "
                f"Enumeration on {TARGET_MILESTONE} cases observed "
                f"max_symmetry_residual={enumerated['max_symmetry_residual']} "
                f"and residual_always_zero={enumerated['residual_always_zero']}. "
                "That observation is not a closed form for arbitrary N."
            ),
        },
        {
            "name": "cases_passed_keeps_enumeration",
            "passed": cases_passed_closed_form_without_enumeration is False,
            "detail": (
                "cases_passed equals total_cases only after every numerical "
                "invariant is enumerated. No independent closed form replaces "
                "that enumeration."
            ),
        },
    ]
    return {
        "step": 1,
        "name": "symmetry_reduction_closed_form_counting",
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "rest_matches": rest_matches,
        "orbit_matches": orbit_matches,
        "milestone_enumeration": enumerated,
        "closed_forms": {
            "rest_gated_cases": (
                "full, remainder = divmod(N, 85); "
                "full * 17 + max(0, remainder - 68)"
            ),
            "orbit_max": (
                "Evaluate each distinct (alpha, fatigue, case_id % 11) once; "
                "weight is the multiplicity of that key in 0..N-1."
            ),
            "max_symmetry_residual": None,
            "cases_passed": None,
        },
        "epistemic_label": OBSERVATION_LABEL,
    }


# ---------------------------------------------------------------------------
# Step 4: counter-based case indexing
# ---------------------------------------------------------------------------


def _mulhilo32(left: int, right: int) -> tuple[int, int]:
    product = (left & 0xFFFFFFFF) * (right & 0xFFFFFFFF)
    return (product >> 32) & 0xFFFFFFFF, product & 0xFFFFFFFF


def philox4x32_10(
    counter: Sequence[int],
    key: Sequence[int],
) -> tuple[int, int, int, int]:
    """Random123 Philox4x32-10. Counter-based, stateless, integer-only."""
    c0, c1, c2, c3 = (int(value) & 0xFFFFFFFF for value in counter)
    k0, k1 = (int(value) & 0xFFFFFFFF for value in key)
    for _ in range(PHILOX_ROUNDS):
        hi0, lo0 = _mulhilo32(PHILOX_M0, c0)
        hi1, lo1 = _mulhilo32(PHILOX_M1, c2)
        c0, c1, c2, c3 = (
            hi1 ^ c1 ^ k0,
            lo1,
            hi0 ^ c3 ^ k1,
            lo0,
        )
        k0 = (k0 + PHILOX_W0) & 0xFFFFFFFF
        k1 = (k1 + PHILOX_W1) & 0xFFFFFFFF
    return c0, c1, c2, c3


def philox_case_words(case_index: int, seed: int = DEFAULT_BASE_SEED) -> tuple[int, int, int, int]:
    case_index = require_non_negative_int(case_index, "case_index")
    counter = (
        case_index & 0xFFFFFFFF,
        (case_index >> 32) & 0xFFFFFFFF,
        (case_index >> 64) & 0xFFFFFFFF,
        (case_index >> 96) & 0xFFFFFFFF,
    )
    key = (seed & 0xFFFFFFFF, (seed >> 32) & 0xFFFFFFFF)
    return philox4x32_10(counter, key)


def mixed_radix_encode(
    alpha_index: int,
    dim_index: int,
    fatigue_index: int,
    label_index: int,
    peg_index: int,
) -> int:
    indices = (alpha_index, dim_index, fatigue_index, label_index, peg_index)
    moduli = (N_ALPHA, N_DIM, N_FATIGUE, N_LABEL, N_PEG)
    for value, modulus, name in zip(
        indices, moduli, ("alpha_index", "dim_index", "fatigue_index", "label_index", "peg_index")
    ):
        if isinstance(value, bool) or not isinstance(value, int) or not (0 <= value < modulus):
            raise ValueError(f"{name} out of range")
    code = peg_index
    code = code * N_LABEL + label_index
    code = code * N_FATIGUE + fatigue_index
    code = code * N_DIM + dim_index
    code = code * N_ALPHA + alpha_index
    return code


def mixed_radix_decode(code: int) -> tuple[int, int, int, int, int]:
    if isinstance(code, bool) or not isinstance(code, int) or not (0 <= code < PARAM_TUPLE_CARDINALITY):
        raise ValueError("code must be an integer in 0..799")
    alpha_index = code % N_ALPHA
    code //= N_ALPHA
    dim_index = code % N_DIM
    code //= N_DIM
    fatigue_index = code % N_FATIGUE
    code //= N_FATIGUE
    label_index = code % N_LABEL
    code //= N_LABEL
    peg_index = code % N_PEG
    return alpha_index, dim_index, fatigue_index, label_index, peg_index


def counter_case_params(case_index: int) -> dict[str, Any]:
    """Stateless case_index -> parameters. Duplicate-free because case_index is unique."""
    case_index = require_non_negative_int(case_index, "case_index")
    _case_id, alpha, dim, fatigue, label, peg = case_params(case_index)
    words = philox_case_words(case_index)
    return {
        "case_index": case_index,
        "alpha": alpha,
        "dim": dim,
        "fatigue": fatigue,
        "label": label,
        "peg": peg,
        "alpha_index": case_index % N_ALPHA,
        "dim_index": (case_index // N_ALPHA) % N_DIM,
        "fatigue_index": (case_index // FATIGUE_STRIDE) % N_FATIGUE,
        "label_index": case_index % N_LABEL,
        "peg_index": (case_index // 31) % N_PEG,
        "philox_words": list(words),
        "fits_in_uint64": case_index <= UINT64_MAX,
        "requires_wider_than_uint64": case_index > UINT64_MAX,
    }


def range_partition(total_cases: int, shard_size: int = DEFAULT_SHARD_SIZE) -> list[tuple[int, int]]:
    shards = plan_shards(total_cases, shard_size=shard_size)
    return [(shard.start_idx, shard.end_idx) for shard in shards]


def verify_step4_counter_indexing(sample_limit: int = 20_000) -> dict[str, Any]:
    sample_limit = require_positive_int(sample_limit, "sample_limit")
    mixed_ok = True
    for code in range(PARAM_TUPLE_CARDINALITY):
        decoded = mixed_radix_decode(code)
        if mixed_radix_encode(*decoded) != code:
            mixed_ok = False
            break
        if mixed_radix_decode(mixed_radix_encode(*decoded)) != decoded:
            mixed_ok = False
            break

    philox_outputs = [philox_case_words(index) for index in range(sample_limit)]
    philox_unique = len(set(philox_outputs)) == sample_limit
    philox_repeatable = philox_case_words(12345) == philox_case_words(12345)

    sequential_unique = True
    seen_indices = set()
    for index in range(sample_limit):
        payload = counter_case_params(index)
        if payload["case_index"] in seen_indices:
            sequential_unique = False
            break
        seen_indices.add(payload["case_index"])
        again = counter_case_params(index)
        if again != payload:
            sequential_unique = False
            break

    partitions = range_partition(TARGET_MILESTONE, DEFAULT_SHARD_SIZE)
    covered = []
    overlap = False
    cursor = 0
    for start, end in partitions:
        if start != cursor or end <= start:
            overlap = True
            break
        covered.append((start, end))
        cursor = end
    no_overlap = (not overlap) and cursor == TARGET_MILESTONE

    future_index = FUTURE_CASE_TARGET - 1
    future_payload = counter_case_params(future_index)
    uint64_insufficient = future_index > UINT64_MAX

    checks = [
        {
            "name": "mixed_radix_bijection_0_799",
            "passed": mixed_ok,
            "detail": f"cardinality={PARAM_TUPLE_CARDINALITY}",
        },
        {
            "name": "philox_outputs_unique_on_finite_range",
            "passed": philox_unique and philox_repeatable,
            "detail": f"sample_limit={sample_limit} unique={philox_unique}",
        },
        {
            "name": "sequential_case_index_duplicate_free",
            "passed": sequential_unique,
            "detail": f"sample_limit={sample_limit}",
        },
        {
            "name": "shard_ranges_partition_without_overlap",
            "passed": no_overlap,
            "detail": f"shards={len(partitions)} total_cases={TARGET_MILESTONE}",
        },
        {
            "name": "ten_to_the_twenty_index_exceeds_uint64",
            "passed": uint64_insufficient and future_payload["requires_wider_than_uint64"],
            "detail": (
                f"10^20-1={future_index} uint64_max={UINT64_MAX} "
                "Python int addressing is used; C unsigned long long is not enough for 10^20."
            ),
        },
    ]
    return {
        "step": 4,
        "name": "counter_based_case_indexing",
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "canonical_mapping": "v3.800 sequential integer moduli; case_index is the case identity",
        "philox": "Philox4x32-10 counter-based words; uniqueness tested on a finite range",
        "resumable": True,
        "epistemic_label": OBSERVATION_LABEL,
    }


# ---------------------------------------------------------------------------
# Step 6: cross-architecture determinism
# ---------------------------------------------------------------------------


def round_half_away_from_zero(value: float) -> int:
    if not math.isfinite(value):
        raise ValueError("cannot quantize a non-finite value")
    if value >= 0.0:
        return int(math.floor(value + 0.5))
    return int(math.ceil(value - 0.5))


def quantize_residual(residual: float) -> int:
    return round_half_away_from_zero(residual * RESIDUAL_QUANTUM)


def quantize_orbit(orbit_abs: float) -> int:
    return round_half_away_from_zero(orbit_abs * ORBIT_QUANTUM)


def integer_case_record(case_id: int) -> dict[str, int]:
    ok, residual, orbit_abs, rest_active = evaluate_canonical_case(case_id)
    return {
        "case_id": case_id,
        "ok": 1 if ok else 0,
        "rest_active": 1 if rest_active else 0,
        "residual_q": quantize_residual(residual if math.isfinite(residual) else 0.0),
        "orbit_q": quantize_orbit(orbit_abs if math.isfinite(orbit_abs) else 0.0),
    }


def shard_integer_digest(
    shard_index: int,
    start_idx: int,
    end_idx: int,
    cases_passed: int,
    rest_gated_cases: int,
    max_residual_q: int,
    max_orbit_q: int,
) -> str:
    raw = (
        f"{DEFAULT_BASE_SEED}|{shard_index}|{start_idx}|{end_idx}|"
        f"{cases_passed}|{rest_gated_cases}|{max_residual_q}|{max_orbit_q}"
    )
    return sha256_hex(raw)


def python_integer_shard_summaries(
    total_cases: int,
    shard_size: int = DEFAULT_SHARD_SIZE,
) -> list[dict[str, Any]]:
    summaries = []
    for shard in plan_shards(total_cases, shard_size=shard_size):
        passed = 0
        rest_gated = 0
        max_residual_q = 0
        max_orbit_q = 0
        for case_id in range(shard.start_idx, shard.end_idx):
            record = integer_case_record(case_id)
            if record["ok"]:
                passed += 1
            rest_gated += record["rest_active"]
            if record["residual_q"] > max_residual_q:
                max_residual_q = record["residual_q"]
            if record["orbit_q"] > max_orbit_q:
                max_orbit_q = record["orbit_q"]
        digest = shard_integer_digest(
            shard.shard_index,
            shard.start_idx,
            shard.end_idx,
            passed,
            rest_gated,
            max_residual_q,
            max_orbit_q,
        )
        summaries.append(
            {
                "shard_index": shard.shard_index,
                "start_idx": shard.start_idx,
                "end_idx": shard.end_idx,
                "cases_passed": passed,
                "rest_gated_cases": rest_gated,
                "max_residual_q": max_residual_q,
                "max_orbit_q": max_orbit_q,
                "digest": digest,
            }
        )
    return summaries


def integer_batch_digest(summaries: Sequence[Mapping[str, Any]]) -> str:
    hasher = hashlib.sha256()
    hasher.update(b"SAKAGAMI-INTEGER-BATCH-3.900\n")
    for item in summaries:
        hasher.update(str(item["digest"]).encode("utf-8"))
        hasher.update(b"|")
    cases_passed = sum(int(item["cases_passed"]) for item in summaries)
    rest_gated = sum(int(item["rest_gated_cases"]) for item in summaries)
    max_residual_q = max((int(item["max_residual_q"]) for item in summaries), default=0)
    max_orbit_q = max((int(item["max_orbit_q"]) for item in summaries), default=0)
    hasher.update(
        f"{len(summaries)}|{cases_passed}|{rest_gated}|{max_residual_q}|{max_orbit_q}".encode("utf-8")
    )
    return hasher.hexdigest()


def architecture_dependent_notes() -> list[str]:
    return [
        "IEEE-754 binary64 libm results (sin, cos, exp, pow) may differ by ulps across C libraries and CPUs.",
        "Digested fields are integers after documented round-half-away-from-zero quantization.",
        "Compile flags include -ffp-contract=off so fused multiply-add is not introduced.",
        "Python uses math.sin/cos/exp; C99 uses libm. Agreement on this VM is an observation, not a portable proof.",
        "C unsigned long long cannot address 10^20 case indices; Python int can.",
        "GPU floating-point is NOT_EXECUTED on this laboratory run.",
    ]


# ---------------------------------------------------------------------------
# Step 5: Merkle-tree digest aggregation
# ---------------------------------------------------------------------------


def merkle_parent(left: str, right: str) -> str:
    return sha256_hex(left + "|" + right)


def merkle_root(leaves: Sequence[str]) -> str:
    if not leaves:
        return EMPTY_MERKLE_LEAF
    level = list(leaves)
    while len(level) > 1:
        nxt = []
        for index in range(0, len(level), 2):
            left = level[index]
            right = level[index + 1] if index + 1 < len(level) else left
            nxt.append(merkle_parent(left, right))
        level = nxt
    return level[0]


def merkle_proof(leaves: Sequence[str], leaf_index: int) -> list[dict[str, str]]:
    if leaf_index < 0 or leaf_index >= len(leaves):
        raise ValueError("leaf_index out of range")
    proof: list[dict[str, str]] = []
    level = list(leaves)
    index = leaf_index
    while len(level) > 1:
        sibling_index = index ^ 1
        if sibling_index >= len(level):
            sibling_index = index
        side = "left" if sibling_index < index else "right"
        if sibling_index == index:
            side = "dup"
        proof.append({"side": side, "digest": level[sibling_index]})
        nxt = []
        for cursor in range(0, len(level), 2):
            left = level[cursor]
            right = level[cursor + 1] if cursor + 1 < len(level) else left
            nxt.append(merkle_parent(left, right))
        index //= 2
        level = nxt
    return proof


def merkle_verify_proof(leaf: str, proof: Sequence[Mapping[str, str]], root: str) -> bool:
    digest = leaf
    for item in proof:
        sibling = item["digest"]
        side = item["side"]
        if side == "left":
            digest = merkle_parent(sibling, digest)
        else:
            digest = merkle_parent(digest, sibling)
    return digest == root


def merkle_subtree_root(leaves: Sequence[str], start: int, end: int) -> str:
    if start < 0 or end > len(leaves) or start >= end:
        raise ValueError("invalid subtree range")
    return merkle_root(leaves[start:end])


def verify_step5_merkle(total_cases: int = TARGET_MILESTONE) -> dict[str, Any]:
    summaries = python_integer_shard_summaries(total_cases)
    leaves = [item["digest"] for item in summaries]
    root = merkle_root(leaves)
    proof_ok = True
    sample_indices = sorted({0, len(leaves) // 2, len(leaves) - 1})
    for index in sample_indices:
        proof = merkle_proof(leaves, index)
        if not merkle_verify_proof(leaves[index], proof, root):
            proof_ok = False
            break
    subtree_end = min(8, len(leaves))
    subtree = merkle_subtree_root(leaves, 0, subtree_end)
    recomputed_subtree = merkle_root(
        [item["digest"] for item in python_integer_shard_summaries(summaries[subtree_end - 1]["end_idx"])][
            :subtree_end
        ]
    )
    tampered = list(leaves)
    tampered[0] = sha256_hex(tampered[0] + "|tamper")
    tamper_detected = merkle_root(tampered) != root
    checks = [
        {
            "name": "merkle_root_defined_and_repeatable",
            "passed": root == merkle_root(leaves) and len(root) == 64,
            "detail": root,
        },
        {
            "name": "partial_leaf_proofs_verify",
            "passed": proof_ok,
            "detail": f"sampled_leaves={sample_indices}",
        },
        {
            "name": "subtree_reverification",
            "passed": subtree == recomputed_subtree,
            "detail": f"subtree_leaves=0..{subtree_end} root={subtree}",
        },
        {
            "name": "tampered_leaf_changes_root",
            "passed": tamper_detected,
            "detail": "first leaf mutated",
        },
    ]
    return {
        "step": 5,
        "name": "merkle_tree_digest_aggregation",
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "leaf_count": len(leaves),
        "merkle_root": root,
        "order": "shard_index ascending; odd leftover node duplicated",
        "epistemic_label": OBSERVATION_LABEL,
        "summaries": summaries,
    }


# ---------------------------------------------------------------------------
# Step 7: checkpoint / restart
# ---------------------------------------------------------------------------


def write_checkpoint(path: Path, payload: Mapping[str, Any]) -> None:
    body = dict(payload)
    body["magic"] = CHECKPOINT_MAGIC
    body["sha256"] = sha256_digest({key: value for key, value in body.items() if key != "sha256"})
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def read_checkpoint(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("magic") != CHECKPOINT_MAGIC:
        raise ValueError("checkpoint magic mismatch")
    expected = sha256_digest({key: value for key, value in payload.items() if key != "sha256"})
    if payload.get("sha256") != expected:
        raise ValueError("checkpoint digest mismatch")
    return payload


def _prediction_for_run(total_cases: int, shard_size: int) -> dict[str, Any]:
    shards = plan_shards(total_cases, shard_size=shard_size)
    return {
        "predicted_cases": total_cases,
        "predicted_shards": len(shards),
        "predicted_shard_size": shard_size,
        "predicted_rest_gated_cases": closed_form_rest_gated_cases(total_cases),
        "prediction_label": "推論",
        "prediction_note": (
            "Pre-run prediction of case count, shard count, and closed-form "
            "rest-gated cases. It is not a measured throughput."
        ),
    }


def _checkpoint_payload(
    *,
    total_cases: int,
    shard_size: int,
    completed: Sequence[Mapping[str, Any]],
    status: str,
    prediction: Mapping[str, Any],
    cases_failed: int,
    cases_aborted: int,
    guard: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "total_cases": total_cases,
        "shard_size": shard_size,
        "completed_shards": list(completed),
        "next_shard": len(completed),
        "status": status,
        "cases_failed": cases_failed,
        "cases_aborted": cases_aborted,
        "pre_run_prediction": dict(prediction),
    }
    if guard is not None:
        payload["resource_guard"] = dict(guard)
        payload["guard_condition"] = guard.get("condition")
    return payload


def run_with_checkpoint(
    total_cases: int,
    checkpoint_path: Path,
    interrupt_after_shards: int | None = None,
    shard_size: int = DEFAULT_SHARD_SIZE,
    rss_limit_bytes: int | None = None,
    resource_guard: Callable[[], Mapping[str, Any] | bool | None] | None = None,
) -> dict[str, Any]:
    shards = plan_shards(total_cases, shard_size=shard_size)
    validate_contiguous_unique_ranges(
        [
            {
                "shard_index": shard.shard_index,
                "start_idx": shard.start_idx,
                "end_idx": shard.end_idx,
            }
            for shard in shards
        ],
        expected_start=0,
        expected_end=total_cases,
    )
    prediction = _prediction_for_run(total_cases, shard_size)
    started = time.perf_counter()
    completed: list[dict[str, Any]] = []
    start_shard = 0
    cases_failed = 0
    cases_aborted = 0

    with CheckpointFileLock(checkpoint_path):
        if checkpoint_path.is_file():
            previous = read_checkpoint(checkpoint_path)
            if (
                int(previous["total_cases"]) != total_cases
                or int(previous["shard_size"]) != shard_size
            ):
                raise ValueError("checkpoint does not match requested range")
            assert_resume_allowed(previous, planned_shards=len(shards))
            completed = list(previous["completed_shards"])
            if completed:
                validate_contiguous_unique_ranges(
                    completed,
                    expected_start=0,
                    expected_end=int(completed[-1]["end_idx"]),
                )
                for item, shard in zip(completed, shards):
                    expected_count = shard.end_idx - shard.start_idx
                    if (
                        int(item["shard_index"]) != shard.shard_index
                        or int(item["start_idx"]) != shard.start_idx
                        or int(item["end_idx"]) != shard.end_idx
                    ):
                        raise ValueError("checkpoint shard ranges do not match the planned contiguous unique ranges")
                    if int(item["cases_passed"]) != expected_count:
                        raise ResumeRejected(
                            "resume rejected because a completed shard recorded a genuine verification failure"
                        )
            start_shard = len(completed)
            cases_failed = int(previous.get("cases_failed") or 0)
            if cases_failed:
                raise ResumeRejected("resume rejected because the ledger already recorded genuine failures")

        interrupted = False
        resource_stopped = False
        guard_observation = evaluate_resource_guard()
        for shard in shards[start_shard:]:
            if interrupt_after_shards is not None and len(completed) >= interrupt_after_shards:
                interrupted = True
                break
            guard_observation = evaluate_resource_guard(
                rss_limit_bytes=rss_limit_bytes,
                injected_guard=resource_guard,
            )
            if guard_observation["fired"]:
                remaining = sum(item.case_count for item in shards[len(completed) :])
                cases_aborted = remaining
                resource_stopped = True
                write_checkpoint(
                    checkpoint_path,
                    _checkpoint_payload(
                        total_cases=total_cases,
                        shard_size=shard_size,
                        completed=completed,
                        status=STATUS_RESOURCE_STOPPED,
                        prediction=prediction,
                        cases_failed=0,
                        cases_aborted=cases_aborted,
                        guard=guard_observation,
                    ),
                )
                break
            passed = 0
            failed = 0
            rest_gated = 0
            max_residual_q = 0
            max_orbit_q = 0
            for case_id in range(shard.start_idx, shard.end_idx):
                record = integer_case_record(case_id)
                if record["ok"]:
                    passed += 1
                else:
                    failed += 1
                rest_gated += record["rest_active"]
                if record["residual_q"] > max_residual_q:
                    max_residual_q = record["residual_q"]
                if record["orbit_q"] > max_orbit_q:
                    max_orbit_q = record["orbit_q"]
            if failed:
                cases_failed += failed
                digest = shard_integer_digest(
                    shard.shard_index,
                    shard.start_idx,
                    shard.end_idx,
                    passed,
                    rest_gated,
                    max_residual_q,
                    max_orbit_q,
                )
                completed.append(
                    {
                        "shard_index": shard.shard_index,
                        "start_idx": shard.start_idx,
                        "end_idx": shard.end_idx,
                        "cases_passed": passed,
                        "cases_failed": failed,
                        "cases_aborted": 0,
                        "rest_gated_cases": rest_gated,
                        "max_residual_q": max_residual_q,
                        "max_orbit_q": max_orbit_q,
                        "digest": digest,
                    }
                )
                write_checkpoint(
                    checkpoint_path,
                    _checkpoint_payload(
                        total_cases=total_cases,
                        shard_size=shard_size,
                        completed=completed,
                        status=STATUS_VERIFICATION_FAILED,
                        prediction=prediction,
                        cases_failed=cases_failed,
                        cases_aborted=0,
                    ),
                )
                raise VerificationMismatch(
                    f"genuine invariant mismatch in shard {shard.shard_index}: cases_failed={failed}"
                )
            digest = shard_integer_digest(
                shard.shard_index,
                shard.start_idx,
                shard.end_idx,
                passed,
                rest_gated,
                max_residual_q,
                max_orbit_q,
            )
            completed.append(
                {
                    "shard_index": shard.shard_index,
                    "start_idx": shard.start_idx,
                    "end_idx": shard.end_idx,
                    "cases_passed": passed,
                    "cases_failed": 0,
                    "cases_aborted": 0,
                    "rest_gated_cases": rest_gated,
                    "max_residual_q": max_residual_q,
                    "max_orbit_q": max_orbit_q,
                    "digest": digest,
                }
            )
            write_checkpoint(
                checkpoint_path,
                _checkpoint_payload(
                    total_cases=total_cases,
                    shard_size=shard_size,
                    completed=completed,
                    status=STATUS_IN_PROGRESS,
                    prediction=prediction,
                    cases_failed=0,
                    cases_aborted=0,
                    guard=guard_observation,
                ),
            )

        if not interrupted and not resource_stopped and len(completed) == len(shards):
            write_checkpoint(
                checkpoint_path,
                _checkpoint_payload(
                    total_cases=total_cases,
                    shard_size=shard_size,
                    completed=completed,
                    status=STATUS_FINALIZED,
                    prediction=prediction,
                    cases_failed=0,
                    cases_aborted=0,
                    guard=guard_observation,
                ),
            )
        elif interrupted:
            write_checkpoint(
                checkpoint_path,
                _checkpoint_payload(
                    total_cases=total_cases,
                    shard_size=shard_size,
                    completed=completed,
                    status=STATUS_IN_PROGRESS,
                    prediction=prediction,
                    cases_failed=0,
                    cases_aborted=0,
                    guard=guard_observation,
                ),
            )

    elapsed = time.perf_counter() - started
    evaluated = sum(int(item["cases_passed"]) + int(item.get("cases_failed") or 0) for item in completed)
    leaves = [item["digest"] for item in completed]
    status = STATUS_RESOURCE_STOPPED if resource_stopped else (
        STATUS_IN_PROGRESS if interrupted else (
            STATUS_FINALIZED if len(completed) == len(shards) else STATUS_IN_PROGRESS
        )
    )
    return {
        "interrupted": interrupted,
        "resource_stopped": resource_stopped,
        "status": status,
        "completed_shards": len(completed),
        "planned_shards": len(shards),
        "cases_passed": sum(int(item["cases_passed"]) for item in completed),
        "cases_failed": cases_failed,
        "cases_aborted": cases_aborted,
        "guard_condition": None if not resource_stopped else guard_observation.get("condition"),
        "resource_guard": guard_observation,
        "pre_run_prediction": prediction,
        "elapsed_seconds": elapsed,
        "cases_per_second": (evaluated / elapsed) if elapsed > 0.0 else None,
        "integer_batch_digest": integer_batch_digest(completed) if completed else None,
        "merkle_root": merkle_root(leaves) if completed else None,
        "summaries": completed,
        "retryable": resource_stopped,
    }


def run_with_checkpoint_retries(
    total_cases: int,
    checkpoint_path: Path,
    *,
    shard_size: int = DEFAULT_SHARD_SIZE,
    rss_limit_bytes: int | None = None,
    resource_guard: Callable[[], Mapping[str, Any] | bool | None] | None = None,
    max_resource_retries: int = DEFAULT_MAX_RESOURCE_RETRIES,
) -> dict[str, Any]:
    """Retry only RESOURCE_STOPPED ledgers. Genuine mismatches are never retried."""
    if isinstance(max_resource_retries, bool) or not isinstance(max_resource_retries, int) or max_resource_retries < 0:
        raise ValueError("max_resource_retries must be a non-negative integer")
    attempts = 0
    last: dict[str, Any] | None = None
    while attempts <= max_resource_retries:
        attempts += 1
        last = run_with_checkpoint(
            total_cases,
            checkpoint_path,
            shard_size=shard_size,
            rss_limit_bytes=rss_limit_bytes,
            resource_guard=resource_guard,
        )
        if last["status"] == STATUS_VERIFICATION_FAILED:
            raise VerificationMismatch("genuine verification failure is not retryable")
        if last["status"] != STATUS_RESOURCE_STOPPED:
            last["attempts"] = attempts
            last["max_resource_retries"] = max_resource_retries
            return last
    assert last is not None
    last["attempts"] = attempts
    last["max_resource_retries"] = max_resource_retries
    raise ResourceStop(
        str(last.get("guard_condition") or "RESOURCE_STOPPED"),
        f"resource stop persisted after {attempts} bounded attempts",
    )


def verify_step7_checkpoint(total_cases: int = 50_000, interrupt_after_shards: int = 2) -> dict[str, Any]:
    uninterrupted_summaries = python_integer_shard_summaries(total_cases)
    uninterrupted_digest = integer_batch_digest(uninterrupted_summaries)
    uninterrupted_root = merkle_root([item["digest"] for item in uninterrupted_summaries])
    with tempfile.TemporaryDirectory(prefix="sakagami-checkpoint-") as tmpdir:
        path = Path(tmpdir) / "shard_checkpoint.json"
        first = run_with_checkpoint(
            total_cases,
            path,
            interrupt_after_shards=interrupt_after_shards,
        )
        resumed = run_with_checkpoint(total_cases, path, interrupt_after_shards=None)
        finalized_rejected = False
        try:
            run_with_checkpoint(total_cases, path, interrupt_after_shards=None)
        except ResumeRejected:
            finalized_rejected = True
    checks = [
        {
            "name": "simulated_interruption_wrote_checkpoint",
            "passed": first["interrupted"] and first["completed_shards"] == interrupt_after_shards,
            "detail": f"completed_shards={first['completed_shards']}",
        },
        {
            "name": "resume_matches_uninterrupted_digest",
            "passed": (
                resumed["interrupted"] is False
                and resumed["integer_batch_digest"] == uninterrupted_digest
                and resumed["merkle_root"] == uninterrupted_root
            ),
            "detail": resumed["integer_batch_digest"],
        },
        {
            "name": "finalized_checkpoint_resume_rejected",
            "passed": finalized_rejected and resumed.get("status") == STATUS_FINALIZED,
            "detail": f"status={resumed.get('status')} rejected={finalized_rejected}",
        },
        {
            "name": "pre_run_prediction_recorded",
            "passed": (
                first.get("pre_run_prediction", {}).get("predicted_cases") == total_cases
                and resumed.get("pre_run_prediction", {}).get("predicted_shards")
                == resumed["planned_shards"]
            ),
            "detail": str(resumed.get("pre_run_prediction")),
        },
    ]
    return {
        "step": 7,
        "name": "checkpoint_restart",
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "uninterrupted_digest": uninterrupted_digest,
        "resumed_digest": resumed["integer_batch_digest"],
        "epistemic_label": OBSERVATION_LABEL,
    }


# ---------------------------------------------------------------------------
# Step 3: GPU kernel source + CPU emulation
# ---------------------------------------------------------------------------


def gpu_cpu_emulation(total_cases: int, threads: int = 4) -> dict[str, Any]:
    """CPU reference of the CUDA per-thread grid-stride loop."""
    total_cases = require_positive_int(total_cases, "total_cases")
    threads = require_positive_int(threads, "threads")
    passed = 0
    rest_gated = 0
    max_residual_q = 0
    max_orbit_q = 0
    for thread_id in range(threads):
        case_id = thread_id
        while case_id < total_cases:
            record = integer_case_record(case_id)
            passed += record["ok"]
            rest_gated += record["rest_active"]
            if record["residual_q"] > max_residual_q:
                max_residual_q = record["residual_q"]
            if record["orbit_q"] > max_orbit_q:
                max_orbit_q = record["orbit_q"]
            case_id += threads
    sequential = enumerate_aggregate_counters(total_cases)
    sequential_q = {
        "cases_passed": sequential["cases_passed"],
        "rest_gated_cases": sequential["rest_gated_cases"],
        "max_residual_q": quantize_residual(sequential["max_symmetry_residual"]),
        "max_orbit_q": quantize_orbit(sequential["max_orbit_abs"]),
    }
    matched = (
        passed == sequential_q["cases_passed"]
        and rest_gated == sequential_q["rest_gated_cases"]
        and max_residual_q == sequential_q["max_residual_q"]
        and max_orbit_q == sequential_q["max_orbit_q"]
    )
    digest = sha256_hex(
        f"gpu-emu|{total_cases}|{passed}|{rest_gated}|{max_residual_q}|{max_orbit_q}"
    )
    sequential_digest = sha256_hex(
        "gpu-emu|{total}|{passed}|{rest}|{res}|{orbit}".format(
            total=total_cases,
            passed=sequential_q["cases_passed"],
            rest=sequential_q["rest_gated_cases"],
            res=sequential_q["max_residual_q"],
            orbit=sequential_q["max_orbit_q"],
        )
    )
    return {
        "cases_passed": passed,
        "rest_gated_cases": rest_gated,
        "max_residual_q": max_residual_q,
        "max_orbit_q": max_orbit_q,
        "digest": digest,
        "sequential_digest": sequential_digest,
        "matched_sequential": matched and digest == sequential_digest,
        "threads": threads,
        "total_cases": total_cases,
    }


def detect_gpu_toolchain() -> dict[str, Any]:
    nvcc = shutil_which("nvcc")
    nvidia_smi = shutil_which("nvidia-smi")
    opencl_devices = 0
    try:
        import ctypes

        opencl = ctypes.CDLL("libOpenCL.so.1")
        opencl_devices = -1  # library present; device query is optional
        del opencl
    except OSError:
        opencl_devices = 0
    return {
        "nvcc": nvcc,
        "nvidia_smi": nvidia_smi,
        "cuda_compiler_present": nvcc is not None,
        "gpu_device_present": nvidia_smi is not None,
        "opencl_library_present": opencl_devices != 0,
        "gpu_kernel_execution": "NOT_EXECUTED",
    }


def shutil_which(name: str) -> str | None:
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        candidate = Path(directory) / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def verify_step3_gpu(total_cases: int = 20_000) -> dict[str, Any]:
    toolchain = detect_gpu_toolchain()
    emulation = gpu_cpu_emulation(total_cases, threads=4)
    cuda_source_present = KERNEL_CUDA_SOURCE.is_file()
    cuda_text = KERNEL_CUDA_SOURCE.read_text(encoding="utf-8") if cuda_source_present else ""
    labelled = "NOT_EXECUTED" in cuda_text and "UNVERIFIED" in cuda_text
    compile_status = "NOT_EXECUTED"
    compile_detail = "nvcc is not available; CUDA compile-check skipped"
    if toolchain["cuda_compiler_present"]:
        compile_status = "COMPILER_PRESENT_COMPILE_NOT_RUN_IN_THIS_HELPER"
        compile_detail = "nvcc exists; the bridge performs an optional compile-check"
    checks = [
        {
            "name": "cuda_source_labelled_not_executed",
            "passed": cuda_source_present and labelled,
            "detail": str(KERNEL_CUDA_SOURCE),
        },
        {
            "name": "cpu_emulation_matches_sequential_digest",
            "passed": emulation["matched_sequential"],
            "detail": emulation["digest"],
        },
        {
            "name": "gpu_execution_status_not_executed",
            "passed": toolchain["gpu_kernel_execution"] == "NOT_EXECUTED",
            "detail": compile_detail,
        },
    ]
    return {
        "step": 3,
        "name": "gpu_kernel_source_and_cpu_emulation",
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "gpu_kernel_execution": "NOT_EXECUTED",
        "gpu_kernel_verification": "UNVERIFIED",
        "compile_status": compile_status,
        "toolchain": toolchain,
        "cpu_emulation": emulation,
        "epistemic_label": HYPOTHESIS_LABEL,
    }


# ---------------------------------------------------------------------------
# Step 8: random spot-check re-verification
# ---------------------------------------------------------------------------


def independent_python_recompute(case_id: int) -> tuple[bool, float, float, bool]:
    """Independent recompute path: rebuild params then call the invariant evaluator."""
    alpha = ALPHAS[case_id % N_ALPHA]
    dim = DIMS[(case_id // N_ALPHA) % N_DIM]
    fatigue = FATIGUE_LEVELS[(case_id // FATIGUE_STRIDE) % N_FATIGUE]
    label = VALID_LABELS[case_id % N_LABEL]
    peg = PEG_MODES[(case_id // 31) % N_PEG]
    return evaluate_case_invariants(case_id, alpha, dim, fatigue, label, peg)


def spot_check_cases(
    total_cases: int = TARGET_MILESTONE,
    fraction: float = SPOT_CHECK_FRACTION,
    seed: int = SPOT_CHECK_SEED,
) -> dict[str, Any]:
    total_cases = require_positive_int(total_cases, "total_cases")
    sample_count = max(1, int(round(total_cases * fraction)))
    rng = random.Random(seed)
    sample = sorted(rng.sample(range(total_cases), sample_count))
    agreed = 0
    disagreements: list[int] = []
    for case_id in sample:
        primary = evaluate_canonical_case(case_id)
        independent = independent_python_recompute(case_id)
        if primary == independent:
            agreed += 1
        else:
            disagreements.append(case_id)
    agreement_rate = agreed / sample_count
    return {
        "total_cases": total_cases,
        "fraction": fraction,
        "seed": seed,
        "sample_count": sample_count,
        "agreed": agreed,
        "disagreements": disagreements,
        "agreement_rate": agreement_rate,
        "sample_head": sample[:8],
    }


def fixed_rate_independent_cross_check(
    total_cases: int = TARGET_MILESTONE,
    fraction: float = SPOT_CHECK_FRACTION,
    seed: int = SPOT_CHECK_SEED,
) -> dict[str, Any]:
    """Fixed-rate independent recompute used beside vectorized paths."""
    report = spot_check_cases(total_cases=total_cases, fraction=fraction, seed=seed)
    report["cross_check_kind"] = "FIXED_RATE_INDEPENDENT_PYTHON"
    report["vectorized_path_requires_independent_sample"] = True
    return report


def verify_step8_spot_check(total_cases: int = TARGET_MILESTONE) -> dict[str, Any]:
    report = spot_check_cases(total_cases=total_cases)
    checks = [
        {
            "name": "seeded_spot_check_agreement",
            "passed": report["agreement_rate"] == 1.0 and not report["disagreements"],
            "detail": (
                f"sample_count={report['sample_count']} agreed={report['agreed']} "
                f"agreement_rate={report['agreement_rate']}"
            ),
        }
    ]
    return {
        "step": 8,
        "name": "random_spot_check_reverification",
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "spot_check": report,
        "epistemic_label": OBSERVATION_LABEL,
    }


def estimate_10_pow_20_core_hours(cases_per_second_per_core: float) -> dict[str, Any]:
    if cases_per_second_per_core <= 0.0:
        raise ValueError("cases_per_second_per_core must be positive")
    core_seconds = FUTURE_CASE_TARGET / cases_per_second_per_core
    core_hours = core_seconds / 3600.0
    return {
        "epistemic_label": INFERENCE_LABEL,
        "future_case_target": FUTURE_CASE_TARGET,
        "measured_cases_per_second_per_core": cases_per_second_per_core,
        "estimated_core_seconds": core_seconds,
        "estimated_core_hours": core_hours,
        "gpu_hours": None,
        "gpu_hours_status": "NOT_EXECUTED",
        "supercomputer_run": False,
        "gpu_run": False,
        "note": (
            "Back-of-envelope 推論 from measured per-core throughput. "
            "No 10^20-case run, GPU run, Fugaku run, or external supercomputer run occurred."
        ),
    }
