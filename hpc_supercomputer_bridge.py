#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verification Laboratory v3.100 — Supercomputer & HPC Compatibility
HPC / Supercomputer Bridge (standard library only)

Deterministic sharded runner for:
- 1L Earth-sphere special-bridge parameter sweeps
- lazy BigInt sampling of the 4 × 11^111 hypothesis lattice

This module is offline / air-gapped compatible. It uses only the Python
3.10+ standard library, performs no network access, and does not require
third-party packages. Optional mpi4py is detected when present and is
never mandatory.

HPC templates and this sharded runner are verified locally and are ready
for external HPC deployment. This repository has not executed the code on
Fugaku or any other external supercomputer.

Every hypothesis / bridge / lattice output carries explicit epistemic
labels: 仮説, NOT_VERIFIED, UNPROVEN_THOUGHT_EXPERIMENT. Distinguish
観測・推論・仮説・比喩（詩型）. Finite numerical checks are not
mathematical proofs, physical validation, independent replication, or
peer review.

c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

Run:
    python3 hpc_supercomputer_bridge.py --mode all --json
    python3 hpc_supercomputer_bridge.py --mode bridge-sweep --shard-id 0 --num-shards 4 --json
    python3 hpc_supercomputer_bridge.py --merge-shards /tmp/hpc-shards --json
    python3 hpc_supercomputer_bridge.py --verify --json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Mapping

from earth_1l_special_bridge import (
    BRIDGE_COUNT,
    BRIDGE_IDS,
    C_BIAS_ORIGIN,
    DEFAULT_LAMBDA,
    HISTORY_STATUS,
    HISTORY_VALUE,
    HYPOTHESIS_LABEL,
    PHYSICAL_VALIDITY,
    VERIFICATION_STATUS,
    evaluate_bridge,
    get_bridge,
    standard_1l_limit_verified,
)


LABORATORY_VERSION = "3.100"
PACKAGE_VERSION = "3.000"
PACKAGE_ID = "HPC-SUPERCOMPUTER-BRIDGE-3.000"
AUTHOR = "Tetsushi Sakagami"
MATHEMATICAL_PROOF_STATUS = "UNPROVEN_THOUGHT_EXPERIMENT"
MATERIALIZATION_MODE = "LAZY_SYMBOLIC_BIGINT_BIJECTION"
TAXONOMY_ROLE = "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING"
HPC_EXECUTION_STATUS = "LOCAL_VERIFIED_READY_FOR_EXTERNAL_HPC"
OFFLINE_COMPATIBLE = True
EXTERNAL_SUPERCOMPUTER_EXECUTED = False
FUGAKU_EXECUTED = False

CORRECTION_BASE = 11
LATTICE_DIMENSION = 111
TOTAL_MODES = 11 ** 111
TOTAL_MODES_STR = str(TOTAL_MODES)
LATTICE_4X_CARDINALITY = 4 * TOTAL_MODES
LATTICE_4X_CARDINALITY_STR = str(LATTICE_4X_CARDINALITY)
BASE11_ALPHABET = "0123456789A"
BASE11_WIDTH = 111

DEFAULT_SEED = 11111
DEFAULT_SAMPLES_PER_SHARD = 8
# Keep λ small enough that existing inverse round-trips remain defined.
# λ = 0 recovers the standard 1L formula; positive values exercise guards.
LAMBDA_GRID = (0.0, 1.0e-6, 1.0e-4, DEFAULT_LAMBDA)
DIGEST_EXCLUDED_KEYS = frozenset(
    {
        "content_sha256",
        "timing_seconds",
        "elapsed_seconds",
        "merge_timing_seconds",
    }
)
FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "proof of the Riemann",
)
MODES = ("bridge-sweep", "lattice-sample", "all")
ROOT = Path(__file__).resolve().parent
HPC_TEMPLATE_FILES = (
    "hpc/slurm_array.sbatch",
    "hpc/pbs_array.pbs",
    "hpc/fugaku_pjsub.sh",
    "hpc/apptainer.def",
    "hpc/README.md",
)

LIMITATIONS = (
    "Hypothesis / numerical HPC runner only. Local shard, merge, and SHA-256 "
    "checks do not prove physical validity, independent replication, peer "
    "review, or that this code has already been executed on Fugaku or any "
    "external supercomputer. Templates are ready for external HPC deployment. "
    "c_bias geometric origin is unconfirmed."
)


def _canonical_json(payload: Any) -> str:
    return json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )


def content_digest(payload: Mapping[str, Any]) -> str:
    """SHA-256 of canonical content, excluding timing and the digest field."""
    body = {key: value for key, value in payload.items() if key not in DIGEST_EXCLUDED_KEYS}
    return hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()


def attach_digest(payload: dict[str, Any]) -> dict[str, Any]:
    payload["content_sha256"] = content_digest(payload)
    return payload


def verify_digest(payload: Mapping[str, Any]) -> bool:
    recorded = payload.get("content_sha256")
    if not isinstance(recorded, str) or len(recorded) != 64:
        return False
    return recorded == content_digest(payload)


