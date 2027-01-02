#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Resource-stop, resume, and shard-range guards for sharded verification.
Verification Laboratory v4.104

This module supports the repository's own sharded numerical audits. It
records which guard condition fired, distinguishes a transient resource
stop from a genuine verification mismatch, and releases advisory file
locks even inside a persistent interpreter.

Host MemAvailable is a diagnostic observation only. A guard must not
abort a run merely because host-available memory dropped, including
during virtio balloon reclaim. Process RSS is the abort metric when a
limit is configured.

Hypothesis outputs remain 仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT.
Results are regression coverage, not a proof of physical validity,
independent replication, peer review, or an external supercomputer run.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

LABORATORY_VERSION = "4.104"
PACKAGE_VERSION = "4.104"
PACKAGE_ID = "SHARDED-RUN-GUARD-4.104"

STATUS_IN_PROGRESS = "IN_PROGRESS"
STATUS_FINALIZED = "FINALIZED"
STATUS_VERIFICATION_FAILED = "VERIFICATION_FAILED"
STATUS_RESOURCE_STOPPED = "RESOURCE_STOPPED"

STOP_NONE = "NONE"
STOP_PROCESS_RSS = "PROCESS_RSS_LIMIT"
STOP_INJECTED = "INJECTED_RESOURCE_GUARD"

DEFAULT_MAX_RESOURCE_RETRIES = 2
RESUME_ALLOWED_STATUSES = frozenset({STATUS_IN_PROGRESS, STATUS_RESOURCE_STOPPED})
RESUME_REJECTED_STATUSES = frozenset({STATUS_FINALIZED, STATUS_VERIFICATION_FAILED})

try:
    import fcntl
except ImportError:  # pragma: no cover - non-POSIX interpreters
    fcntl = None  # type: ignore[assignment]


class ResourceStop(RuntimeError):
    """Transient resource-guard stop. Safe to retry within a bound."""

    def __init__(self, condition: str, detail: str):
        super().__init__(f"{condition}: {detail}")
        self.condition = condition
        self.detail = detail
        self.retryable = True
        self.status = STATUS_RESOURCE_STOPPED


class VerificationMismatch(RuntimeError):
    """Genuine invariant mismatch. Must never be retried away."""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.condition = "VERIFICATION_MISMATCH"
        self.detail = detail
        self.retryable = False
        self.status = STATUS_VERIFICATION_FAILED


class ResumeRejected(ValueError):
    """Resume refused because the ledger is finalized or already failed."""


def process_rss_bytes() -> int | None:
    """Return current process RSS in bytes when the host exposes it."""
    status_path = Path("/proc/self/status")
    if status_path.is_file():
        for line in status_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    return int(parts[1]) * 1024
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except (ImportError, OSError, ValueError):
        return None
    # Linux reports kilobytes; some BSD hosts report bytes.
    if usage > 10**9:
        return int(usage)
    return int(usage) * 1024


def host_mem_available_bytes() -> int | None:
    """Return host MemAvailable when present. Diagnostic only."""
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    for line in meminfo.read_text(encoding="utf-8").splitlines():
        if line.startswith("MemAvailable:"):
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                return int(parts[1]) * 1024
    return None


def evaluate_resource_guard(
    rss_limit_bytes: int | None = None,
    injected_guard: Callable[[], Mapping[str, Any] | bool | None] | None = None,
) -> dict[str, Any]:
    """Evaluate the process-RSS guard.

    MemAvailable is recorded and never used as an abort threshold.
    """
    rss = process_rss_bytes()
    available = host_mem_available_bytes()
    observation = {
        "process_rss_bytes": rss,
        "host_mem_available_bytes": available,
        "mem_available_is_abort_condition": False,
        "abort_metric": "process_rss_bytes",
        "rss_limit_bytes": rss_limit_bytes,
        "fired": False,
        "condition": STOP_NONE,
        "detail": "guard idle",
        "retryable": False,
    }
    if injected_guard is not None:
        injected = injected_guard()
        if injected is True:
            observation.update(
                {
                    "fired": True,
                    "condition": STOP_INJECTED,
                    "detail": "injected resource guard fired",
                    "retryable": True,
                }
            )
            return observation
        if isinstance(injected, Mapping) and injected.get("fired"):
            observation.update(
                {
                    "fired": True,
                    "condition": str(injected.get("condition") or STOP_INJECTED),
                    "detail": str(injected.get("detail") or "injected resource guard fired"),
                    "retryable": True,
                }
            )
            return observation
    if rss_limit_bytes is not None:
        if isinstance(rss_limit_bytes, bool) or not isinstance(rss_limit_bytes, int) or rss_limit_bytes <= 0:
            raise ValueError("rss_limit_bytes must be a positive integer when provided")
        if rss is not None and rss > rss_limit_bytes:
            observation.update(
                {
                    "fired": True,
                    "condition": STOP_PROCESS_RSS,
                    "detail": f"process_rss_bytes={rss} limit={rss_limit_bytes}",
                    "retryable": True,
                }
            )
    return observation


