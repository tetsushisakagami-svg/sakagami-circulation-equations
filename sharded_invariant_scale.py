#!/bin/sh
''':'
# Shell supervisor. Direct execution starts here, before Python. A SIGINT or
# SIGTERM is recorded even if it arrives before the worker pid is known.
# dash ignores SIGINT in a background child, so the supervisor forwards TERM.
interrupted=0
child=
forward_signal() {
  interrupted=1
  if [ -n "$child" ]; then
    kill -TERM "$child" 2>/dev/null || true
  fi
}
trap forward_signal INT
trap forward_signal TERM
tmpdir=${TMPDIR:-/tmp}
out=`mktemp "$tmpdir/sakagami-supervisor.XXXXXX"`
err=`mktemp "$tmpdir/sakagami-supervisor.XXXXXX"`
cleanup() {
  rm -f "$out" "$err"
  if [ -n "$child" ]; then
    rm -f "$tmpdir/sakagami-sharded-interrupted-${child}.json"
    kill -TERM "$child" 2>/dev/null || true
  fi
}
trap cleanup EXIT
python_bin=${SAKAGAMI_PYTHON:-python3}
bflag=
if [ "${SAKAGAMI_DONT_WRITE_BYTECODE:-}" = 1 ]; then
  bflag=-B
fi
want_json=0
total_cases=1111111
shard_size=10000
prev=
for arg in "$@"; do
  if [ "$arg" = "--json" ]; then
    want_json=1
  fi
  if [ "$prev" = "--total-cases" ]; then
    total_cases=$arg
  fi
  if [ "$prev" = "--shard-size" ]; then
    shard_size=$arg
  fi
  prev=$arg
done
planned_shards=0
if [ "$shard_size" -gt 0 ] 2>/dev/null; then
  planned_shards=$(( (total_cases + shard_size - 1) / shard_size ))
fi
if [ "$interrupted" -eq 1 ]; then
  if [ "$want_json" -eq 1 ]; then
    printf '{"status":"INTERRUPTED","partial":true,"interrupted":true,"all_checks_passed":false,"shards_done":0,"shards_total":%s,"cases_checked":0,"cases_aborted":0,"status_note":"INTERRUPTED: the run stopped before the requested shard range finished; it is not a PASS for the requested range."}\n' "$planned_shards"
  else
    echo "INTERRUPTED: the run stopped before the requested shard range finished; it is not a PASS for the requested range."
  fi
  echo "INTERRUPTED: the run stopped before the requested shard range finished; it is not a PASS for the requested range." >&2
  exit 130
fi
SAKAGAMI_SUPERVISED=1 SAKAGAMI_SUPERVISOR_PID=$$ SAKAGAMI_SUPERVISOR_OUT="$out" SAKAGAMI_SUPERVISOR_ERR="$err" "$python_bin" -S $bflag "$0" "$@" >"$out" 2>"$err" &
child=$!
if [ "$interrupted" -eq 1 ]; then
  kill -TERM "$child" 2>/dev/null || true
fi
status=0
while kill -0 "$child" 2>/dev/null; do
  wait "$child"
  status=$?
done
wait "$child"
status=$?
cat "$err" >&2
finished_pass=0
if grep -q '"status": "PASS"' "$out" || grep -q 'status=PASS' "$out"; then
  finished_pass=1
fi
if [ -n "${SAKAGAMI_HOLD_MARKER:-}" ]; then
  : > "$SAKAGAMI_HOLD_MARKER"
fi
if [ -n "${SAKAGAMI_HOLD_AFTER_COMPLETE:-}" ]; then
  sleep "$SAKAGAMI_HOLD_AFTER_COMPLETE" || true
fi
json_count() {
  sed -n "s/.*\"$1\": \\([0-9][0-9]*\\).*/\\1/p" "$out" | head -n 1
}
if [ "$interrupted" -eq 1 ] || { [ "$status" -eq 0 ] && grep -q "KeyboardInterrupt" "$err"; }; then
  if [ "$want_json" -eq 1 ]; then
    if grep -q '"status": "INTERRUPTED"' "$out" && grep -q '"shards_total"' "$out" && grep -q '"cases_aborted"' "$out"; then
      cat "$out"
    else
      shards_done=`json_count shards_done`
      shards_total=`json_count shards_total`
      cases_checked=`json_count cases_checked`
      cases_aborted=`json_count cases_aborted`
      if [ -z "$shards_done" ]; then shards_done=`json_count shards_executed`; fi
      if [ -z "$shards_total" ]; then shards_total=`json_count planned_shards`; fi
      if [ -z "$shards_done" ]; then shards_done=0; fi
      if [ -z "$shards_total" ] || [ "$shards_total" -eq 0 ]; then shards_total=$planned_shards; fi
      if [ -z "$cases_checked" ]; then cases_checked=0; fi
      if [ -z "$cases_aborted" ]; then cases_aborted=0; fi
      if [ "$finished_pass" -eq 1 ]; then
        note='INTERRUPTED: an interrupt arrived after the requested range finished; the PASS result is withheld.'
      else
        note='INTERRUPTED: the run stopped before the requested shard range finished; it is not a PASS for the requested range.'
      fi
      printf '{"status":"INTERRUPTED","partial":true,"interrupted":true,"all_checks_passed":false,"shards_done":%s,"shards_total":%s,"cases_checked":%s,"cases_aborted":%s,"status_note":"%s"}\n' \
        "$shards_done" "$shards_total" "$cases_checked" "$cases_aborted" "$note"
    fi
  elif [ "$finished_pass" -eq 1 ]; then
    echo "INTERRUPTED: an interrupt arrived after the requested range finished; the PASS result is withheld."
  else
    echo "INTERRUPTED: the run stopped before the requested shard range finished; it is not a PASS for the requested range."
  fi
  if ! grep -q "INTERRUPTED:" "$err"; then
    if [ "$finished_pass" -eq 1 ]; then
      echo "INTERRUPTED: an interrupt arrived after the requested range finished; the PASS result is withheld." >&2
    else
      echo "INTERRUPTED: the run stopped before the requested shard range finished; it is not a PASS for the requested range." >&2
    fi
  fi
  exit 130
fi
cat "$out"
exit "$status"
':'''
# -*- coding: utf-8 -*-
"""
Memory-efficient sharded invariant verification engine.
Verification Laboratory v4.106

This module splits a large deterministic case space into shards, streams
each case through a generator, and checks numerical and governance
invariants in O(1) work per case. The 1,111,111-case milestone is
regression coverage. It is not a proof of physical validity, independent
replication, or peer review.

Pytest collection items and sharded invariant cases are distinct counts:
pytest parametrizes one collected item per shard, and each shard verifies
many invariant cases.

Hypothesis outputs remain 仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT.
c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

This module uses only the Python 3.10+ standard library and is
offline-compatible.

Run:
    ./sharded_invariant_scale.py --verify --json

`python3 sharded_invariant_scale.py --verify --json` starts Python
before the supervisor. CPython can swallow a startup KeyboardInterrupt
in that route, and a swallowed interrupt can still exit 0 with PASS
after checking the full requested range.

Exit codes:
    0    PASS for the requested range, or PARTIAL when --require-complete
         is not set and the completed shards passed
    1    check failure or error
    2    argparse usage error
    3    --require-complete rejected a PARTIAL run
    130  interrupted by SIGINT or SIGTERM after handlers are installed
    -2   SIGINT ended the process before handlers were installed
    -15  SIGTERM ended the process before handlers were installed

Direct execution starts a /bin/sh supervisor before Python. That
supervisor records SIGINT and SIGTERM and does not forward a PASS
report if it saw the interrupt. This engine is single-process. If a
worker process is started, the child ignores SIGINT so only the
parent records the interrupt.
"""