def _env_int(name: str) -> int | None:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _normalize_array_index(raw: int, count: int | None, minimum: int | None) -> int:
    if minimum is not None:
        return raw - minimum
    if count is None:
        return raw
    if 0 <= raw < count:
        return raw
    if 1 <= raw <= count:
        return raw - 1
    raise ValueError(f"array index {raw} is outside 0..{count - 1} / 1..{count}")


def _try_mpi4py() -> dict[str, Any]:
    try:
        from mpi4py import MPI  # type: ignore
    except Exception:
        return {"available": False, "rank": None, "size": None}
    comm = MPI.COMM_WORLD
    return {
        "available": True,
        "rank": int(comm.Get_rank()),
        "size": int(comm.Get_size()),
    }


def detect_runtime(
    *,
    shard_id: int | None = None,
    num_shards: int | None = None,
    workers: int = 1,
) -> dict[str, Any]:
    """Detect scheduler / rank metadata and resolve shard coordinates."""
    slurm_array_id = _env_int("SLURM_ARRAY_TASK_ID")
    slurm_array_count = _env_int("SLURM_ARRAY_TASK_COUNT")
    slurm_array_min = _env_int("SLURM_ARRAY_TASK_MIN")
    slurm_procid = _env_int("SLURM_PROCID")
    slurm_ntasks = _env_int("SLURM_NTASKS")

    pbs_index = _env_int("PBS_ARRAY_INDEX")
    if pbs_index is None:
        pbs_index = _env_int("PBS_ARRAYID")
    pbs_size = _env_int("PBS_ARRAY_SIZE")
    if pbs_size is None:
        pbs_num = _env_int("PBS_ARRAY_NUM")
        pbs_size = pbs_num

    pjm_subjob = _env_int("PJM_SUBJOBID")
    pjm_bulk = _env_int("PJM_BULKNUM")
    ompi_rank = _env_int("OMPI_COMM_WORLD_RANK")
    ompi_size = _env_int("OMPI_COMM_WORLD_SIZE")
    pmix_rank = _env_int("PMIX_RANK")
    pmix_size = _env_int("PMIX_SIZE")
    pmi_rank = _env_int("PMI_RANK")
    pmi_size = _env_int("PMI_SIZE")
    mpi4py_info = _try_mpi4py()

    backends: list[str] = []
    if slurm_array_id is not None or slurm_procid is not None:
        backends.append("slurm")
    if pbs_index is not None:
        backends.append("pbs")
    if pjm_subjob is not None or ompi_rank is not None or pmix_rank is not None or pmi_rank is not None:
        backends.append("fujitsu_pjm_or_mpi")
    if mpi4py_info["available"]:
        backends.append("mpi4py")
    if workers > 1:
        backends.append("multiprocessing")
    if not backends:
        backends.append("local")

    resolved_shard = 0
    resolved_shards = 1
    source = "local-default"

    if shard_id is not None or num_shards is not None:
        if shard_id is None or num_shards is None:
            raise ValueError("--shard-id and --num-shards must be provided together")
        resolved_shard = shard_id
        resolved_shards = num_shards
        source = "cli"
    elif slurm_array_id is not None and slurm_array_count is not None:
        resolved_shard = _normalize_array_index(
            slurm_array_id, slurm_array_count, slurm_array_min
        )
        resolved_shards = slurm_array_count
        source = "slurm-array"
    elif pbs_index is not None and pbs_size is not None:
        resolved_shard = _normalize_array_index(pbs_index, pbs_size, None)
        resolved_shards = pbs_size
        source = "pbs-array"
    elif pjm_subjob is not None and pjm_bulk is not None:
        resolved_shard = _normalize_array_index(pjm_subjob, pjm_bulk, None)
        resolved_shards = pjm_bulk
        source = "pjm-bulk"
    elif slurm_procid is not None and slurm_ntasks is not None:
        resolved_shard = slurm_procid
        resolved_shards = slurm_ntasks
        source = "slurm-rank"
    elif ompi_rank is not None and ompi_size is not None:
        resolved_shard = ompi_rank
        resolved_shards = ompi_size
        source = "ompi-rank"
    elif pmix_rank is not None and pmix_size is not None:
        resolved_shard = pmix_rank
        resolved_shards = pmix_size
        source = "pmix-rank"
    elif pmi_rank is not None and pmi_size is not None:
        resolved_shard = pmi_rank
        resolved_shards = pmi_size
        source = "pmi-rank"
    elif mpi4py_info["available"] and mpi4py_info["size"]:
        resolved_shard = int(mpi4py_info["rank"])
        resolved_shards = int(mpi4py_info["size"])
        source = "mpi4py"

    if resolved_shards < 1:
        raise ValueError("num_shards must be >= 1")
    if resolved_shard < 0 or resolved_shard >= resolved_shards:
        raise ValueError(
            f"shard_id must satisfy 0 <= shard_id < num_shards, got {resolved_shard}/{resolved_shards}"
        )

    rank = (
        slurm_procid
        if slurm_procid is not None
        else ompi_rank
        if ompi_rank is not None
        else pmix_rank
        if pmix_rank is not None
        else pmi_rank
        if pmi_rank is not None
        else mpi4py_info["rank"]
        if mpi4py_info["available"]
        else resolved_shard
    )
    size = (
        slurm_ntasks
        if slurm_ntasks is not None
        else ompi_size
        if ompi_size is not None
        else pmix_size
        if pmix_size is not None
        else pmi_size
        if pmi_size is not None
        else mpi4py_info["size"]
        if mpi4py_info["available"]
        else resolved_shards
    )

    return {
        "backends": backends,
        "primary_backend": backends[0],
        "shard_source": source,
        "shard_id": resolved_shard,
        "num_shards": resolved_shards,
        "rank": rank,
        "size": size,
        "workers": workers,
        "slurm": {
            "array_task_id": slurm_array_id,
            "array_task_count": slurm_array_count,
            "array_task_min": slurm_array_min,
            "procid": slurm_procid,
            "ntasks": slurm_ntasks,
        },
        "pbs": {"array_index": pbs_index, "array_size": pbs_size},
        "pjm": {"subjobid": pjm_subjob, "bulknum": pjm_bulk},
        "mpi": {
            "ompi_rank": ompi_rank,
            "ompi_size": ompi_size,
            "pmix_rank": pmix_rank,
            "pmix_size": pmix_size,
            "pmi_rank": pmi_rank,
            "pmi_size": pmi_size,
            "mpi4py_available": mpi4py_info["available"],
            "mpi4py_rank": mpi4py_info["rank"],
            "mpi4py_size": mpi4py_info["size"],
        },
        "offline_compatible": OFFLINE_COMPATIBLE,
        "external_supercomputer_executed": EXTERNAL_SUPERCOMPUTER_EXECUTED,
        "fugaku_executed": FUGAKU_EXECUTED,
        "hpc_execution_status": HPC_EXECUTION_STATUS,
    }