def validate_contiguous_unique_ranges(
    ranges: Sequence[Mapping[str, Any] | tuple[int, int, int]],
    *,
    expected_start: int = 0,
    expected_end: int | None = None,
) -> dict[str, Any]:
    """Require contiguous unique [start, end) ranges covering the span."""
    normalized: list[tuple[int, int, int]] = []
    for index, item in enumerate(ranges):
        if isinstance(item, Mapping):
            shard_index = int(item["shard_index"])
            start_idx = int(item["start_idx"])
            end_idx = int(item["end_idx"])
        else:
            shard_index, start_idx, end_idx = (int(item[0]), int(item[1]), int(item[2]))
        if shard_index != index:
            raise ValueError(f"shard_index must be contiguous unique; got {shard_index} at position {index}")
        if end_idx < start_idx:
            raise ValueError("shard end_idx must be >= start_idx")
        normalized.append((shard_index, start_idx, end_idx))

    if not normalized:
        raise ValueError("shard plan must contain at least one range")
    if normalized[0][1] != expected_start:
        raise ValueError(f"first shard must start at {expected_start}")

    seen_starts: set[int] = set()
    cursor = expected_start
    for shard_index, start_idx, end_idx in normalized:
        if start_idx in seen_starts:
            raise ValueError(f"duplicate shard start_idx {start_idx}")
        seen_starts.add(start_idx)
        if start_idx != cursor:
            raise ValueError(
                f"shard ranges must be contiguous unique; expected start {cursor}, got {start_idx}"
            )
        cursor = end_idx
    if expected_end is not None and cursor != expected_end:
        raise ValueError(f"shard plan must end at {expected_end}, got {cursor}")
    return {
        "shard_count": len(normalized),
        "start_idx": expected_start,
        "end_idx": cursor,
        "contiguous_unique": True,
        "case_count": cursor - expected_start,
    }


def infer_checkpoint_status(payload: Mapping[str, Any], planned_shards: int) -> str:
    """Infer ledger status, including older checkpoints without a status field."""
    explicit = payload.get("status")
    if isinstance(explicit, str) and explicit:
        return explicit
    completed = list(payload.get("completed_shards") or [])
    if payload.get("verification_failed"):
        return STATUS_VERIFICATION_FAILED
    if payload.get("resource_stopped"):
        return STATUS_RESOURCE_STOPPED
    if len(completed) >= planned_shards:
        for item in completed:
            start_idx = int(item["start_idx"])
            end_idx = int(item["end_idx"])
            if int(item.get("cases_passed", end_idx - start_idx)) != (end_idx - start_idx):
                return STATUS_VERIFICATION_FAILED
        return STATUS_FINALIZED
    return STATUS_IN_PROGRESS


def assert_resume_allowed(payload: Mapping[str, Any], planned_shards: int) -> str:
    status = infer_checkpoint_status(payload, planned_shards)
    if status in RESUME_REJECTED_STATUSES:
        raise ResumeRejected(f"resume rejected for checkpoint status {status}")
    if status not in RESUME_ALLOWED_STATUSES:
        raise ResumeRejected(f"resume rejected for unrecognized checkpoint status {status}")
    return status


class CheckpointFileLock:
    """Advisory exclusive lock that is always released, including on error."""

    def __init__(self, checkpoint_path: Path | str):
        self.checkpoint_path = Path(checkpoint_path)
        self.lock_path = self.checkpoint_path.with_name(self.checkpoint_path.name + ".lock")
        self._fd: int | None = None
        self._held = False

    def acquire(self) -> "CheckpointFileLock":
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.lock_path), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            if fcntl is not None:
                fcntl.flock(fd, fcntl.LOCK_EX)
            self._fd = fd
            self._held = True
            os.ftruncate(fd, 0)
            os.write(fd, f"{os.getpid()} {time.time():.6f}\n".encode("utf-8"))
            return self
        except Exception:
            os.close(fd)
            raise

    def release(self) -> None:
        fd = self._fd
        self._fd = None
        held = self._held
        self._held = False
        if fd is None:
            return
        try:
            if held and fcntl is not None:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def __enter__(self) -> "CheckpointFileLock":
        return self.acquire()

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()

    @property
    def held(self) -> bool:
        return self._held
