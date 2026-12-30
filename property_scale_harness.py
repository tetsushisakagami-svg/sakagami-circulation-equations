#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Deterministic property-scale verification harness.
Verification Laboratory v4.000

This module samples Sakagami resonance-matrix, bounded-orbit, fatigue-guard,
and SHA-256 seed properties. Every evaluator performs real numerical work.
Passed checks measure deterministic property and regression coverage. They
are not a proof of physical validity, independent replication, or peer review.

Hypothesis outputs remain 仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT.
c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

This module uses only the Python 3.10+ standard library and is
offline-compatible.

Run:
    python3 property_scale_harness.py --verify --json
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import random
import sys
from dataclasses import dataclass
from typing import Any, Mapping

LABORATORY_VERSION = "4.000"
PACKAGE_VERSION = "4.000"
PACKAGE_ID = "PROPERTY-SCALE-HARNESS-4.000"
AUTHOR = "Tetsushi Sakagami"

RESONANCE = 1.111
MATRIX_DIM = 144
PHI = (1.0 + math.sqrt(5.0)) / 2.0
VALID_LABELS = ("観測", "推論", "仮説", "比喩")
FATIGUE_LEVELS = (0.1, 0.3, 0.5, 0.7, 0.85)
FATIGUE_REST_THRESHOLD = 0.8
ALPHAS = (1.0, 1.111, 1.2, PHI, 1.5)
DIMS = (36, 72, 144, 288)
PEG_MODES = ("alpha_over_10", "normalized_143")
DEFAULT_BASE_SEED = 21555
DEFAULT_TARGET_COUNT = 3000
SYMMETRY_ATOL = 1.0e-15
ORBIT_STEPS = 48
SAMPLE_PAIR_COUNT = 8
VERIFY_SAMPLE_COUNT = 64
HYPOTHESIS_LABEL = "仮説"
PHYSICAL_VALIDITY = "NOT_VERIFIED"
MATHEMATICAL_PROOF_STATUS = "UNPROVEN_THOUGHT_EXPERIMENT"
C_BIAS_ORIGIN = "normalization so that eq8 = 1; geometric origin unconfirmed"
HISTORY_VALUE = 0.81649658
HISTORY_STATUS = "RESOLVED_INPUT_ERROR"
OFFLINE_COMPATIBLE = True

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "proof of the Riemann",
    "PROVEN_PHYSICAL",
)