def environment_metadata(runtime: Mapping[str, Any]) -> dict[str, Any]:
    cpu_count = os.cpu_count() or 1
    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "cpu_count": cpu_count,
        "scheduler": runtime["primary_backend"],
        "backends": list(runtime["backends"]),
        "rank": runtime["rank"],
        "size": runtime["size"],
        "shard_id": runtime["shard_id"],
        "num_shards": runtime["num_shards"],
        "shard_source": runtime["shard_source"],
        "offline_compatible": True,
        "network_access": False,
        "mandatory_third_party_packages": [],
        "optional_mpi4py": runtime["mpi"]["mpi4py_available"],
        "omp_num_threads": os.environ.get("OMP_NUM_THREADS"),
    }


def epistemic_header() -> dict[str, Any]:
    return {
        "epistemic_label": HYPOTHESIS_LABEL,
        "epistemic_label_en": "HYPOTHESIS",
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "distinguish": ["観測", "推論", "仮説", "比喩（詩型）"],
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": C_BIAS_ORIGIN,
        "limitations": LIMITATIONS,
    }


def _require_plain_int(name: str, value: Any, *, minimum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a plain int")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def index_to_base11_str(index: int) -> str:
    remaining = _require_plain_int("index", index, minimum=0)
    if remaining >= TOTAL_MODES:
        raise ValueError("index must satisfy 0 <= index < 11**111")
    digits = [0] * LATTICE_DIMENSION
    for slot in range(LATTICE_DIMENSION):
        remaining, digits[slot] = divmod(remaining, CORRECTION_BASE)
    if remaining != 0:
        raise RuntimeError("index decoding left a non-zero remainder")
    return "".join(BASE11_ALPHABET[digit] for digit in reversed(digits))


def lattice_4x_decompose(global_index: int) -> tuple[int, int]:
    index = _require_plain_int("global_index", global_index, minimum=0)
    if index >= LATTICE_4X_CARDINALITY:
        raise ValueError("global_index must satisfy 0 <= index < 4 * 11**111")
    return divmod(index, 4)


def deterministic_lattice_4x_index(seed: int, shard_id: int, sample_index: int) -> int:
    material = f"lattice-4x|{seed}|{shard_id}|{sample_index}|{LATTICE_4X_CARDINALITY_STR}"
    digest = hashlib.sha256(material.encode("utf-8")).hexdigest()
    return int(digest, 16) % LATTICE_4X_CARDINALITY


def sample_lattice_4x_entry(seed: int, shard_id: int, sample_index: int) -> dict[str, Any]:
    global_index = deterministic_lattice_4x_index(seed, shard_id, sample_index)
    mode_index, base_class_idx = lattice_4x_decompose(global_index)
    base11_id = index_to_base11_str(mode_index)
    if len(base11_id) != BASE11_WIDTH:
        raise RuntimeError("canonical base-11 coordinate must be 111 characters")
    return {
        "sample_index": sample_index,
        "global_index": global_index,
        "global_index_str": str(global_index),
        "mode_index": mode_index,
        "mode_index_str": str(mode_index),
        "base_class_idx": base_class_idx,
        "base11_id": base11_id,
        "lattice_4x_cardinality_str": LATTICE_4X_CARDINALITY_STR,
        "lattice_cardinality_str": TOTAL_MODES_STR,
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
        "taxonomy_role": TAXONOMY_ROLE,
        "materialization_mode": MATERIALIZATION_MODE,
        "exhaustive_materialization": False,
        "physical_validity_established": False,
        "note": (
            "Lazy BigInt sample of the 4 × 11^111 hypothesis space. "
            "The space is never enumerated or dumped."
        ),
    }


def bridge_work_items() -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for bridge_id in BRIDGE_IDS:
        for lam in LAMBDA_GRID:
            items.append(
                {
                    "kind": "interior",
                    "bridge_id": bridge_id,
                    "lambda_coupling": lam,
                    "guarded_boundary": False,
                }
            )
            if lam > 0.0:
                items.append(
                    {
                        "kind": "boundary_guard",
                        "bridge_id": bridge_id,
                        "lambda_coupling": lam,
                        "guarded_boundary": True,
                    }
                )
    return items


def shard_indices(total: int, shard_id: int, num_shards: int) -> list[int]:
    return [index for index in range(total) if index % num_shards == shard_id]


def _finite_or_none(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number


def evaluate_bridge_item(item: Mapping[str, Any]) -> dict[str, Any]:
    bridge_id = str(item["bridge_id"])
    lam = float(item["lambda_coupling"])
    guarded = bool(item["guarded_boundary"])
    row = evaluate_bridge(bridge_id, lambda_coupling=lam, guarded_boundary=guarded)
    recovered = standard_1l_limit_verified(bridge_id)
    finite = bool(row["bridged_is_finite"]) and _finite_or_none(row["bridged_value"]) is not None
    checks = {
        "finite": finite,
        "epistemic_label": row["epistemic_label"] == HYPOTHESIS_LABEL,
        "physical_validity": row["physical_validity"] == PHYSICAL_VALIDITY,
        "verification_status": row["verification_status"] == VERIFICATION_STATUS,
        "lambda0_recovery": recovered,
    }
    if lam == 0.0 and not guarded:
        checks["lambda0_matches_standard"] = bool(
            row["standard_value"] is not None
            and row["bridged_value"] is not None
            and math.isclose(
                float(row["bridged_value"]),
                float(row["standard_value"]),
                rel_tol=1.0e-12,
                abs_tol=0.0,
            )
        )
    if lam > 0.0 and guarded:
        checks["positive_lambda_guard_finite"] = finite
    passed = all(checks.values())
    return {
        "kind": item["kind"],
        "bridge_id": bridge_id,
        "lambda_coupling": lam,
        "guarded_boundary": guarded,
        "bridged_value": _finite_or_none(row["bridged_value"]),
        "standard_value": _finite_or_none(row["standard_value"]),
        "standard_1l_limit_verified": recovered,
        "checks": checks,
        "passed": passed,
        "epistemic_label": HYPOTHESIS_LABEL,
        "verification_status": VERIFICATION_STATUS,
        "physical_validity": PHYSICAL_VALIDITY,
        "family": get_bridge(bridge_id)["family"],
    }


def _map_items(func, items: list[Any], workers: int) -> list[Any]:
    if workers <= 1 or len(items) <= 1:
        return [func(item) for item in items]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(func, items))


def run_bridge_sweep(
    *,
    shard_id: int,
    num_shards: int,
    workers: int = 1,
) -> dict[str, Any]:
    items = bridge_work_items()
    selected = [items[index] for index in shard_indices(len(items), shard_id, num_shards)]
    results = _map_items(evaluate_bridge_item, selected, workers)
    passed = sum(1 for row in results if row["passed"])
    lambda0_rows = [
        row
        for row in results
        if row["lambda_coupling"] == 0.0 and not row["guarded_boundary"]
    ]
    guard_rows = [row for row in results if row["guarded_boundary"]]
    return {
        "mode": "bridge-sweep",
        "bridge_count": BRIDGE_COUNT,
        "lambda_grid": list(LAMBDA_GRID),
        "work_item_count_total": len(items),
        "work_item_count_shard": len(results),
        "passed_checks": passed,
        "total_checks": len(results),
        "lambda0_recovery_count": sum(
            1 for row in lambda0_rows if row["standard_1l_limit_verified"]
        ),
        "positive_lambda_guard_count": sum(1 for row in guard_rows if row["passed"]),
        "results": results,
        "epistemic_label": HYPOTHESIS_LABEL,
        "verification_status": VERIFICATION_STATUS,
        "physical_validity": PHYSICAL_VALIDITY,
    }


def run_lattice_sample(
    *,
    shard_id: int,
    num_shards: int,
    seed: int,
    samples_per_shard: int,
) -> dict[str, Any]:
    del num_shards  # each shard independently draws samples_per_shard indices
    samples = [
        sample_lattice_4x_entry(seed, shard_id, sample_index)
        for sample_index in range(samples_per_shard)
    ]
    labeled = all(
        sample["epistemic_label"] == "仮説"
        and sample["physical_validity"] == "NOT_VERIFIED"
        and sample["mathematical_proof_status"] == MATHEMATICAL_PROOF_STATUS
        and sample["exhaustive_materialization"] is False
        for sample in samples
    )
    unique_indices = len({sample["global_index"] for sample in samples})
    return {
        "mode": "lattice-sample",
        "seed": seed,
        "samples_per_shard": samples_per_shard,
        "sample_count": len(samples),
        "unique_index_count": unique_indices,
        "passed_checks": len(samples) if labeled else 0,
        "total_checks": len(samples),
        "lattice_4x_cardinality_str": LATTICE_4X_CARDINALITY_STR,
        "materialization_mode": MATERIALIZATION_MODE,
        "exhaustive_materialization": False,
        "samples": samples,
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
        "taxonomy_role": TAXONOMY_ROLE,
    }


def run_shard(
    *,
    mode: str,
    shard_id: int | None = None,
    num_shards: int | None = None,
    seed: int = DEFAULT_SEED,
    samples_per_shard: int = DEFAULT_SAMPLES_PER_SHARD,
    workers: int = 1,
) -> dict[str, Any]:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    seed = _require_plain_int("seed", seed)
    samples_per_shard = _require_plain_int("samples_per_shard", samples_per_shard, minimum=1)
    workers = _require_plain_int("workers", workers, minimum=1)
    runtime = detect_runtime(shard_id=shard_id, num_shards=num_shards, workers=workers)
    started = time.perf_counter()
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "mode": mode,
        "seed": seed,
        "samples_per_shard": samples_per_shard,
        "shard_id": runtime["shard_id"],
        "num_shards": runtime["num_shards"],
        "environment": environment_metadata(runtime),
        "runtime": runtime,
        **epistemic_header(),
        "hpc_execution_status": HPC_EXECUTION_STATUS,
        "external_supercomputer_executed": False,
        "fugaku_executed": False,
        "offline_compatible": True,
    }
    if mode in ("bridge-sweep", "all"):
        payload["bridge_sweep"] = run_bridge_sweep(
            shard_id=runtime["shard_id"],
            num_shards=runtime["num_shards"],
            workers=workers,
        )
    if mode in ("lattice-sample", "all"):
        payload["lattice_sample"] = run_lattice_sample(
            shard_id=runtime["shard_id"],
            num_shards=runtime["num_shards"],
            seed=seed,
            samples_per_shard=samples_per_shard,
        )
    passed = 0
    total = 0
    if "bridge_sweep" in payload:
        passed += payload["bridge_sweep"]["passed_checks"]
        total += payload["bridge_sweep"]["total_checks"]
    if "lattice_sample" in payload:
        passed += payload["lattice_sample"]["passed_checks"]
        total += payload["lattice_sample"]["total_checks"]
    payload["passed_checks"] = passed
    payload["total_checks"] = total
    payload["all_checks_passed"] = passed == total and total > 0
    payload["timing_seconds"] = round(time.perf_counter() - started, 6)
    attach_digest(payload)
    dumped = _canonical_json({k: v for k, v in payload.items() if k != "timing_seconds"})
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in dumped:
            raise RuntimeError(f"forbidden claim marker present: {marker}")
    return payload


