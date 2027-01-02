#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Python-vs-C99 exact cross-verification bridge for sharded invariant audits.
Verification Laboratory v4.106

This module compiles kernels/sharded_invariant_kernel.c with a strict C99
warning line, runs the multi-threaded kernel, and cross-checks the results
against sharded_invariant_scale.py. Matching counts and SHA-256 digests are
numerical regression observations. They are not a proof of physical
validity, independent replication, peer review, or a record of execution
on Fugaku or any external supercomputer.

Pytest collected test items, CI-verified sharded cases, and optional local
benchmarks are distinct metrics.

Hypothesis outputs remain 仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT.
c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

This module uses only the Python 3.10+ standard library plus a system gcc
when the C99 kernel is compiled. Compiled binaries are written to a
temporary directory and are not committed.

Run:
    python3 c99_sharded_audit_bridge.py --verify --json
"""

from __future__ import annotations

import os
import signal
import sys

_C99_INTERRUPT_REQUESTED = False
_scale = None


def _on_c99_interrupt(signum: int, frame: object) -> None:
    global _C99_INTERRUPT_REQUESTED
    _C99_INTERRUPT_REQUESTED = True
    if _scale is not None:
        _scale._INTERRUPT_REQUESTED = True


def install_c99_interrupt_handlers() -> None:
    """Map SIGINT and SIGTERM to the interrupt flag once handlers can run."""
    signal.signal(signal.SIGINT, _on_c99_interrupt)
    signal.signal(signal.SIGTERM, _on_c99_interrupt)


install_c99_interrupt_handlers()

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Mapping

from sharded_invariant_scale import (
    DEFAULT_SHARD_SIZE,
    HISTORY_STATUS,
    HISTORY_VALUE,
    SYMMETRY_ATOL,
    TARGET_MILESTONE,
    ShardRunInterrupted,
    expected_rest_gated_cases,
    plan_shards,
    verify_sharded_invariant_scale,
)
import sharded_invariant_scale as _scale

install_c99_interrupt_handlers()

LABORATORY_VERSION = "4.106"
PACKAGE_VERSION = "4.106"
PACKAGE_ID = "C99-SHARDED-AUDIT-BRIDGE-4.106"


class C99AuditInterrupted(Exception):
    """Raised when the Python shard phase stops before the C scale kernel."""

    def __init__(self, python_report: Mapping[str, Any]):
        super().__init__("c99 sharded audit interrupted")
        self.python_report = dict(python_report)
AUTHOR = "Tetsushi Sakagami"
HYPOTHESIS_LABEL = "仮説"
PHYSICAL_VALIDITY = "NOT_VERIFIED"
MATHEMATICAL_PROOF_STATUS = "UNPROVEN_THOUGHT_EXPERIMENT"
C_BIAS_ORIGIN = "normalization so that eq8 = 1; geometric origin unconfirmed"
OFFLINE_COMPILE_REQUIRES_GCC = True

KERNEL_SOURCE = Path(__file__).resolve().parent / "kernels" / "sharded_invariant_kernel.c"
GCC_FLAGS = (
    "-O3",
    "-Wall",
    "-Wextra",
    "-Werror",
    "-std=c99",
    "-ffp-contract=off",
    "-pthread",
)
SCALE_CASES = 11_111_111
SCALE_SHARDS = 1_112
MILESTONE_REST_GATED = 222_215
SCALE_REST_GATED = 2_222_219
ORBIT_ATOL = 1.0e-12
CHECKSUM_REL_TOL = 1.0e-8
CHECKSUM_ABS_TOL = 1.0e-4
LOCAL_XEON_BENCHMARK = {
    "label": "SINGLE_RUN_LOCAL_BENCHMARK",
    "hardware": "optional local 8-core Intel Xeon reference",
    "cases": 4_444_444_444,
    "shards": 444_445,
    "elapsed_seconds": 103.560,
    "cases_per_second": 42_900_000,
    "peak_rss_mb": 28.98,
    "batch_digest": "483729f41999ade04d4d97655a67926a751fdaf298c0eccf2fca69a75c45a857",
    "run_on_every_ci_pr": False,
    "external_supercomputer_executed": False,
    "note": (
        "Single-run local benchmark recorded for citation. It is not executed "
        "on every CI pull request and is not an external supercomputer run."
    ),
}

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "proof of the Riemann",
    "PROVEN_PHYSICAL",
)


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


def gcc_available() -> bool:
    return shutil.which("gcc") is not None


def compile_command(binary: str) -> list[str]:
    return ["gcc", *GCC_FLAGS, str(KERNEL_SOURCE), "-lm", "-o", binary]


def compile_sharded_kernel(tmpdir: str) -> str:
    if not gcc_available():
        raise RuntimeError("gcc is required to compile kernels/sharded_invariant_kernel.c")
    if not KERNEL_SOURCE.is_file():
        raise RuntimeError(f"missing kernel source: {KERNEL_SOURCE}")
    binary = str(Path(tmpdir) / "sharded_invariant_kernel")
    completed = subprocess.run(
        compile_command(binary),
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr or completed.stdout or "C99 kernel compile failed")
    if completed.stderr.strip():
        raise RuntimeError(f"C99 kernel compiled with warnings: {completed.stderr}")
    return binary


def run_c_kernel(
    binary: str,
    total_cases: int,
    shard_size: int,
    threads: int | str,
) -> dict[str, Any]:
    command = [
        binary,
        "--total-cases",
        str(total_cases),
        "--shard-size",
        str(shard_size),
        "--threads",
        str(threads),
        "--json",
    ]
    completed = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr or completed.stdout or "C99 kernel run failed")
    payload = json.loads(completed.stdout)
    if not isinstance(payload, dict):
        raise RuntimeError("C99 kernel did not emit a JSON object")
    return payload


def python_batch_digest(
    total_cases: int,
    shard_size: int,
    cases_passed: int,
    rest_gated_cases: int,
    max_symmetry_residual: float,
    max_orbit_abs: float,
) -> str:
    shards = plan_shards(total_cases, shard_size=shard_size)
    hasher = hashlib.sha256()
    for shard in shards:
        hasher.update(shard.digest().encode("utf-8"))
        hasher.update(b"|")
    hasher.update(
        (
            f"{len(shards)}|{cases_passed}|{rest_gated_cases}|"
            f"{max_symmetry_residual:.16e}|{max_orbit_abs:.16e}"
        ).encode("utf-8")
    )
    return hasher.hexdigest()


def default_thread_count() -> int:
    count = os.cpu_count() or 1
    return max(1, count)


def multi_thread_count(requested: int | None = None) -> int:
    if requested is not None:
        if isinstance(requested, bool) or not isinstance(requested, int) or requested <= 0:
            raise ValueError("threads must be a positive integer")
        return requested
    return max(2, default_thread_count())


def _check(name: str, passed: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "passed": bool(passed), "detail": detail}


def _checksums_close(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=CHECKSUM_REL_TOL, abs_tol=CHECKSUM_ABS_TOL)


def verify_c99_sharded_audit(
    total_cases: int = TARGET_MILESTONE,
    shard_size: int = DEFAULT_SHARD_SIZE,
    threads: int | None = None,
) -> dict[str, Any]:
    if _C99_INTERRUPT_REQUESTED:
        raise KeyboardInterrupt
    started = time.perf_counter()
    multi_threads = multi_thread_count(threads)
    compile_started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="sakagami-c99-sharded-") as tmpdir:
        binary = compile_sharded_kernel(tmpdir)
        compile_seconds = time.perf_counter() - compile_started

        c_one = run_c_kernel(binary, total_cases, shard_size, 1)
        c_multi = run_c_kernel(binary, total_cases, shard_size, multi_threads)
        python_report = verify_sharded_invariant_scale(
            total_cases=total_cases,
            shard_size=shard_size,
        )
        if python_report.get("status") == "INTERRUPTED":
            raise C99AuditInterrupted(python_report)
        scale = run_c_kernel(binary, SCALE_CASES, shard_size, multi_threads)

    py_digest = python_batch_digest(
        SCALE_CASES,
        shard_size,
        int(scale["cases_passed"]),
        int(scale["rest_gated_cases"]),
        float(scale["max_symmetry_residual"]),
        float(scale["max_orbit_abs"]),
    )
    expected_milestone_rest = expected_rest_gated_cases(total_cases)
    expected_scale_rest = expected_rest_gated_cases(SCALE_CASES)
    planned_scale_shards = len(plan_shards(SCALE_CASES, shard_size=shard_size))

    checks = [
        _check(
            "strict_c99_compile",
            True,
            "gcc " + " ".join(GCC_FLAGS) + " kernels/sharded_invariant_kernel.c -lm",
        ),
        _check(
            "milestone_python_cases",
            python_report["cases_passed"] == total_cases and python_report["all_checks_passed"],
            f"python_cases_passed={python_report['cases_passed']}",
        ),
        _check(
            "milestone_c99_one_thread_cases",
            int(c_one["cases_passed"]) == total_cases and int(c_one["cases_failed"]) == 0,
            f"c99_1thread cases_passed={c_one['cases_passed']} cases_failed={c_one['cases_failed']}",
        ),
        _check(
            "milestone_c99_multi_thread_cases",
            int(c_multi["cases_passed"]) == total_cases and int(c_multi["cases_failed"]) == 0,
            (
                f"c99_multithread threads={c_multi['threads']} "
                f"cases_passed={c_multi['cases_passed']} cases_failed={c_multi['cases_failed']}"
            ),
        ),
        _check(
            "milestone_rest_gated_exact",
            (
                int(c_one["rest_gated_cases"]) == expected_milestone_rest
                and int(c_multi["rest_gated_cases"]) == expected_milestone_rest
                and int(python_report["rest_gated_cases"]) == expected_milestone_rest
                and (
                    total_cases != TARGET_MILESTONE
                    or expected_milestone_rest == MILESTONE_REST_GATED
                )
            ),
            (
                f"rest_gated python={python_report['rest_gated_cases']} "
                f"c1={c_one['rest_gated_cases']} cN={c_multi['rest_gated_cases']} "
                f"expected={expected_milestone_rest}"
            ),
        ),
        _check(
            "milestone_symmetry_residual",
            (
                float(c_one["max_symmetry_residual"]) <= SYMMETRY_ATOL
                and float(c_multi["max_symmetry_residual"]) <= SYMMETRY_ATOL
                and float(python_report["max_symmetry_residual"]) <= SYMMETRY_ATOL
                and float(c_one["max_symmetry_residual"])
                == float(python_report["max_symmetry_residual"])
            ),
            (
                f"c99={c_one['max_symmetry_residual']} "
                f"python={python_report['max_symmetry_residual']}"
            ),
        ),
        _check(
            "milestone_orbit_abs_parity",
            abs(float(c_one["max_orbit_abs"]) - float(python_report["max_orbit_abs"])) <= ORBIT_ATOL
            and abs(float(c_multi["max_orbit_abs"]) - float(python_report["max_orbit_abs"]))
            <= ORBIT_ATOL,
            (
                f"c99={c_one['max_orbit_abs']} python={python_report['max_orbit_abs']} "
                f"atol={ORBIT_ATOL}"
            ),
        ),
        _check(
            "milestone_batch_digest_exact",
            (
                c_one["batch_digest"] == python_report["batch_digest"]
                and c_multi["batch_digest"] == python_report["batch_digest"]
            ),
            python_report["batch_digest"],
        ),
        _check(
            "one_vs_multi_thread_determinism",
            (
                int(c_one["cases_passed"]) == int(c_multi["cases_passed"])
                and int(c_one["rest_gated_cases"]) == int(c_multi["rest_gated_cases"])
                and float(c_one["max_symmetry_residual"]) == float(c_multi["max_symmetry_residual"])
                and float(c_one["max_orbit_abs"]) == float(c_multi["max_orbit_abs"])
                and c_one["batch_digest"] == c_multi["batch_digest"]
                and _checksums_close(float(c_one["orbit_checksum"]), float(c_multi["orbit_checksum"]))
                and _checksums_close(float(c_one["delta_checksum"]), float(c_multi["delta_checksum"]))
            ),
            (
                f"digest={c_one['batch_digest']} "
                f"orbit_checksum_delta="
                f"{abs(float(c_one['orbit_checksum']) - float(c_multi['orbit_checksum'])):.3e}"
            ),
        ),
        _check(
            "scale_c99_cases",
            (
                int(scale["cases_passed"]) == SCALE_CASES
                and int(scale["cases_failed"]) == 0
                and int(scale["shards_executed"]) == planned_scale_shards
                and (shard_size != DEFAULT_SHARD_SIZE or planned_scale_shards == SCALE_SHARDS)
            ),
            (
                f"cases_passed={scale['cases_passed']} cases_failed={scale['cases_failed']} "
                f"shards={scale['shards_executed']}"
            ),
        ),
        _check(
            "scale_rest_gated_and_symmetry",
            (
                int(scale["rest_gated_cases"]) == expected_scale_rest
                and (
                    SCALE_CASES != 11_111_111 or expected_scale_rest == SCALE_REST_GATED
                )
                and float(scale["max_symmetry_residual"]) <= SYMMETRY_ATOL
            ),
            (
                f"rest_gated_cases={scale['rest_gated_cases']} expected={expected_scale_rest} "
                f"max_symmetry_residual={scale['max_symmetry_residual']}"
            ),
        ),
        _check(
            "scale_python_recomputed_batch_digest",
            scale["batch_digest"] == py_digest,
            py_digest,
        ),
        _check(
            "history_and_c_bias_origin",
            HISTORY_VALUE == 0.81649658
            and HISTORY_STATUS == "RESOLVED_INPUT_ERROR"
            and "unconfirmed" in C_BIAS_ORIGIN,
            f"{HISTORY_VALUE} {HISTORY_STATUS}",
        ),
        _check(
            "epistemic_labels_remain_unverified",
            (
                c_one.get("physical_validity") == PHYSICAL_VALIDITY
                and c_one.get("epistemic_label") == HYPOTHESIS_LABEL
                and python_report.get("physical_validity") == PHYSICAL_VALIDITY
            ),
            "仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT",
        ),
    ]
    passed_checks = sum(1 for item in checks if item["passed"])
    elapsed = time.perf_counter() - started
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "kernel_source": "kernels/sharded_invariant_kernel.c",
        "compile_flags": " ".join(GCC_FLAGS) + " -lm",
        "compiled_binary_committed": False,
        "total_cases": total_cases,
        "shard_size": shard_size,
        "one_thread": 1,
        "multi_threads": int(c_multi["threads"]),
        "compile_seconds": compile_seconds,
        "python_milestone": {
            "cases_passed": python_report["cases_passed"],
            "rest_gated_cases": python_report["rest_gated_cases"],
            "max_symmetry_residual": python_report["max_symmetry_residual"],
            "max_orbit_abs": python_report["max_orbit_abs"],
            "batch_digest": python_report["batch_digest"],
            "elapsed_seconds": python_report["elapsed_seconds"],
            "shards_executed": python_report["shards_executed"],
        },
        "c99_one_thread": c_one,
        "c99_multi_thread": c_multi,
        "c99_scale": scale,
        "aggregated_cross_check_counts": {
            "one_thread_cases_passed": int(c_one["cases_passed"]),
            "one_thread_cases_failed": int(c_one["cases_failed"]),
            "multi_thread_cases_passed": int(c_multi["cases_passed"]),
            "multi_thread_cases_failed": int(c_multi["cases_failed"]),
            "multi_threads": int(c_multi["threads"]),
            "scale_cases_passed": int(scale["cases_passed"]),
            "scale_cases_failed": int(scale["cases_failed"]),
            "python_cases_passed": int(python_report["cases_passed"]),
            "note": (
                "Worker counts are summed after the C99 kernel merges per-thread "
                "accumulators. Pytest items remain a separate metric."
            ),
        },
        "scale_python_recomputed_batch_digest": py_digest,
        "pytest_collection_note": (
            "pytest collected test items are distinct from CI-verified sharded "
            "invariant cases. The optional local Xeon benchmark is a third, "
            "separate metric and is not run on every CI pull request."
        ),
        "metrics": {
            "pytest_collected_items_are_distinct": True,
            "ci_python_sharded_cases": total_cases,
            "ci_c99_cross_checked_cases": total_cases,
            "ci_c99_scale_cases": SCALE_CASES,
            "optional_local_benchmark": LOCAL_XEON_BENCHMARK,
        },
        "passed_checks": passed_checks,
        "total_checks": len(checks),
        "all_checks_passed": passed_checks == len(checks),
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
            "c99_python_parity_is_not_physical_truth": True,
            "pytest_items_are_not_sharded_case_counts": True,
            "local_benchmark_is_not_ci_or_supercomputer": True,
            "mathematical_proof_of_physical_reality": False,
            "hypothesis_outputs_remain_unverified": True,
            "do_not_enumerate_11_pow_111": True,
            "external_supercomputer_executed": False,
        },
        "checks": checks,
        "note": (
            "Python-vs-C99 exact cross-verification measures deterministic "
            "numerical and governance coverage of the written sharded "
            "invariants. It does not establish physical validity, independent "
            "replication, or peer review."
        ),
        "epistemic_disclaimer": (
            "仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT. "
            "C99 vs Python agreement on sharded invariant cases is regression "
            "coverage, not a physical proof, independent replication, peer "
            "review, or an external supercomputer run."
        ),
        "elapsed_seconds": elapsed,
    }
    dumped = json.dumps(payload, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in dumped:
            payload["all_checks_passed"] = False
            payload["checks"].append(_check("forbidden_claim_marker", False, marker))
            payload["total_checks"] = len(payload["checks"])
            payload["passed_checks"] = sum(1 for item in payload["checks"] if item["passed"])
    payload["sha256_digest"] = sha256_digest(payload)
    return payload


def _c99_interrupted_report() -> dict[str, Any]:
    note = (
        "INTERRUPTED: the C99 audit stopped before the requested range finished; "
        "it is not a PASS for the requested range."
    )
    progress = dict(_scale._LAST_PROGRESS)
    total_cases = TARGET_MILESTONE
    shard_size = DEFAULT_SHARD_SIZE
    argv = sys.argv[1:]
    if "--total-cases" in argv:
        index = argv.index("--total-cases")
        if index + 1 < len(argv) and argv[index + 1].isdigit():
            total_cases = int(argv[index + 1])
    if "--shard-size" in argv:
        index = argv.index("--shard-size")
        if index + 1 < len(argv) and argv[index + 1].isdigit():
            shard_size = int(argv[index + 1])
    shards_total = (total_cases + shard_size - 1) // shard_size if shard_size > 0 else 0
    shards_done = int(progress.get("shards_executed", 0))
    return {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "status": "INTERRUPTED",
        "partial": True,
        "interrupted": True,
        "all_checks_passed": False,
        "physical_validity": "NOT_VERIFIED",
        "epistemic_label": "仮説",
        "status_note": note,
        "shards_done": shards_done,
        "shards_total": shards_total,
        "cases_checked": int(progress.get("cases_checked", 0)),
        "cases_aborted": int(progress.get("cases_aborted", 0)),
        "total_cases_requested": total_cases,
        "shard_size": shard_size,
    }


def main(argv: list[str] | None = None) -> int:
    install_c99_interrupt_handlers()
    if _C99_INTERRUPT_REQUESTED:
        report = _c99_interrupted_report()
        if "--json" in (argv if argv is not None else sys.argv[1:]):
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        print(report["status_note"], file=sys.stderr)
        return 130
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--total-cases", type=int, default=TARGET_MILESTONE)
    parser.add_argument("--shard-size", type=int, default=DEFAULT_SHARD_SIZE)
    parser.add_argument("--threads", type=int, default=None)
    args = parser.parse_args(argv)
    try:
        if not args.verify and not args.json:
            print(
                f"C99 sharded audit bridge laboratory v{LABORATORY_VERSION}. "
                "Use --verify --json."
            )
            print("仮説 / NOT_VERIFIED / C vs Python parity is not a physical proof")
            return 0
        report = verify_c99_sharded_audit(
            total_cases=args.total_cases,
            shard_size=args.shard_size,
            threads=args.threads,
        )
        if _C99_INTERRUPT_REQUESTED:
            raise KeyboardInterrupt
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print(
                f"verify passed_checks={report['passed_checks']}/"
                f"{report['total_checks']} "
                f"c99_cases_passed={report['c99_one_thread']['cases_passed']} "
                f"physical_validity={report['physical_validity']} "
                f"sha256={report['sha256_digest']}"
            )
            for item in report["checks"]:
                mark = "PASS" if item["passed"] else "FAIL"
                print(f"  {mark} {item['name']}: {item['detail']}")
        if _C99_INTERRUPT_REQUESTED:
            raise KeyboardInterrupt
        return 0 if report["all_checks_passed"] else 1
    except C99AuditInterrupted as exc:
        report = exc.python_report
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        print(
            "INTERRUPTED: the Python shard phase stopped before the C scale kernel; "
            "it is not a PASS for the requested range.",
            file=sys.stderr,
        )
        if report.get("status_note"):
            print(report["status_note"], file=sys.stderr)
        return 130
    except (KeyboardInterrupt, ShardRunInterrupted):
        report = _c99_interrupted_report()
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        print(report["status_note"], file=sys.stderr)
        return 130
    except (TypeError, ValueError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    install_c99_interrupt_handlers()
    _c99_exit = main()
    if _C99_INTERRUPT_REQUESTED:
        _c99_exit = 130
    sys.stdout.flush()
    sys.stderr.flush()
    if _C99_INTERRUPT_REQUESTED:
        _c99_exit = 130
    os._exit(_c99_exit)