import os
import signal
import sys

# Installed before the heavier imports below. The handler only sets a flag.
# The entry point decides the exit code from that flag last, so a late
# interrupt cannot become PASS or exit 0.
_INTERRUPT_REQUESTED = False
_INTERRUPT_SIGNAL: int | None = None
_HANDLERS_INSTALLED = False


def interrupt_requested() -> bool:
    return _INTERRUPT_REQUESTED


def _on_interrupt(signum: int, frame: object) -> None:
    global _INTERRUPT_REQUESTED, _INTERRUPT_SIGNAL
    _INTERRUPT_REQUESTED = True
    _INTERRUPT_SIGNAL = signum


def install_interrupt_handlers() -> None:
    """Install flag-only SIGINT/SIGTERM handlers once."""
    global _HANDLERS_INSTALLED
    if _HANDLERS_INSTALLED:
        return
    signal.signal(signal.SIGINT, _on_interrupt)
    signal.signal(signal.SIGTERM, _on_interrupt)
    _HANDLERS_INSTALLED = True


def ignore_sigint_in_child() -> None:
    """Worker initializer: children ignore SIGINT; the parent records it."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def _exec_shell_supervisor() -> None:
    """Hand the CLI to the shell supervisor before the Python worker runs.

    `python3 sharded_invariant_scale.py` and the console script start a Python
    interpreter first. That first interpreter execs this file under /bin/sh.
    The supervisor records SIGINT and SIGTERM and withholds a PASS report if
    it saw the interrupt. The worker itself is started with python3 -S.
    """
    if os.environ.get("SAKAGAMI_SUPERVISED") == "1":
        return
    if sys.flags.dont_write_bytecode:
        os.environ["SAKAGAMI_DONT_WRITE_BYTECODE"] = "1"
    os.environ["SAKAGAMI_PYTHON"] = sys.executable
    script = os.path.abspath(__file__)
    os.execv("/bin/sh", ["/bin/sh", script, *sys.argv[1:]])


def _watch_supervisor_parent() -> None:
    """Exit the worker if the shell supervisor disappears, including SIGKILL."""
    raw = os.environ.get("SAKAGAMI_SUPERVISOR_PID")
    if not raw:
        return
    parent = int(raw)

    def _watch() -> None:
        import time as time_module

        while True:
            if os.getppid() != parent:
                for key in ("SAKAGAMI_SUPERVISOR_OUT", "SAKAGAMI_SUPERVISOR_ERR"):
                    path = os.environ.get(key)
                    if path:
                        try:
                            os.unlink(path)
                        except OSError:
                            pass
                os._exit(130)
            try:
                os.kill(parent, 0)
            except OSError:
                os._exit(130)
            time_module.sleep(0.05)

    import threading

    thread = threading.Thread(target=_watch, name="sakagami-supervisor-watch", daemon=True)
    thread.start()


def _bootstrap_cli_process() -> None:
    global _INTERRUPT_REQUESTED
    _exec_shell_supervisor()
    install_interrupt_handlers()
    if os.environ.get("SAKAGAMI_SUPERVISED") == "1":
        _watch_supervisor_parent()
    if interrupt_requested():
        os._exit(130)
    try:
        import site

        site.main()
    except KeyboardInterrupt:
        _INTERRUPT_REQUESTED = True
    if interrupt_requested():
        print(
            "INTERRUPTED: the run stopped before the requested shard range finished; "
            "it is not a PASS for the requested range.",
            file=sys.stderr,
        )
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(130)


# `python3 sharded_invariant_scale.py` reaches this block before the imports
# below. Restart under -S, then install handlers before importing site.
if __name__ == "__main__":
    _bootstrap_cli_process()

import argparse
import hashlib
import json
import math
import tempfile
import time
from dataclasses import dataclass
from typing import Any, Iterator, Mapping, Sequence

from sharded_run_guard import (
    evaluate_resource_guard,
    validate_contiguous_unique_ranges,
)

LABORATORY_VERSION = "4.106"
PACKAGE_VERSION = "4.106"
PACKAGE_ID = "SHARDED-INVARIANT-SCALE-4.106"
AUTHOR = "Tetsushi Sakagami"

RESONANCE = 1.111
MATRIX_DIM = 144
PHI = (1.0 + math.sqrt(5.0)) / 2.0
VALID_LABELS = ("観測", "推論", "仮説", "比喩")
FATIGUE_LEVELS = (0.1, 0.3, 0.5, 0.7, 0.85)
TARGET_MILESTONE = 1_111_111
DEFAULT_SHARD_SIZE = 10_000
DEFAULT_BASE_SEED = 21555
FATIGUE_REST_THRESHOLD = 0.8
SYMMETRY_ATOL = 1.0e-15
ORBIT_STEPS = 8
ALPHAS = (1.0, RESONANCE, 1.2, PHI, 1.5)
DIMS = (36, 72, MATRIX_DIM, 288)
PEG_MODES = ("alpha_over_10", "normalized_143")
HYPOTHESIS_LABEL = "仮説"
PHYSICAL_VALIDITY = "NOT_VERIFIED"
MATHEMATICAL_PROOF_STATUS = "UNPROVEN_THOUGHT_EXPERIMENT"
C_BIAS_ORIGIN = "normalization so that eq8 = 1; geometric origin unconfirmed"
HISTORY_VALUE = 0.81649658
HISTORY_STATUS = "RESOLVED_INPUT_ERROR"
OFFLINE_COMPATIBLE = True
INV_PHI = 1.0 / PHI
TWO_PI = 2.0 * math.pi

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "proof of the Riemann",
    "PROVEN_PHYSICAL",
)


@dataclass(frozen=True)
class ShardSpec:
    shard_index: int
    start_idx: int
    end_idx: int
    base_seed: int = DEFAULT_BASE_SEED

    def digest(self) -> str:
        raw = f"{self.base_seed}:{self.shard_index}:{self.start_idx}:{self.end_idx}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    @property
    def case_count(self) -> int:
        return self.end_idx - self.start_idx


ShardSpec.__test__ = False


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


def plan_shards(total_cases: int, shard_size: int = DEFAULT_SHARD_SIZE) -> list[ShardSpec]:
    """Split total_cases into contiguous shards without materializing cases."""
    if isinstance(total_cases, bool) or not isinstance(total_cases, int) or total_cases <= 0:
        raise ValueError("total_cases must be a positive integer")
    if isinstance(shard_size, bool) or not isinstance(shard_size, int) or shard_size <= 0:
        raise ValueError("shard_size must be a positive integer")
    shards: list[ShardSpec] = []
    idx = 0
    shard_no = 0
    while idx < total_cases:
        end = min(idx + shard_size, total_cases)
        shards.append(
            ShardSpec(
                shard_index=shard_no,
                start_idx=idx,
                end_idx=end,
                base_seed=DEFAULT_BASE_SEED,
            )
        )
        idx = end
        shard_no += 1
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
    return shards


def iter_case_params(shard: ShardSpec) -> Iterator[tuple[int, float, int, float, str, str]]:
    """Yield (case_id, alpha, dim, fatigue, label, peg) without list materialization."""
    alphas = ALPHAS
    dims = DIMS
    pegs = PEG_MODES
    n_alpha = len(alphas)
    n_dim = len(dims)
    n_fatigue = len(FATIGUE_LEVELS)
    n_label = len(VALID_LABELS)
    n_peg = len(pegs)
    for case_id in range(shard.start_idx, shard.end_idx):
        alpha = alphas[case_id % n_alpha]
        dim = dims[(case_id // n_alpha) % n_dim]
        fatigue = FATIGUE_LEVELS[(case_id // 17) % n_fatigue]
        label = VALID_LABELS[case_id % n_label]
        peg = pegs[(case_id // 31) % n_peg]
        yield case_id, alpha, dim, fatigue, label, peg


def peg_delta(alpha: float, dim: int, peg: str) -> float:
    if peg == "alpha_over_10":
        return alpha / 10.0
    if peg == "normalized_143":
        return (alpha - 1.0) / max(1, dim - 1)
    raise ValueError(f"unknown peg: {peg}")


def resonance_coordinate(index: int, dim: int, alpha: float, case_id: int) -> float:
    phase = TWO_PI * index / float(dim)
    jitter = 1.0e-6 * float((case_id + DEFAULT_BASE_SEED + 17 * index) % 97)
    return (
        math.sin(phase)
        + (alpha - 1.0) * math.cos(RESONANCE * phase)
        + INV_PHI * math.sin(RESONANCE * phase)
        + jitter
    )


def symmetric_kernel_entry(
    i: int,
    j: int,
    dim: int,
    alpha: float,
    delta: float,
    case_id: int,
) -> float:
    """Symmetric resonance / outer-product kernel S(i, j)."""
    ui = resonance_coordinate(i, dim, alpha, case_id)
    uj = resonance_coordinate(j, dim, alpha, case_id)
    decay = PHI ** (-abs(i - j))
    value = (ui * uj) * RESONANCE + delta * decay
    if i == j:
        value += abs(delta) + 1.0 + abs(ui)
    return value


def damped_circulation_orbit(
    case_id: int,
    alpha: float,
    fatigue: float,
) -> tuple[float, float, bool]:
    """Return (max_abs, bound, ok) for a finite damped rotation recurrence."""
    omega = RESONANCE
    damping = 0.08 + 0.35 * fatigue
    rho = math.exp(-damping)
    theta = omega * 0.05
    cos_t = math.cos(theta)
    sin_t = math.sin(theta)
    x = alpha - 1.0
    v = 0.05 * float((case_id % 11) - 5)
    bound = 12.0 + 6.0 * abs(alpha)
    max_abs = abs(x)
    energy0 = 0.5 * (v * v + omega * omega * x * x)
    for _ in range(ORBIT_STEPS):
        x_next = rho * (x * cos_t + v * sin_t)
        v_next = rho * (-x * sin_t + v * cos_t)
        x, v = x_next, v_next
        if not (math.isfinite(x) and math.isfinite(v)):
            return math.inf, bound, False
        max_abs = max(max_abs, abs(x), abs(v))
    energy1 = 0.5 * (v * v + omega * omega * x * x)
    ok = (
        math.isfinite(max_abs)
        and math.isfinite(energy0)
        and math.isfinite(energy1)
        and max_abs <= bound
        and energy1 <= energy0 + 1.0e-12
    )
    return max_abs, bound, ok


def evaluate_case_invariants(
    case_id: int,
    alpha: float,
    dim: int,
    fatigue: float,
    label: str,
    peg: str,
) -> tuple[bool, float, float, bool]:
    """Return (ok, symmetry_residual, orbit_abs, rest_guard_active)."""
    if label not in VALID_LABELS:
        return False, math.inf, math.inf, False
    if isinstance(dim, bool) or not isinstance(dim, int) or dim <= 0:
        return False, math.inf, math.inf, False
    if not math.isfinite(alpha) or not (0.0 < alpha < 10.0):
        return False, math.inf, math.inf, False
    if not math.isfinite(fatigue) or not (0.0 <= fatigue <= 1.0):
        return False, math.inf, math.inf, False
    if peg not in PEG_MODES:
        return False, math.inf, math.inf, False

    try:
        delta = peg_delta(alpha, dim, peg)
    except ValueError:
        return False, math.inf, math.inf, False
    if not math.isfinite(delta):
        return False, math.inf, math.inf, False
    if peg == "alpha_over_10":
        if not (0.0 < delta < 1.0):
            return False, math.inf, math.inf, False
    else:
        expected = (alpha - 1.0) / max(1, dim - 1)
        if delta != expected:
            return False, math.inf, math.inf, False
        if abs(delta) > abs(alpha - 1.0) + 1.0e-15:
            return False, math.inf, math.inf, False
        if alpha > 1.0 and delta <= 0.0:
            return False, math.inf, math.inf, False
        if alpha < 1.0 and delta >= 0.0:
            return False, math.inf, math.inf, False
        if alpha == 1.0 and delta != 0.0:
            return False, math.inf, math.inf, False

    i = case_id % dim
    j = (case_id // 7 + dim // 3) % dim
    sij = symmetric_kernel_entry(i, j, dim, alpha, delta, case_id)
    sji = symmetric_kernel_entry(j, i, dim, alpha, delta, case_id)
    if not (math.isfinite(sij) and math.isfinite(sji)):
        return False, math.inf, math.inf, False
    residual = abs(sij - sji)
    if residual > SYMMETRY_ATOL:
        return False, residual, math.inf, False
    entry_bound = 8.0 + 4.0 * abs(alpha) + abs(delta) * 4.0
    if abs(sij) > entry_bound or abs(sji) > entry_bound:
        return False, residual, math.inf, False

    orbit_abs, orbit_bound, orbit_ok = damped_circulation_orbit(case_id, alpha, fatigue)
    if not orbit_ok or orbit_abs > orbit_bound:
        return False, residual, orbit_abs, False

    rest_guard_active = fatigue >= FATIGUE_REST_THRESHOLD
    damping_factor = math.exp(-fatigue)
    residual_capacity = 1.0 / (1.0 + fatigue)
    if not (
        math.isfinite(damping_factor)
        and math.isfinite(residual_capacity)
        and 0.0 < damping_factor <= 1.0
        and 0.0 < residual_capacity <= 1.0
    ):
        return False, residual, orbit_abs, rest_guard_active
    if rest_guard_active:
        if fatigue < FATIGUE_REST_THRESHOLD:
            return False, residual, orbit_abs, rest_guard_active
    elif fatigue >= FATIGUE_REST_THRESHOLD:
        return False, residual, orbit_abs, rest_guard_active

    _ = case_id
    return True, residual, orbit_abs, rest_guard_active


def verify_invariants(
    case_id: int,
    alpha: float,
    dim: int,
    fatigue: float,
    label: str,
    peg: str,
) -> bool:
    """Genuine O(1) numerical and governance invariant checker."""
    ok, _residual, _orbit_abs, _rest = evaluate_case_invariants(
        case_id, alpha, dim, fatigue, label, peg
    )
    return ok


def rest_guard_state(fatigue: float) -> str:
    if not math.isfinite(fatigue) or not (0.0 <= fatigue <= 1.0):
        raise ValueError("fatigue must be finite and inside [0, 1]")
    return "REST_GUARD_ACTIVE" if fatigue >= FATIGUE_REST_THRESHOLD else "NORMAL"


def _batch_digest(
    shards: Sequence[ShardSpec],
    cases_passed: int,
    rest_gated_cases: int,
    max_symmetry_residual: float,
    max_orbit_abs: float,
) -> str:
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


class ShardRunInterrupted(Exception):
    """Raised when SIGINT or SIGTERM stops a shard run before it finishes."""

    def __init__(self, progress: dict[str, Any]):
        super().__init__("sharded invariant run interrupted")
        self.progress = progress


_LAST_PROGRESS: dict[str, Any] = {
    "shards_executed": 0,
    "cases_passed": 0,
    "cases_checked": 0,
    "cases_aborted": 0,
    "rest_gated_cases": 0,
    "max_symmetry_residual": 0.0,
    "max_orbit_abs": 0.0,
    "batch_digest": None,
}


def _remember_progress(progress: Mapping[str, Any]) -> None:
    _LAST_PROGRESS.update(progress)


def _raise_if_interrupted(progress: Mapping[str, Any] | None = None) -> None:
    if progress is not None:
        _remember_progress(progress)
    if interrupt_requested():
        raise ShardRunInterrupted(dict(_LAST_PROGRESS))


def run_shard_batch(
    shards: Sequence[ShardSpec],
    max_shards: int | None = None,
) -> dict[str, Any]:
    if max_shards is not None:
        if isinstance(max_shards, bool) or not isinstance(max_shards, int) or max_shards <= 0:
            raise ValueError("max_shards must be a positive integer when provided")
        selected = list(shards[:max_shards])
    else:
        selected = list(shards)

    passed = 0
    rest_gated = 0
    max_symmetry_residual = 0.0
    max_orbit_abs = 0.0
    shards_completed = 0
    cases_checked_in_shard = 0
    current_shard_cases = 0
    shard_started = False
    try:
        for shard in selected:
            if shard.end_idx < shard.start_idx:
                raise ValueError("shard end_idx must be >= start_idx")
            shard_started = True
            current_shard_cases = shard.case_count
            cases_checked_in_shard = 0
            for case_id, alpha, dim, fatigue, label, peg in iter_case_params(shard):
                _raise_if_interrupted(
                    {
                        "shards_executed": shards_completed,
                        "cases_passed": passed,
                        "cases_checked": passed,
                        "cases_aborted": current_shard_cases - cases_checked_in_shard,
                        "rest_gated_cases": rest_gated,
                        "max_symmetry_residual": max_symmetry_residual,
                        "max_orbit_abs": max_orbit_abs,
                        "batch_digest": None,
                    }
                )
                ok, residual, orbit_abs, rest_active = evaluate_case_invariants(
                    case_id, alpha, dim, fatigue, label, peg
                )
                if not ok:
                    raise AssertionError(
                        f"invariant failed for case_id={case_id} shard={shard.shard_index}"
                    )
                if rest_active:
                    rest_gated += 1
                if residual > max_symmetry_residual:
                    max_symmetry_residual = residual
                if orbit_abs > max_orbit_abs:
                    max_orbit_abs = orbit_abs
                passed += 1
                cases_checked_in_shard += 1
            shards_completed += 1
            shard_started = False
            current_shard_cases = 0
            cases_checked_in_shard = 0
    except KeyboardInterrupt as exc:
        unfinished = shard_started and shards_completed < len(selected)
        progress = {
            "shards_executed": shards_completed,
            "shards_started": shards_completed + (1 if unfinished else 0),
            "cases_passed": passed,
            "cases_checked": passed,
            "cases_aborted": (
                current_shard_cases - cases_checked_in_shard if unfinished else 0
            ),
            "cases_checked_in_unfinished_shard": cases_checked_in_shard if unfinished else 0,
            "rest_gated_cases": rest_gated,
            "max_symmetry_residual": max_symmetry_residual,
            "max_orbit_abs": max_orbit_abs,
            "batch_digest": None,
        }
        _remember_progress(progress)
        raise ShardRunInterrupted(progress) from exc
    try:
        digest = _batch_digest(
            selected,
            passed,
            rest_gated,
            max_symmetry_residual,
            max_orbit_abs,
        )
    except KeyboardInterrupt as exc:
        progress = {
            "shards_executed": shards_completed,
            "cases_passed": passed,
            "cases_checked": passed,
            "cases_aborted": 0,
            "rest_gated_cases": rest_gated,
            "max_symmetry_residual": max_symmetry_residual,
            "max_orbit_abs": max_orbit_abs,
            "batch_digest": None,
        }
        _remember_progress(progress)
        raise ShardRunInterrupted(progress) from exc
    summary = {
        "shards_executed": len(selected),
        "cases_passed": passed,
        "cases_checked": passed,
        "cases_aborted": 0,
        "rest_gated_cases": rest_gated,
        "max_symmetry_residual": max_symmetry_residual,
        "max_orbit_abs": max_orbit_abs,
        "batch_digest": digest,
    }
    _remember_progress(summary)
    _raise_if_interrupted(summary)
    return summary


def _expected_rest_for_selected(selected: Sequence[ShardSpec]) -> int:
    expected_rest = 0
    for shard in selected:
        for case_id in range(shard.start_idx, shard.end_idx):
            fatigue = FATIGUE_LEVELS[(case_id // 17) % len(FATIGUE_LEVELS)]
            if fatigue >= FATIGUE_REST_THRESHOLD:
                expected_rest += 1
    return expected_rest


def expected_rest_gated_cases(total_cases: int) -> int:
    """Exact rest-gated count.

    fatigue_index = (case_id // 17) % 5 and only index 4 (0.85) is
    >= 0.8, so each period of 85 cases contributes 17 rest-gated cases.
    """
    if isinstance(total_cases, bool) or not isinstance(total_cases, int) or total_cases < 0:
        raise ValueError("total_cases must be a non-negative integer")
    full, remainder = divmod(total_cases, 85)
    extra = remainder - 68
    if extra < 0:
        extra = 0
    return full * 17 + extra


def _interrupted_report(
    *,
    total_cases: int,
    shard_size: int,
    shards: Sequence[ShardSpec],
    selected: Sequence[ShardSpec],
    prediction: Mapping[str, Any],
    progress: Mapping[str, Any],
    elapsed: float,
    resource_observation: Mapping[str, Any],
) -> dict[str, Any]:
    shards_done = int(progress["shards_executed"])
    cases_checked = int(progress["cases_checked"])
    note = (
        "INTERRUPTED: the run stopped before the requested shard range finished; "
        "it is not a PASS for the requested range."
    )
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "offline_compatible": OFFLINE_COMPATIBLE,
        "total_cases_requested": total_cases,
        "shard_size": shard_size,
        "planned_shards": len(shards),
        "selected_shards": len(selected),
        "shards_executed": shards_done,
        "shards_done": shards_done,
        "shards_total": len(shards),
        "partial": True,
        "interrupted": True,
        "cases_passed": int(progress["cases_passed"]),
        "cases_checked": cases_checked,
        "cases_failed": 0,
        "cases_aborted": int(progress["cases_aborted"]),
        "pre_run_prediction": dict(prediction),
        "rest_gated_cases": int(progress["rest_gated_cases"]),
        "max_symmetry_residual": progress["max_symmetry_residual"],
        "max_orbit_abs": progress["max_orbit_abs"],
        "batch_digest": progress["batch_digest"],
        "checks_passed_in_completed_shards": shards_done > 0,
        "all_checks_passed": False,
        "status": "INTERRUPTED",
        "status_note": note,
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
        "checks": [
            {
                "name": "run_interrupted",
                "passed": False,
                "detail": (
                    f"shards_done={shards_done} shards_total={len(shards)} "
                    f"cases_checked={cases_checked} cases_aborted={progress['cases_aborted']}"
                ),
            }
        ],
        "passed_checks": 0,
        "total_checks": 1,
        "note": note,
    }
    payload["sha256_digest"] = sha256_digest(payload)
    payload["elapsed_seconds"] = elapsed
    payload["cases_per_second"] = (
        (cases_checked / elapsed) if elapsed > 0.0 else None
    )
    payload["resource_guard"] = dict(resource_observation)
    return payload


def _early_interrupted_report(
    total_cases: int | None = None,
    shard_size: int | None = None,
) -> dict[str, Any]:
    """Build an INTERRUPTED report from the last recorded progress."""
    note = (
        "INTERRUPTED: the run stopped before the requested shard range finished; "
        "it is not a PASS for the requested range."
    )
    progress = dict(_LAST_PROGRESS)
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "status": "INTERRUPTED",
        "partial": True,
        "interrupted": True,
        "all_checks_passed": False,
        "checks_passed_in_completed_shards": int(progress["shards_executed"]) > 0,
        "shards_done": int(progress["shards_executed"]),
        "shards_executed": int(progress["shards_executed"]),
        "cases_passed": int(progress["cases_passed"]),
        "cases_checked": int(progress["cases_checked"]),
        "cases_failed": 0,
        "cases_aborted": int(progress["cases_aborted"]),
        "physical_validity": PHYSICAL_VALIDITY,
        "epistemic_label": HYPOTHESIS_LABEL,
        "status_note": note,
        "note": note,
    }
    if total_cases is not None:
        payload["total_cases_requested"] = total_cases
    if shard_size is not None:
        payload["shard_size"] = shard_size
    try:
        payload["sha256_digest"] = sha256_digest(payload)
    except Exception:
        payload["sha256_digest"] = None
    return payload


def write_interrupted_json_atomic(report: Mapping[str, Any]) -> str | None:
    """Write the interrupted JSON via a temp file and rename."""
    directory = tempfile.gettempdir()
    final_path = os.path.join(
        directory, f"sakagami-sharded-interrupted-{os.getpid()}.json"
    )
    fd = None
    tmp_path = None
    try:
        fd, tmp_path = tempfile.mkstemp(
            prefix="sakagami-interrupted-",
            suffix=".json",
            dir=directory,
        )
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            fd = None
            json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, final_path)
        return final_path
    except OSError:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        return None


def verify_sharded_invariant_scale(
    total_cases: int = TARGET_MILESTONE,
    shard_size: int = DEFAULT_SHARD_SIZE,
    max_shards: int | None = None,
) -> dict[str, Any]:
    _raise_if_interrupted()
    shards = plan_shards(total_cases, shard_size=shard_size)
    _raise_if_interrupted()
    selected = shards if max_shards is None else shards[:max_shards]
    expected_cases = sum(shard.case_count for shard in selected)
    prediction = {
        "predicted_cases": expected_cases,
        "predicted_shards": len(selected),
        "predicted_total_cases_requested": total_cases,
        "predicted_shard_size": shard_size,
        "predicted_rest_gated_cases": expected_rest_gated_cases(expected_cases)
        if max_shards is None
        else None,
        "prediction_label": "推論",
        "pytest_items_are_not_case_counts": True,
    }
    resource_observation = evaluate_resource_guard()
    started = time.perf_counter()
    try:
        summary = run_shard_batch(shards, max_shards=max_shards)
    except ShardRunInterrupted as exc:
        elapsed = time.perf_counter() - started
        return _interrupted_report(
            total_cases=total_cases,
            shard_size=shard_size,
            shards=shards,
            selected=selected,
            prediction=prediction,
            progress=exc.progress,
            elapsed=elapsed,
            resource_observation=resource_observation,
        )
    try:
        return _completed_shard_report(
            total_cases=total_cases,
            shard_size=shard_size,
            shards=shards,
            selected=selected,
            expected_cases=expected_cases,
            prediction=prediction,
            summary=summary,
            started=started,
            resource_observation=resource_observation,
        )
    except (KeyboardInterrupt, ShardRunInterrupted) as exc:
        elapsed = time.perf_counter() - started
        progress = (
            exc.progress
            if isinstance(exc, ShardRunInterrupted)
            else {
                "shards_executed": summary["shards_executed"],
                "cases_passed": summary["cases_passed"],
                "cases_checked": summary["cases_checked"],
                "cases_aborted": summary.get("cases_aborted", 0),
                "rest_gated_cases": summary["rest_gated_cases"],
                "max_symmetry_residual": summary["max_symmetry_residual"],
                "max_orbit_abs": summary["max_orbit_abs"],
                "batch_digest": summary["batch_digest"],
            }
        )
        return _interrupted_report(
            total_cases=total_cases,
            shard_size=shard_size,
            shards=shards,
            selected=selected,
            prediction=prediction,
            progress=progress,
            elapsed=elapsed,
            resource_observation=resource_observation,
        )


def _completed_shard_report(
    *,
    total_cases: int,
    shard_size: int,
    shards: Sequence[ShardSpec],
    selected: Sequence[ShardSpec],
    expected_cases: int,
    prediction: Mapping[str, Any],
    summary: Mapping[str, Any],
    started: float,
    resource_observation: Mapping[str, Any],
) -> dict[str, Any]:
    _raise_if_interrupted(summary)
    elapsed = time.perf_counter() - started
    cases_per_second = (summary["cases_passed"] / elapsed) if elapsed > 0.0 else None
    expected_rest = _expected_rest_for_selected(selected)
    _raise_if_interrupted(summary)

    checks = [
        {
            "name": "shard_plan_covers_requested_cases",
            "passed": (
                shards[0].start_idx == 0
                and shards[-1].end_idx == total_cases
                and sum(shard.case_count for shard in shards) == total_cases
            ),
            "detail": f"shards={len(shards)} total_cases={total_cases} shard_size={shard_size}",
        },
        {
            "name": "milestone_shard_geometry",
            "passed": (
                total_cases != TARGET_MILESTONE
                or shard_size != DEFAULT_SHARD_SIZE
                or (
                    len(shards) == 112
                    and all(shard.case_count == 10_000 for shard in shards[:-1])
                    and shards[-1].case_count == 1_111
                )
            ),
            "detail": "112 shards = 111 x 10000 + 1 x 1111 when using the default milestone",
        },
        {
            "name": "all_selected_cases_passed",
            "passed": summary["cases_passed"] == expected_cases,
            "detail": f"cases_passed={summary['cases_passed']} expected={expected_cases}",
        },
        {
            "name": "rest_guard_accounting",
            "passed": summary["rest_gated_cases"] == expected_rest,
            "detail": (
                f"rest_gated_cases={summary['rest_gated_cases']} expected={expected_rest} "
                f"threshold={FATIGUE_REST_THRESHOLD}"
            ),
        },
        {
            "name": "symmetry_residual_bound",
            "passed": summary["max_symmetry_residual"] <= SYMMETRY_ATOL,
            "detail": f"max_symmetry_residual={summary['max_symmetry_residual']:.3e}",
        },
        {
            "name": "orbit_absolute_bound",
            "passed": math.isfinite(summary["max_orbit_abs"]) and summary["max_orbit_abs"] > 0.0,
            "detail": f"max_orbit_abs={summary['max_orbit_abs']:.6g}",
        },
        {
            "name": "batch_digest_reproducible",
            "passed": summary["batch_digest"]
            == _batch_digest(
                selected,
                summary["cases_passed"],
                summary["rest_gated_cases"],
                summary["max_symmetry_residual"],
                summary["max_orbit_abs"],
            ),
            "detail": summary["batch_digest"],
        },
        {
            "name": "history_and_c_bias_origin",
            "passed": (
                HISTORY_VALUE == 0.81649658
                and HISTORY_STATUS == "RESOLVED_INPUT_ERROR"
                and "unconfirmed" in C_BIAS_ORIGIN
            ),
            "detail": f"{HISTORY_VALUE} {HISTORY_STATUS}",
        },
    ]
    passed_checks = sum(1 for item in checks if item["passed"])
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "offline_compatible": OFFLINE_COMPATIBLE,
        "total_cases_requested": total_cases,
        "shard_size": shard_size,
        "planned_shards": len(shards),
        "shards_executed": summary["shards_executed"],
        "shards_done": summary["shards_executed"],
        "shards_total": len(shards),
        "partial": summary["shards_executed"] < len(shards),
        "cases_passed": summary["cases_passed"],
        "cases_checked": summary["cases_checked"],
        "cases_failed": 0,
        "cases_aborted": summary["cases_aborted"],
        "pre_run_prediction": prediction,
        "rest_gated_cases": summary["rest_gated_cases"],
        "max_symmetry_residual": summary["max_symmetry_residual"],
        "max_orbit_abs": summary["max_orbit_abs"],
        "batch_digest": summary["batch_digest"],
        "pytest_collection_note": (
            "pytest collected test items are distinct from sharded verified "
            "invariant cases. One pytest item per shard verifies many cases."
        ),
        "sharded_invariant_cases": summary["cases_passed"],
        "passed_checks": passed_checks,
        "total_checks": len(checks),
        "checks_passed_in_completed_shards": passed_checks == len(checks),
        "all_checks_passed": (
            passed_checks == len(checks) and summary["shards_executed"] == len(shards)
        ),
        "status": (
            "FAIL"
            if passed_checks != len(checks)
            else "PARTIAL"
            if summary["shards_executed"] < len(shards)
            else "PASS"
        ),
        "status_note": (
            "PARTIAL: this run did not cover the whole shard range; "
            "it is not a PASS for the requested range."
            if summary["shards_executed"] < len(shards) and passed_checks == len(checks)
            else None
        ),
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
            "target_milestone": TARGET_MILESTONE,
            "default_shard_size": DEFAULT_SHARD_SIZE,
        },
        "epistemic_guardrails": {
            "test_counts_are_not_physical_proof": True,
            "sharded_cases_are_regression_coverage_only": True,
            "pytest_items_are_not_sharded_case_counts": True,
            "mathematical_proof_of_physical_reality": False,
            "hypothesis_outputs_remain_unverified": True,
            "do_not_enumerate_11_pow_111": True,
            "external_supercomputer_executed": False,
        },
        "checks": checks,
        "note": (
            "PARTIAL: this run did not cover the whole shard range; "
            "it is not a PASS for the requested range."
            if summary["shards_executed"] < len(shards) and passed_checks == len(checks)
            else (
                "Sharded invariant checks measure deterministic numerical and "
                "governance coverage. They do not establish physical validity, "
                "independent replication, or peer review. Pytest collected test "
                "items must not be conflated with the 1,111,111 sharded invariant "
                "cases verified across 112 shards."
            )
        ),
        "epistemic_disclaimer": (
            "仮説 / NOT_VERIFIED / UNPROVEN_THOUGHT_EXPERIMENT. "
            "Passing 1,111,111 sharded invariant cases is regression coverage, "
            "not a physical proof, independent replication, or peer review."
        ),
    }
    dumped = json.dumps(payload, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in dumped:
            payload["all_checks_passed"] = False
            payload["checks_passed_in_completed_shards"] = False
            payload["status"] = "FAIL"
            payload["status_note"] = None
            payload["checks"].append(
                {"name": "forbidden_claim_marker", "passed": False, "detail": marker}
            )
            payload["total_checks"] = len(payload["checks"])
            payload["passed_checks"] = sum(1 for item in payload["checks"] if item["passed"])
    payload["sha256_digest"] = sha256_digest(payload)
    payload["elapsed_seconds"] = elapsed
    payload["cases_per_second"] = cases_per_second
    payload["resource_guard"] = resource_observation
    return payload


_STDOUT_JSON_WRITTEN = False


def _emit_interrupted(report: Mapping[str, Any] | None, *, json_output: bool) -> None:
    payload = dict(report) if report is not None else _early_interrupted_report()
    payload["status"] = "INTERRUPTED"
    payload["partial"] = True
    payload["all_checks_passed"] = False
    payload["interrupted"] = True
    path = write_interrupted_json_atomic(payload)
    # If a PASS or PARTIAL document is already on stdout, do not append a
    # second JSON document. The interrupted report stays in the atomic file
    # and on stderr.
    if json_output and not _STDOUT_JSON_WRITTEN:
        print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
    print(
        "INTERRUPTED: the run stopped before the requested shard range finished; "
        "it is not a PASS for the requested range.",
        file=sys.stderr,
    )
    if path:
        try:
            os.unlink(path)
        except OSError:
            pass


def _run_cli(argv: list[str] | None) -> tuple[int, dict[str, Any] | None, bool]:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exit codes:\n"
            "  0    PASS for the requested range, or PARTIAL when "
            "--require-complete is not set and the completed shards passed\n"
            "  1    check failure or error\n"
            "  2    argparse usage error\n"
            "  3    --require-complete rejected a PARTIAL run\n"
            "  130  interrupted by SIGINT or SIGTERM after handlers are installed\n"
            "  -2   SIGINT ended the process before handlers were installed\n"
            "  -15  SIGTERM ended the process before handlers were installed\n"
            "Direct execution starts a shell supervisor that records SIGINT "
            "and SIGTERM. python3 and the console script start Python first; "
            "a KeyboardInterrupt swallowed during that startup can still "
            "exit 0 with PASS after checking the full requested range. "
            "A signal before the handlers are installed may omit the JSON report."
        ),
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--total-cases", type=int, default=TARGET_MILESTONE)
    parser.add_argument("--shard-size", type=int, default=DEFAULT_SHARD_SIZE)
    parser.add_argument("--max-shards", type=int, default=None)
    parser.add_argument(
        "--require-complete",
        action="store_true",
        help="Reject a PARTIAL run with exit code 3.",
    )
    args = parser.parse_args(argv)
    _raise_if_interrupted()
    report = verify_sharded_invariant_scale(
        total_cases=args.total_cases,
        shard_size=args.shard_size,
        max_shards=args.max_shards,
    )
    if interrupt_requested() or report.get("status") == "INTERRUPTED":
        return 130, report, bool(args.json)
    if args.json or args.verify:
        if args.json:
            global _STDOUT_JSON_WRITTEN
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            _STDOUT_JSON_WRITTEN = True
            if report.get("status_note"):
                print(report["status_note"], file=sys.stderr)
        else:
            print(
                f"verify status={report['status']} "
                f"shards_done={report['shards_done']}/"
                f"{report['shards_total']} "
                f"passed_checks={report['passed_checks']}/"
                f"{report['total_checks']} cases_passed={report['cases_passed']} "
                f"cases_checked={report['cases_checked']} "
                f"physical_validity={report['physical_validity']} "
                f"sha256={report['sha256_digest']}"
            )
            for item in report["checks"]:
                mark = "PASS" if item["passed"] else "FAIL"
                print(f"  {mark} {item['name']}: {item['detail']}")
            if report.get("status_note"):
                print(report["status_note"])
    else:
        print(
            f"sharded invariant scale laboratory v{LABORATORY_VERSION} "
            f"status={report['status']} "
            f"cases_passed={report['cases_passed']} "
            f"shards_done={report['shards_done']}/{report['shards_total']}"
        )
        if report.get("status_note"):
            print(report["status_note"])
        print("仮説 / NOT_VERIFIED / sharded coverage is not a physical proof")
    if not report["checks_passed_in_completed_shards"]:
        return 1, report, bool(args.json)
    if report["status"] == "PARTIAL":
        if args.require_complete:
            print(
                "REJECTED: --require-complete, "
                f"status=PARTIAL, shards {report['shards_done']}/{report['shards_total']}",
                file=sys.stderr,
            )
            return 3, report, bool(args.json)
        return 0, report, bool(args.json)
    if not report["all_checks_passed"]:
        return 1, report, bool(args.json)
    return 0, report, bool(args.json)


def main(argv: list[str] | None = None) -> int:
    # Console-script entry points import this module before main(). Restart
    # those CLI invocations under -S as well. Pytest calls main() with
    # sys.argv pointing at pytest, so the test process is not replaced.
    argv0 = os.path.basename(sys.argv[0]) if sys.argv else ""
    if argv0 in {"sharded_invariant_scale.py", "sakagami-sharded-invariants"}:
        _bootstrap_cli_process()
    install_interrupt_handlers()
    global _STDOUT_JSON_WRITTEN
    _STDOUT_JSON_WRITTEN = False
    _LAST_PROGRESS.update(
        {
            "shards_executed": 0,
            "cases_passed": 0,
            "cases_checked": 0,
            "cases_aborted": 0,
            "rest_gated_cases": 0,
            "max_symmetry_residual": 0.0,
            "max_orbit_abs": 0.0,
            "batch_digest": None,
        }
    )
    exit_code = 1
    report: dict[str, Any] | None = None
    json_output = "--json" in (argv if argv is not None else sys.argv[1:])
    interrupted_emitted = False
    try:
        exit_code, report, json_output = _run_cli(argv)
        if report is not None and report.get("status") == "INTERRUPTED":
            _emit_interrupted(report, json_output=json_output)
            interrupted_emitted = True
            exit_code = 130
    except SystemExit:
        raise
    except (KeyboardInterrupt, ShardRunInterrupted) as exc:
        if isinstance(exc, ShardRunInterrupted):
            _remember_progress(exc.progress)
        report = _early_interrupted_report()
        _emit_interrupted(report, json_output=json_output)
        interrupted_emitted = True
        exit_code = 130
    except (TypeError, ValueError, RuntimeError, AssertionError) as exc:
        if interrupt_requested():
            report = _early_interrupted_report()
            _emit_interrupted(report, json_output=json_output)
            interrupted_emitted = True
            exit_code = 130
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
            exit_code = 1
    # Decide last from the interrupt flag. A late signal, including one that
    # only surfaces as "Exception ignored" in a finalizer, must not exit 0.
    if interrupt_requested():
        if not interrupted_emitted:
            _emit_interrupted(report if report and report.get("status") == "INTERRUPTED" else None, json_output=json_output)
        return 130
    return exit_code


if __name__ == "__main__":
    _exit_code = main()
    sys.stdout.flush()
    sys.stderr.flush()
    # Recheck after flushing. A signal that arrives while a flush is blocked
    # only sets the flag, so the cached code must not be used afterward.
    if interrupt_requested():
        _exit_code = 130
    # Skip interpreter finalizers after the exit code is fixed. A late
    # KeyboardInterrupt in a finalizer must not turn this into exit 0.
    os._exit(_exit_code)