def _load_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"corrupted shard file: {path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"shard file is not a JSON object: {path}")
    return payload


def merge_shards(directory: str | Path) -> dict[str, Any]:
    started = time.perf_counter()
    root = Path(directory)
    if not root.is_dir():
        raise ValueError(f"shard directory does not exist: {root}")
    files = sorted(path for path in root.iterdir() if path.suffix == ".json")
    if not files:
        raise ValueError(f"no shard JSON files found in {root}")

    shards: list[dict[str, Any]] = []
    seen: dict[int, Path] = {}
    expected_shards: int | None = None
    expected_mode: str | None = None
    for path in files:
        payload = _load_json(path)
        if not verify_digest(payload):
            raise ValueError(f"SHA-256 digest mismatch or missing digest: {path}")
        shard_id = payload.get("shard_id")
        num_shards = payload.get("num_shards")
        mode = payload.get("mode")
        if not isinstance(shard_id, int) or not isinstance(num_shards, int):
            raise ValueError(f"shard_id/num_shards missing or invalid: {path}")
        if shard_id in seen:
            raise ValueError(f"duplicate shard_id {shard_id}: {seen[shard_id]} and {path}")
        seen[shard_id] = path
        if expected_shards is None:
            expected_shards = num_shards
        elif num_shards != expected_shards:
            raise ValueError("inconsistent num_shards across shard files")
        if expected_mode is None:
            expected_mode = str(mode)
        elif mode != expected_mode:
            raise ValueError("inconsistent mode across shard files")
        shards.append(payload)

    assert expected_shards is not None
    missing = [index for index in range(expected_shards) if index not in seen]
    extra = [index for index in seen if index < 0 or index >= expected_shards]
    if missing or extra:
        raise ValueError(
            f"incomplete shard coverage: missing={missing} extra={extra} expected=0..{expected_shards - 1}"
        )

    shards.sort(key=lambda row: int(row["shard_id"]))
    shard_digests = [row["content_sha256"] for row in shards]
    passed = sum(int(row.get("passed_checks", 0)) for row in shards)
    total = sum(int(row.get("total_checks", 0)) for row in shards)
    merged: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "mode": expected_mode,
        "num_shards": expected_shards,
        "shard_ids": [row["shard_id"] for row in shards],
        "coverage_complete": True,
        "shard_digests": shard_digests,
        "passed_checks": passed,
        "total_checks": total,
        "all_checks_passed": passed == total and total > 0,
        "environment": {
            "offline_compatible": True,
            "python_version": platform.python_version(),
            "cpu_count": os.cpu_count() or 1,
        },
        **epistemic_header(),
        "hpc_execution_status": HPC_EXECUTION_STATUS,
        "external_supercomputer_executed": False,
        "fugaku_executed": False,
        "offline_compatible": True,
        "shards": [
            {
                "shard_id": row["shard_id"],
                "content_sha256": row["content_sha256"],
                "passed_checks": row["passed_checks"],
                "total_checks": row["total_checks"],
                "mode": row["mode"],
            }
            for row in shards
        ],
        "combined_note": (
            "Combined digest covers complete 0..num_shards-1 coverage and each "
            "shard SHA-256. Local merge verification is not an external "
            "supercomputer execution record."
        ),
    }
    combined_material = {
        "package_id": PACKAGE_ID,
        "mode": expected_mode,
        "num_shards": expected_shards,
        "shard_digests": shard_digests,
        "passed_checks": passed,
        "total_checks": total,
    }
    merged["combined_sha256"] = hashlib.sha256(
        _canonical_json(combined_material).encode("utf-8")
    ).hexdigest()
    merged["merge_timing_seconds"] = round(time.perf_counter() - started, 6)
    attach_digest(merged)
    return merged


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _add_check(checks: list[dict[str, Any]], name: str, passed: bool, detail: str) -> None:
    checks.append({"name": name, "passed": bool(passed), "detail": detail})


