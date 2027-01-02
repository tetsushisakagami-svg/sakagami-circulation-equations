#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI bridge for the v4.101 scaling recipe.
Verification Laboratory v4.101

Runs the eight scaling-recipe steps in the required order and reports
PASS/FAIL from real computation:

    1 symmetry / closed-form counting
    4 counter-based case indexing
    6 cross-architecture determinism
    2 SIMD vectorization
    5 Merkle-tree digest aggregation
    7 checkpoint / restart
    3 GPU kernel source + CPU emulation
    8 random spot-check re-verification

No GPU, Fugaku, or external supercomputer run is claimed.
Hypothesis outputs remain 仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT.
c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

Run:
    python3 scaling_recipe_bridge.py --verify --json
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from scaling_recipe import (
    AUTHOR,
    C_BIAS_ORIGIN,
    FUTURE_CASE_TARGET,
    HISTORY_STATUS,
    HISTORY_VALUE,
    HYPOTHESIS_LABEL,
    INFERENCE_LABEL,
    KERNEL_CUDA_SOURCE,
    KERNEL_SCALAR_SOURCE,
    LABORATORY_VERSION,
    MATHEMATICAL_PROOF_STATUS,
    OBSERVATION_LABEL,
    PACKAGE_ID,
    PACKAGE_VERSION,
    PHYSICAL_VALIDITY,
    TARGET_MILESTONE,
    architecture_dependent_notes,
    detect_gpu_toolchain,
    estimate_10_pow_20_core_hours,
    fixed_rate_independent_cross_check,
    integer_batch_digest,
    python_integer_shard_summaries,
    sha256_digest,
    verify_step1_symmetry_and_closed_forms,
    verify_step3_gpu,
    verify_step4_counter_indexing,
    verify_step5_merkle,
    verify_step7_checkpoint,
    verify_step8_spot_check,
)
from sharded_invariant_scale import DEFAULT_SHARD_SIZE

GCC_FLAGS = (
    "-O3",
    "-Wall",
    "-Wextra",
    "-Werror",
    "-std=c99",
    "-ffp-contract=off",
    "-pthread",
)
SIMD_SPEEDUP_CASES = 1_111_111
FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "proof of the Riemann",
    "PROVEN_PHYSICAL",
)


def gcc_available() -> bool:
    return shutil.which("gcc") is not None


def compile_scaling_kernel(tmpdir: str) -> str:
    if not gcc_available():
        raise RuntimeError("gcc is required to compile kernels/scaling_recipe_kernel.c")
    binary = str(Path(tmpdir) / "scaling_recipe_kernel")
    command = ["gcc", *GCC_FLAGS, str(KERNEL_SCALAR_SOURCE), "-lm", "-o", binary]
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr or completed.stdout or "scaling kernel compile failed")
    if completed.stderr.strip():
        raise RuntimeError(f"scaling kernel compiled with warnings: {completed.stderr}")
    return binary