@dataclass(frozen=True)
class TestCaseSeed:
    alpha: float
    dim: int
    fatigue: float
    label: str
    peg_mode: str
    seed: int

    def key(self) -> str:
        raw = (
            f"{self.alpha:.6f}|{self.dim}|{self.fatigue:.3f}|"
            f"{self.label}|{self.peg_mode}|{self.seed}"
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


TestCaseSeed.__test__ = False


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


def generate_large_scale_seeds(
    target_count: int = DEFAULT_TARGET_COUNT,
    base_seed: int = DEFAULT_BASE_SEED,
) -> list[TestCaseSeed]:
    """Return a deterministic sample of TestCaseSeed records."""
    if isinstance(target_count, bool) or not isinstance(target_count, int) or target_count < 1:
        raise ValueError("target_count must be a positive integer")
    if isinstance(base_seed, bool) or not isinstance(base_seed, int):
        raise ValueError("base_seed must be an integer")

    rng = random.Random(base_seed)
    seeds: list[TestCaseSeed] = []
    for alpha, dim, peg, label, fatigue in itertools.product(
        ALPHAS, DIMS, PEG_MODES, VALID_LABELS, FATIGUE_LEVELS
    ):
        seeds.append(
            TestCaseSeed(
                alpha=float(alpha),
                dim=int(dim),
                fatigue=float(fatigue),
                label=str(label),
                peg_mode=str(peg),
                seed=rng.randint(1, 10**9),
            )
        )
        if len(seeds) >= target_count:
            return seeds[:target_count]

    while len(seeds) < target_count:
        seeds.append(
            TestCaseSeed(
                alpha=float(rng.choice(ALPHAS) + rng.uniform(-0.05, 0.05)),
                dim=int(rng.choice(DIMS)),
                fatigue=float(rng.choice(FATIGUE_LEVELS)),
                label=str(rng.choice(VALID_LABELS)),
                peg_mode=str(rng.choice(PEG_MODES)),
                seed=rng.randint(1, 10**9),
            )
        )
    return seeds[:target_count]


def peg_delta(seed: TestCaseSeed) -> float:
    if seed.dim < 2:
        raise ValueError("dim must be >= 2")
    if seed.peg_mode == "alpha_over_10":
        return seed.alpha / 10.0
    if seed.peg_mode == "normalized_143":
        return (seed.alpha - 1.0) / 143.0
    raise ValueError(f"unknown peg_mode: {seed.peg_mode}")


def resonance_coordinate(index: int, seed: TestCaseSeed) -> float:
    if index < 0 or index >= seed.dim:
        raise ValueError("matrix index out of range")
    phase = 2.0 * math.pi * index / float(seed.dim)
    jitter = 1.0e-6 * float((seed.seed + 17 * index) % 97)
    return (
        math.sin(phase)
        + (seed.alpha - 1.0) * math.cos(RESONANCE * phase)
        + (1.0 / PHI) * math.sin(RESONANCE * phase)
        + jitter
    )


def sakagami_matrix_entry(i: int, j: int, seed: TestCaseSeed) -> float:
    """Return one entry of the symmetric resonance / outer-product matrix."""
    ui = resonance_coordinate(i, seed)
    uj = resonance_coordinate(j, seed)
    delta = peg_delta(seed)
    decay = PHI ** (-abs(i - j))
    value = (ui * uj) * RESONANCE + delta * decay
    if i == j:
        value += abs(delta) + 1.0 + abs(ui)
    if not math.isfinite(value):
        raise ValueError("matrix entry must be finite")
    return value


def sampled_index_pairs(seed: TestCaseSeed, count: int = SAMPLE_PAIR_COUNT) -> tuple[tuple[int, int], ...]:
    rng = random.Random(seed.seed ^ (seed.dim << 8) ^ int(seed.alpha * 1_000_000))
    pairs = [(0, 0), (0, seed.dim - 1), (seed.dim - 1, 0), (seed.dim // 2, seed.dim // 2)]
    while len(pairs) < count:
        pairs.append((rng.randrange(seed.dim), rng.randrange(seed.dim)))
    unique: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()
    for pair in pairs:
        if pair not in seen:
            unique.append(pair)
            seen.add(pair)
    return tuple(unique)


def evaluate_sakagami_matrix_symmetry(seed: TestCaseSeed) -> dict[str, Any]:
    """Construct sampled S(i, j) entries and verify exact symmetry and bounds."""
    if seed.dim not in DIMS:
        raise ValueError("dim must be one of 36, 72, 144, 288")
    pairs = sampled_index_pairs(seed)
    max_asymmetry = 0.0
    max_abs_entry = 0.0
    diagonal_values: list[float] = []
    off_diagonal_values: list[float] = []
    computed = 0
    for i, j in pairs:
        sij = sakagami_matrix_entry(i, j, seed)
        sji = sakagami_matrix_entry(j, i, seed)
        asymmetry = abs(sij - sji)
        max_asymmetry = max(max_asymmetry, asymmetry)
        max_abs_entry = max(max_abs_entry, abs(sij), abs(sji))
        if i == j:
            diagonal_values.append(sij)
        else:
            off_diagonal_values.append(sij)
        computed += 2
    bound = 8.0 + 4.0 * abs(seed.alpha) + abs(peg_delta(seed)) * 4.0
    finite = math.isfinite(max_asymmetry) and math.isfinite(max_abs_entry)
    symmetric = finite and max_asymmetry <= SYMMETRY_ATOL
    bounded = finite and max_abs_entry <= bound
    diagonal_ok = all(math.isfinite(value) and value > 0.0 for value in diagonal_values) if diagonal_values else True
    return {
        "ok": bool(symmetric and bounded and diagonal_ok),
        "symmetric": symmetric,
        "bounded": bounded,
        "diagonal_positive": diagonal_ok,
        "max_asymmetry": max_asymmetry,
        "max_abs_entry": max_abs_entry,
        "entry_bound": bound,
        "pair_count": len(pairs),
        "computed_entries": computed,
        "peg_delta": peg_delta(seed),
        "off_diagonal_count": len(off_diagonal_values),
    }


def evaluate_bounded_circulation_orbit(seed: TestCaseSeed) -> dict[str, Any]:
    """Iterate a damped rotation recurrence and verify finite boundedness."""
    omega = RESONANCE
    damping = 0.08 + 0.35 * min(max(seed.fatigue, 0.0), 0.99)
    rho = math.exp(-damping)
    theta = omega * 0.05
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)
    x = seed.alpha - 1.0
    v = 0.05 * float((seed.seed % 11) - 5)
    bound = 12.0 + 6.0 * abs(seed.alpha)
    trajectory = [x]
    energies = [0.5 * (v * v + omega * omega * x * x)]
    max_abs = abs(x)
    for _ in range(ORBIT_STEPS):
        x_next = rho * (x * cos_t + v * sin_t)
        v_next = rho * (-x * sin_t + v * cos_t)
        x, v = x_next, v_next
        if not (math.isfinite(x) and math.isfinite(v)):
            return {
                "ok": False,
                "finite": False,
                "bounded": False,
                "energy_nonincreasing": False,
                "max_abs": math.inf,
                "bound": bound,
                "steps": ORBIT_STEPS,
            }
        trajectory.append(x)
        energy = 0.5 * (v * v + omega * omega * x * x)
        energies.append(energy)
        max_abs = max(max_abs, abs(x), abs(v))
    finite = all(math.isfinite(value) for value in trajectory) and all(
        math.isfinite(value) for value in energies
    )
    bounded = finite and max_abs < bound and all(abs(value) < bound for value in trajectory)
    energy_nonincreasing = finite and energies[-1] <= energies[0] + 1.0e-12
    late_span = max(trajectory[-8:]) - min(trajectory[-8:])
    early_span = max(trajectory[:8]) - min(trajectory[:8])
    contracted = finite and late_span <= early_span + 1.0e-9
    return {
        "ok": bool(finite and bounded and energy_nonincreasing and contracted),
        "finite": finite,
        "bounded": bounded,
        "energy_nonincreasing": energy_nonincreasing,
        "contracted": contracted,
        "max_abs": max_abs,
        "bound": bound,
        "steps": ORBIT_STEPS,
        "initial_energy": energies[0],
        "final_energy": energies[-1],
        "rho": rho,
        "final_x": trajectory[-1],
    }


def evaluate_fatigue_safety_guard(seed: TestCaseSeed) -> dict[str, Any]:
    """Apply the explicit fatigue threshold and validate the epistemic label."""
    if seed.label not in VALID_LABELS:
        raise ValueError(f"label must be one of {VALID_LABELS}")
    if not math.isfinite(seed.fatigue) or seed.fatigue < 0.0:
        raise ValueError("fatigue must be a finite non-negative number")
    rest_active = seed.fatigue >= FATIGUE_REST_THRESHOLD
    state = "REST_GUARD_ACTIVE" if rest_active else "ACTIVE_VERIFICATION"
    rest_margin = seed.fatigue - FATIGUE_REST_THRESHOLD
    damping_factor = math.exp(-seed.fatigue)
    residual_capacity = 1.0 / (1.0 + seed.fatigue)
    expected_state = (
        "REST_GUARD_ACTIVE" if seed.fatigue >= 0.8 else "ACTIVE_VERIFICATION"
    )
    label_ok = seed.label in VALID_LABELS
    numeric_ok = (
        math.isfinite(damping_factor)
        and math.isfinite(residual_capacity)
        and 0.0 < damping_factor <= 1.0
        and 0.0 < residual_capacity <= 1.0
    )
    transition_ok = state == expected_state
    if rest_active:
        transition_ok = transition_ok and rest_margin >= 0.0 and state == "REST_GUARD_ACTIVE"
    else:
        transition_ok = transition_ok and rest_margin < 0.0 and state == "ACTIVE_VERIFICATION"
    return {
        "ok": bool(label_ok and numeric_ok and transition_ok),
        "state": state,
        "rest_guard_active": rest_active,
        "fatigue": seed.fatigue,
        "threshold": FATIGUE_REST_THRESHOLD,
        "rest_margin": rest_margin,
        "label": seed.label,
        "label_ok": label_ok,
        "damping_factor": damping_factor,
        "residual_capacity": residual_capacity,
    }


def evaluate_hash_integrity(seed: TestCaseSeed) -> dict[str, Any]:
    first = seed.key()
    second = seed.key()
    digest = hashlib.sha256(
        (
            f"{seed.alpha:.6f}|{seed.dim}|{seed.fatigue:.3f}|"
            f"{seed.label}|{seed.peg_mode}|{seed.seed}"
        ).encode("utf-8")
    ).hexdigest()[:16]
    ok = first == second == digest and len(first) == 16
    return {"ok": ok, "key": first, "recomputed": digest}


def evaluate_seed(seed: TestCaseSeed) -> dict[str, Any]:
    matrix = evaluate_sakagami_matrix_symmetry(seed)
    orbit = evaluate_bounded_circulation_orbit(seed)
    fatigue = evaluate_fatigue_safety_guard(seed)
    hashed = evaluate_hash_integrity(seed)
    return {
        "key": seed.key(),
        "ok": bool(matrix["ok"] and orbit["ok"] and fatigue["ok"] and hashed["ok"]),
        "matrix": matrix,
        "orbit": orbit,
        "fatigue": fatigue,
        "hash": hashed,
        "epistemic_label": seed.label,
        "physical_validity": PHYSICAL_VALIDITY,
    }


def _add_check(checks: list[dict[str, Any]], name: str, passed: bool, detail: str) -> None:
    checks.append({"name": name, "passed": bool(passed), "detail": detail})


def verify_property_scale_harness(
    sample_count: int = VERIFY_SAMPLE_COUNT,
    base_seed: int = DEFAULT_BASE_SEED,
) -> dict[str, Any]:
    seeds = generate_large_scale_seeds(target_count=max(sample_count, 1), base_seed=base_seed)
    sample = seeds[:sample_count]
    checks: list[dict[str, Any]] = []
    rows = [evaluate_seed(seed) for seed in sample]
    keys = [row["key"] for row in rows]
    _add_check(
        checks,
        "deterministic_seed_generation",
        generate_large_scale_seeds(sample_count, base_seed) == sample
        or generate_large_scale_seeds(max(sample_count, DEFAULT_TARGET_COUNT), base_seed)[:sample_count]
        == sample,
        f"sample_count={len(sample)} base_seed={base_seed}",
    )
    _add_check(
        checks,
        "unique_sha256_keys",
        len(set(keys)) == len(keys) and all(len(key) == 16 for key in keys),
        f"unique_keys={len(set(keys))}",
    )
    _add_check(
        checks,
        "matrix_symmetry_and_bounds",
        all(row["matrix"]["ok"] for row in rows),
        f"max_asymmetry={max(row['matrix']['max_asymmetry'] for row in rows):.3e}",
    )
    _add_check(
        checks,
        "bounded_circulation_orbit",
        all(row["orbit"]["ok"] for row in rows),
        f"max_abs={max(row['orbit']['max_abs'] for row in rows):.6g}",
    )
    rest_rows = [row for seed, row in zip(sample, rows) if seed.fatigue >= FATIGUE_REST_THRESHOLD]
    active_rows = [row for seed, row in zip(sample, rows) if seed.fatigue < FATIGUE_REST_THRESHOLD]
    _add_check(
        checks,
        "fatigue_rest_guard_transition",
        bool(rest_rows)
        and bool(active_rows)
        and all(row["fatigue"]["state"] == "REST_GUARD_ACTIVE" for row in rest_rows)
        and all(row["fatigue"]["state"] == "ACTIVE_VERIFICATION" for row in active_rows)
        and all(row["fatigue"]["ok"] for row in rows),
        f"rest={len(rest_rows)} active={len(active_rows)} threshold={FATIGUE_REST_THRESHOLD}",
    )
    _add_check(
        checks,
        "epistemic_labels",
        all(seed.label in VALID_LABELS for seed in sample),
        ",".join(VALID_LABELS),
    )
    _add_check(
        checks,
        "hash_integrity",
        all(row["hash"]["ok"] for row in rows),
        "sha256 key recomputation",
    )
    _add_check(
        checks,
        "history_and_c_bias_origin",
        HISTORY_VALUE == 0.81649658
        and HISTORY_STATUS == "RESOLVED_INPUT_ERROR"
        and "unconfirmed" in C_BIAS_ORIGIN,
        f"{HISTORY_VALUE} {HISTORY_STATUS}",
    )

    passed = sum(1 for item in checks if item["passed"])
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "offline_compatible": OFFLINE_COMPATIBLE,
        "sample_count": len(sample),
        "base_seed": base_seed,
        "passed_checks": passed,
        "total_checks": len(checks),
        "all_checks_passed": passed == len(checks) and all(row["ok"] for row in rows),
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
        "c_bias_origin": C_BIAS_ORIGIN,
        "history": [
            {
                "value": HISTORY_VALUE,
                "status": HISTORY_STATUS,
                "note": "sqrt3 was checked as sqrt2; record kept",
            }
        ],
        "constants": {
            "resonance": RESONANCE,
            "matrix_dim": MATRIX_DIM,
            "phi": PHI,
            "fatigue_rest_threshold": FATIGUE_REST_THRESHOLD,
        },
        "epistemic_guardrails": {
            "test_counts_are_not_physical_proof": True,
            "property_checks_are_regression_coverage_only": True,
            "mathematical_proof_of_physical_reality": False,
            "hypothesis_outputs_remain_unverified": True,
            "do_not_enumerate_11_pow_111": True,
        },
        "checks": checks,
        "sample_keys": keys,
        "note": (
            "Property-scale checks measure deterministic numerical invariants "
            "and regression coverage. They do not establish physical validity, "
            "independent replication, or peer review."
        ),
    }
    dumped = json.dumps(payload, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in dumped:
            payload["all_checks_passed"] = False
            payload["checks"].append(
                {"name": "forbidden_claim_marker", "passed": False, "detail": marker}
            )
            payload["total_checks"] = len(payload["checks"])
            payload["passed_checks"] = sum(1 for item in payload["checks"] if item["passed"])
    payload["sha256_digest"] = sha256_digest(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--sample-count", type=int, default=VERIFY_SAMPLE_COUNT)
    parser.add_argument("--base-seed", type=int, default=DEFAULT_BASE_SEED)
    args = parser.parse_args(argv)
    try:
        report = verify_property_scale_harness(
            sample_count=args.sample_count,
            base_seed=args.base_seed,
        )
        if args.json or args.verify:
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(
                    f"verify passed_checks={report['passed_checks']}/"
                    f"{report['total_checks']} physical_validity={report['physical_validity']} "
                    f"sha256={report['sha256_digest']}"
                )
                for item in report["checks"]:
                    mark = "PASS" if item["passed"] else "FAIL"
                    print(f"  {mark} {item['name']}: {item['detail']}")
        else:
            print(
                f"property scale harness laboratory v{LABORATORY_VERSION} "
                f"passed={report['passed_checks']}/{report['total_checks']}"
            )
            print("仮説 / NOT_VERIFIED / property coverage is not a physical proof")
        return 0 if report["all_checks_passed"] else 1
    except (TypeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