def verify_local(*, workers: int = 1) -> dict[str, Any]:
    """Local multi-shard end-to-end verification. Not an external HPC run."""
    checks: list[dict[str, Any]] = []
    started = time.perf_counter()

    local_runtime = detect_runtime(workers=workers)
    _add_check(
        checks,
        "scheduler_fallback_local",
        local_runtime["primary_backend"] in {"local", "multiprocessing"}
        or "local" in local_runtime["backends"]
        or local_runtime["shard_source"] in {"local-default", "cli"},
        local_runtime["shard_source"],
    )
    _add_check(
        checks,
        "offline_compatible",
        local_runtime["offline_compatible"] is True,
        "offline_compatible",
    )
    _add_check(
        checks,
        "fugaku_not_claimed",
        local_runtime["fugaku_executed"] is False
        and local_runtime["external_supercomputer_executed"] is False,
        HPC_EXECUTION_STATUS,
    )

    saved = {
        key: os.environ.get(key)
        for key in (
            "SLURM_ARRAY_TASK_ID",
            "SLURM_ARRAY_TASK_COUNT",
            "SLURM_ARRAY_TASK_MIN",
            "PBS_ARRAY_INDEX",
            "PBS_ARRAY_SIZE",
            "PJM_SUBJOBID",
            "PJM_BULKNUM",
            "OMPI_COMM_WORLD_RANK",
            "OMPI_COMM_WORLD_SIZE",
        )
    }
    try:
        os.environ["SLURM_ARRAY_TASK_ID"] = "2"
        os.environ["SLURM_ARRAY_TASK_COUNT"] = "4"
        os.environ["SLURM_ARRAY_TASK_MIN"] = "0"
        slurm = detect_runtime()
        _add_check(
            checks,
            "scheduler_detect_slurm",
            slurm["shard_source"] == "slurm-array"
            and slurm["shard_id"] == 2
            and slurm["num_shards"] == 4,
            slurm["shard_source"],
        )
        for key in ("SLURM_ARRAY_TASK_ID", "SLURM_ARRAY_TASK_COUNT", "SLURM_ARRAY_TASK_MIN"):
            os.environ.pop(key, None)

        os.environ["PBS_ARRAY_INDEX"] = "3"
        os.environ["PBS_ARRAY_SIZE"] = "4"
        pbs = detect_runtime()
        _add_check(
            checks,
            "scheduler_detect_pbs",
            pbs["shard_source"] == "pbs-array" and pbs["shard_id"] == 3 and pbs["num_shards"] == 4,
            f"shard_id={pbs['shard_id']}",
        )
        os.environ.pop("PBS_ARRAY_INDEX", None)
        os.environ.pop("PBS_ARRAY_SIZE", None)

        os.environ["PJM_SUBJOBID"] = "1"
        os.environ["PJM_BULKNUM"] = "4"
        os.environ["OMPI_COMM_WORLD_RANK"] = "1"
        os.environ["OMPI_COMM_WORLD_SIZE"] = "4"
        pjm = detect_runtime()
        _add_check(
            checks,
            "scheduler_detect_pjm_ompi",
            pjm["shard_source"] == "pjm-bulk" and pjm["shard_id"] == 1 and pjm["num_shards"] == 4,
            pjm["shard_source"],
        )
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    _add_check(checks, "bridge_count", BRIDGE_COUNT == 9, f"bridge_count={BRIDGE_COUNT}")
    _add_check(
        checks,
        "history_kept",
        HISTORY_VALUE == 0.81649658 and HISTORY_STATUS == "RESOLVED_INPUT_ERROR",
        HISTORY_STATUS,
    )
    _add_check(
        checks,
        "c_bias_origin_unconfirmed",
        "unconfirmed" in C_BIAS_ORIGIN,
        C_BIAS_ORIGIN,
    )
    _add_check(
        checks,
        "lattice_cardinality",
        LATTICE_4X_CARDINALITY == 4 * (11 ** 111) and len(LATTICE_4X_CARDINALITY_STR) == 117,
        LATTICE_4X_CARDINALITY_STR[:12] + "...",
    )

    first = sample_lattice_4x_entry(DEFAULT_SEED, 0, 0)
    second = sample_lattice_4x_entry(DEFAULT_SEED, 0, 0)
    _add_check(
        checks,
        "lattice_sample_deterministic",
        first["global_index"] == second["global_index"]
        and first["base11_id"] == second["base11_id"]
        and first["epistemic_label"] == "仮説",
        first["global_index_str"],
    )
    _add_check(
        checks,
        "lattice_sample_lazy_bigint",
        0 <= first["global_index"] < LATTICE_4X_CARDINALITY
        and first["exhaustive_materialization"] is False
        and len(first["base11_id"]) == 111,
        first["materialization_mode"],
    )

    recovery_ok = all(standard_1l_limit_verified(bridge_id) for bridge_id in BRIDGE_IDS)
    _add_check(checks, "lambda0_recovery_all_bridges", recovery_ok, "λ=0 recovery")

    with tempfile.TemporaryDirectory(prefix="hpc-verify-") as tmp:
        shard_dir = Path(tmp)
        shard_payloads = []
        for shard_id in range(4):
            payload = run_shard(
                mode="all",
                shard_id=shard_id,
                num_shards=4,
                seed=DEFAULT_SEED,
                samples_per_shard=4,
                workers=1,
            )
            shard_payloads.append(payload)
            _write_json(shard_dir / f"shard_{shard_id:04d}.json", payload)
            _add_check(
                checks,
                f"shard_{shard_id}_digest",
                verify_digest(payload) and payload["all_checks_passed"],
                payload["content_sha256"],
            )
            _add_check(
                checks,
                f"shard_{shard_id}_epistemic",
                payload["epistemic_label"] == "仮説"
                and payload["physical_validity"] == "NOT_VERIFIED"
                and payload["mathematical_proof_status"] == MATHEMATICAL_PROOF_STATUS,
                payload["epistemic_label"],
            )

        replay = run_shard(
            mode="all",
            shard_id=0,
            num_shards=4,
            seed=DEFAULT_SEED,
            samples_per_shard=4,
            workers=1,
        )
        _add_check(
            checks,
            "deterministic_reproducibility",
            replay["bridge_sweep"]["results"] == shard_payloads[0]["bridge_sweep"]["results"]
            and replay["lattice_sample"]["samples"] == shard_payloads[0]["lattice_sample"]["samples"],
            replay["content_sha256"],
        )

        merged = merge_shards(shard_dir)
        _add_check(
            checks,
            "merge_complete_coverage",
            merged["coverage_complete"] is True
            and merged["shard_ids"] == [0, 1, 2, 3]
            and merged["all_checks_passed"] is True,
            merged["combined_sha256"],
        )
        _add_check(
            checks,
            "merge_digest_integrity",
            verify_digest(merged) and len(merged["combined_sha256"]) == 64,
            merged["content_sha256"],
        )

        tampered_path = shard_dir / "shard_0000.json"
        tampered = json.loads(tampered_path.read_text(encoding="utf-8"))
        tampered["passed_checks"] = int(tampered["passed_checks"]) + 1
        tampered_path.write_text(json.dumps(tampered), encoding="utf-8")
        tamper_rejected = False
        try:
            merge_shards(shard_dir)
        except ValueError:
            tamper_rejected = True
        _add_check(checks, "tamper_detection", tamper_rejected, "digest mismatch rejected")

        _write_json(shard_dir / "shard_0000.json", shard_payloads[0])
        (shard_dir / "shard_0003.json").unlink()
        missing_rejected = False
        try:
            merge_shards(shard_dir)
        except ValueError:
            missing_rejected = True
        _add_check(checks, "missing_shard_rejected", missing_rejected, "incomplete coverage")

    for relative in HPC_TEMPLATE_FILES:
        path = ROOT / relative
        present = path.is_file() and path.stat().st_size > 0
        _add_check(checks, f"template_{relative}", present, relative)

    fugaku_text = (ROOT / "hpc/fugaku_pjsub.sh").read_text(encoding="utf-8")
    _add_check(
        checks,
        "fugaku_template_not_claimed_executed",
        "has not yet" in fugaku_text and "executed on Fugaku" in fugaku_text,
        "template disclaimer",
    )

    passed = sum(1 for item in checks if item["passed"])
    report = {
        "package_id": PACKAGE_ID,
        "laboratory_version": LABORATORY_VERSION,
        "passed_checks": passed,
        "total_checks": len(checks),
        "all_checks_passed": passed == len(checks),
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
        "epistemic_label": HYPOTHESIS_LABEL,
        "hpc_execution_status": HPC_EXECUTION_STATUS,
        "external_supercomputer_executed": False,
        "fugaku_executed": False,
        "offline_compatible": True,
        "checks": checks,
        "timing_seconds": round(time.perf_counter() - started, 6),
        "note": (
            "Measured local multi-shard checks. A passing count is not a "
            "physical-validity score and is not evidence of Fugaku execution."
        ),
        **{key: value for key, value in epistemic_header().items() if key not in {"epistemic_label", "physical_validity", "mathematical_proof_status"}},
    }
    attach_digest(report)
    dumped = _canonical_json({k: v for k, v in report.items() if k != "timing_seconds"})
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in dumped:
            report["all_checks_passed"] = False
            report["checks"].append(
                {"name": "forbidden_claim_marker", "passed": False, "detail": marker}
            )
            report["total_checks"] = len(report["checks"])
            report["passed_checks"] = sum(1 for item in report["checks"] if item["passed"])
            attach_digest(report)
    return report