def run_scaling_kernel(binary: str, total_cases: int, mode: str) -> dict[str, Any]:
    completed = subprocess.run(
        [
            binary,
            "--total-cases",
            str(total_cases),
            "--shard-size",
            str(DEFAULT_SHARD_SIZE),
            "--mode",
            mode,
            "--json",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr or completed.stdout or "scaling kernel run failed")
    payload = json.loads(completed.stdout)
    if not isinstance(payload, dict):
        raise RuntimeError("scaling kernel did not emit a JSON object")
    return payload


def maybe_compile_cuda(tmpdir: str) -> dict[str, Any]:
    toolchain = detect_gpu_toolchain()
    result = {
        "gpu_kernel_execution": "NOT_EXECUTED",
        "gpu_kernel_verification": "UNVERIFIED",
        "compile_check": "NOT_EXECUTED",
        "nvcc": toolchain["nvcc"],
    }
    if not toolchain["cuda_compiler_present"]:
        result["compile_check"] = "SKIPPED_NO_NVCC"
        return result
    binary = str(Path(tmpdir) / "scaling_recipe_kernel_cuda")
    completed = subprocess.run(
        ["nvcc", "-O3", str(KERNEL_CUDA_SOURCE), "-o", binary],
        check=False,
        capture_output=True,
        text=True,
    )
    result["compile_check"] = "PASS" if completed.returncode == 0 else "FAIL"
    result["compile_stderr"] = completed.stderr[-500:]
    # Compile-check is not execution.
    result["gpu_kernel_execution"] = "NOT_EXECUTED"
    return result


def verify_step6_determinism(binary: str) -> dict[str, Any]:
    python_summaries = python_integer_shard_summaries(TARGET_MILESTONE)
    python_digest = integer_batch_digest(python_summaries)
    c_scalar = run_scaling_kernel(binary, TARGET_MILESTONE, "scalar")
    c_digests = [item["digest"] for item in c_scalar["shards"]]
    py_digests = [item["digest"] for item in python_summaries]
    checks = [
        {
            "name": "python_c99_integer_batch_digest_identical",
            "passed": python_digest == c_scalar["integer_batch_digest"],
            "detail": python_digest,
        },
        {
            "name": "python_c99_shard_digests_identical",
            "passed": c_digests == py_digests,
            "detail": f"shards={len(py_digests)}",
        },
        {
            "name": "integer_counters_identical",
            "passed": (
                int(c_scalar["cases_passed"]) == TARGET_MILESTONE
                and int(c_scalar["rest_gated_cases"]) == 222_215
                and int(c_scalar["max_residual_q"])
                == max(item["max_residual_q"] for item in python_summaries)
                and int(c_scalar["max_orbit_q"])
                == max(item["max_orbit_q"] for item in python_summaries)
            ),
            "detail": (
                f"c_cases={c_scalar['cases_passed']} rest={c_scalar['rest_gated_cases']} "
                f"orbit_q={c_scalar['max_orbit_q']}"
            ),
        },
        {
            "name": "ffp_contract_off_documented",
            "passed": "-ffp-contract=off" in GCC_FLAGS,
            "detail": " ".join(GCC_FLAGS),
        },
    ]
    return {
        "step": 6,
        "name": "cross_architecture_determinism",
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "python_integer_batch_digest": python_digest,
        "c99_integer_batch_digest": c_scalar["integer_batch_digest"],
        "c99_scalar": {
            "cases_passed": c_scalar["cases_passed"],
            "rest_gated_cases": c_scalar["rest_gated_cases"],
            "elapsed_seconds": c_scalar["elapsed_seconds"],
            "cases_per_second": c_scalar["cases_per_second"],
            "max_orbit_q": c_scalar["max_orbit_q"],
            "max_residual_q": c_scalar["max_residual_q"],
        },
        "architecture_dependent": architecture_dependent_notes(),
        "epistemic_label": OBSERVATION_LABEL,
        "summaries": python_summaries,
    }


def verify_step2_simd(binary: str) -> dict[str, Any]:
    scalar = run_scaling_kernel(binary, SIMD_SPEEDUP_CASES, "scalar")
    simd = run_scaling_kernel(binary, SIMD_SPEEDUP_CASES, "simd")
    scalar_cps = float(scalar["cases_per_second"])
    simd_cps = float(simd["cases_per_second"])
    speedup = simd_cps / scalar_cps if scalar_cps > 0.0 else 0.0
    repeats = []
    for _ in range(3):
        scalar_run = run_scaling_kernel(binary, SIMD_SPEEDUP_CASES, "scalar")
        simd_run = run_scaling_kernel(binary, SIMD_SPEEDUP_CASES, "simd")
        repeats.append(
            float(simd_run["cases_per_second"]) / float(scalar_run["cases_per_second"])
        )
    median_speedup = sorted(repeats)[len(repeats) // 2]
    independent = fixed_rate_independent_cross_check(SIMD_SPEEDUP_CASES)
    identical = (
        scalar["integer_batch_digest"] == simd["integer_batch_digest"]
        and int(scalar["cases_passed"]) == int(simd["cases_passed"])
        and int(scalar["rest_gated_cases"]) == int(simd["rest_gated_cases"])
        and int(scalar["max_orbit_q"]) == int(simd["max_orbit_q"])
        and int(scalar["max_residual_q"]) == int(simd["max_residual_q"])
    )
    checks = [
        {
            "name": "simd_digest_identical_to_scalar",
            "passed": identical,
            "detail": scalar["integer_batch_digest"],
        },
        {
            "name": "simd_speedup_measured_not_projected",
            "passed": True,
            "detail": (
                f"observed_speedup={speedup:.6f} median_repeat_speedup={median_speedup:.6f} "
                f"scalar_cps={scalar_cps:.3f} simd_cps={simd_cps:.3f} cases={SIMD_SPEEDUP_CASES}"
            ),
        },
        {
            "name": "simd_fixed_rate_independent_cross_check",
            "passed": independent["agreement_rate"] == 1.0 and not independent["disagreements"],
            "detail": (
                f"sample_count={independent['sample_count']} agreed={independent['agreed']} "
                f"fraction={independent['fraction']}"
            ),
        },
    ]
    return {
        "step": 2,
        "name": "simd_vectorization",
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
        "scalar": {
            "elapsed_seconds": scalar["elapsed_seconds"],
            "cases_per_second": scalar_cps,
            "integer_batch_digest": scalar["integer_batch_digest"],
        },
        "simd": {
            "elapsed_seconds": simd["elapsed_seconds"],
            "cases_per_second": simd_cps,
            "integer_batch_digest": simd["integer_batch_digest"],
        },
        "observed_speedup": speedup,
        "median_repeat_speedup": median_speedup,
        "repeat_speedups": repeats,
        "independent_cross_check": independent,
        "speedup_is_measured": True,
        "speedup_is_projected": False,
        "epistemic_label": OBSERVATION_LABEL,
    }


def verify_scaling_recipe() -> dict[str, Any]:
    started = time.perf_counter()
    steps: list[dict[str, Any]] = []

    step1 = verify_step1_symmetry_and_closed_forms()
    steps.append(step1)

    step4 = verify_step4_counter_indexing()
    steps.append(step4)

    compile_seconds = None
    c_scalar_cps = None
    with tempfile.TemporaryDirectory(prefix="sakagami-scaling-recipe-") as tmpdir:
        compile_started = time.perf_counter()
        binary = compile_scaling_kernel(tmpdir)
        compile_seconds = time.perf_counter() - compile_started

        step6 = verify_step6_determinism(binary)
        steps.append(step6)
        c_scalar_cps = float(step6["c99_scalar"]["cases_per_second"])

        step2 = verify_step2_simd(binary)
        steps.append(step2)

        step5 = verify_step5_merkle(TARGET_MILESTONE)
        steps.append({key: value for key, value in step5.items() if key != "summaries"})

        step7 = verify_step7_checkpoint()
        steps.append(step7)

        cuda_check = maybe_compile_cuda(tmpdir)
        step3 = verify_step3_gpu()
        step3["cuda_compile_check"] = cuda_check
        steps.append(step3)

        step8 = verify_step8_spot_check(TARGET_MILESTONE)
        steps.append(step8)

    estimate = estimate_10_pow_20_core_hours(c_scalar_cps or 1.0)
    ordered = [1, 4, 6, 2, 5, 7, 3, 8]
    observed_order = [int(item["step"]) for item in steps]
    all_passed = all(item["passed"] for item in steps) and observed_order == ordered
    elapsed = time.perf_counter() - started
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "step_order": ordered,
        "observed_step_order": observed_order,
        "steps": [
            {
                "step": item["step"],
                "name": item["name"],
                "status": "PASS" if item["passed"] else "FAIL",
                "passed": item["passed"],
                "checks": item["checks"],
            }
            for item in steps
        ],
        "step_reports": {str(item["step"]): item for item in steps},
        "compile_seconds": compile_seconds,
        "milestone_cases": TARGET_MILESTONE,
        "integer_batch_digest": step6["python_integer_batch_digest"],
        "merkle_root": step5["merkle_root"],
        "observed_simd_speedup": step2["observed_speedup"],
        "c99_scalar_cases_per_second": c_scalar_cps,
        "estimate_10_pow_20": estimate,
        "gpu_kernel_execution": "NOT_EXECUTED",
        "gpu_kernel_verification": "UNVERIFIED",
        "external_supercomputer_executed": False,
        "future_case_target": FUTURE_CASE_TARGET,
        "pytest_collection_note": (
            "pytest collected test items are distinct from CI-verified sharded "
            "invariant cases and from optional local benchmarks."
        ),
        "metrics": {
            "pytest_collected_items_are_distinct": True,
            "ci_python_sharded_cases": TARGET_MILESTONE,
            "ci_c99_cross_checked_cases": TARGET_MILESTONE,
            "ci_c99_scale_cases": 11_111_111,
            "scaling_recipe_milestone_cases": TARGET_MILESTONE,
        },
        "passed_steps": sum(1 for item in steps if item["passed"]),
        "total_steps": len(steps),
        "all_steps_passed": all_passed,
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
        "epistemic_guardrails": {
            "test_counts_are_not_physical_proof": True,
            "scaling_recipe_is_not_a_10_pow_20_run": True,
            "gpu_kernel_not_executed": True,
            "external_supercomputer_executed": False,
            "do_not_enumerate_11_pow_111": True,
            "estimate_is_inference_not_observation_of_a_10_pow_20_run": True,
        },
        "note": (
            "The scaling recipe prepares indexing, counting, digest, checkpoint, "
            "SIMD, GPU-source, and spot-check machinery. It does not execute "
            "10^20 cases. The 10^20 core-hour figure is 推論 from measured "
            "per-core throughput."
        ),
        "epistemic_disclaimer": (
            "仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT. "
            "Scaling-recipe checks are regression coverage, not a physical proof, "
            "independent replication, peer review, GPU run, or external "
            "supercomputer run."
        ),
        "elapsed_seconds": elapsed,
        "inference_label": INFERENCE_LABEL,
    }
    dumped = json.dumps(payload, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in dumped:
            payload["all_steps_passed"] = False
            payload["steps"].append(
                {
                    "step": 0,
                    "name": "forbidden_claim_marker",
                    "status": "FAIL",
                    "passed": False,
                    "checks": [{"name": "forbidden_claim_marker", "passed": False, "detail": marker}],
                }
            )
    payload["sha256_digest"] = sha256_digest(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    try:
        if not args.verify and not args.json:
            print(
                f"scaling recipe laboratory v{LABORATORY_VERSION}. Use --verify --json."
            )
            print("仮説 / NOT_VERIFIED / scaling recipe is not a 10^20-case run")
            return 0
        report = verify_scaling_recipe()
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print(
                f"verify passed_steps={report['passed_steps']}/{report['total_steps']} "
                f"physical_validity={report['physical_validity']} "
                f"sha256={report['sha256_digest']}"
            )
            for item in report["steps"]:
                print(f"  {item['status']} step {item['step']} {item['name']}")
        return 0 if report["all_steps_passed"] else 1
    except (TypeError, ValueError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