def _print_human(payload: Mapping[str, Any]) -> None:
    print(f"HPC Supercomputer Bridge laboratory v{LABORATORY_VERSION}")
    print("仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT")
    print(HPC_EXECUTION_STATUS)
    if "checks" in payload:
        print(
            f"verify passed_checks={payload['passed_checks']}/{payload['total_checks']} "
            f"physical_validity={payload['physical_validity']}"
        )
        return
    if "combined_sha256" in payload:
        print(
            f"merged shards={payload['num_shards']} "
            f"passed={payload['passed_checks']}/{payload['total_checks']}"
        )
        print(f"combined_sha256={payload['combined_sha256']}")
        return
    print(
        f"mode={payload['mode']} shard={payload['shard_id']}/{payload['num_shards']} "
        f"passed={payload['passed_checks']}/{payload['total_checks']}"
    )
    print(f"content_sha256={payload['content_sha256']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, default="all")
    parser.add_argument("--shard-id", type=int, default=None)
    parser.add_argument("--num-shards", type=int, default=None)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--samples-per-shard", type=int, default=DEFAULT_SAMPLES_PER_SHARD)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--output", type=str, default=None)
    parser.add_argument("--merge-shards", type=str, default=None)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--detect", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.verify:
            report = verify_local(workers=max(1, args.workers))
            if args.output:
                _write_json(Path(args.output), report)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                _print_human(report)
                for item in report["checks"]:
                    mark = "PASS" if item["passed"] else "FAIL"
                    print(f"  {mark} {item['name']}: {item['detail']}")
            return 0 if report["all_checks_passed"] else 1
        if args.merge_shards:
            merged = merge_shards(args.merge_shards)
            if args.output:
                _write_json(Path(args.output), merged)
            if args.json:
                print(json.dumps(merged, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                _print_human(merged)
            return 0 if merged["all_checks_passed"] else 1
        if args.detect:
            runtime = detect_runtime(
                shard_id=args.shard_id,
                num_shards=args.num_shards,
                workers=max(1, args.workers),
            )
            payload = {
                "laboratory_version": LABORATORY_VERSION,
                "runtime": runtime,
                "environment": environment_metadata(runtime),
                **epistemic_header(),
            }
            attach_digest(payload)
            print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
            return 0
        payload = run_shard(
            mode=args.mode,
            shard_id=args.shard_id,
            num_shards=args.num_shards,
            seed=args.seed,
            samples_per_shard=args.samples_per_shard,
            workers=max(1, args.workers),
        )
        if args.output:
            _write_json(Path(args.output), payload)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            _print_human(payload)
        return 0 if payload["all_checks_passed"] else 1
    except (TypeError, ValueError, RuntimeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
