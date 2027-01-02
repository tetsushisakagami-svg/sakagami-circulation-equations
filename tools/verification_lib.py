#!/usr/bin/env python3
"""Shared canonical JSON, hashing, and Merkle rules for the 11,111-equation bundle.

Stdlib only. Numerical reproducibility only. physical_validity stays NOT_VERIFIED.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping

GENERATOR_VERSION = "1.0.0"
EQUATION_COUNT = 11111
ATOL = 1.0e-11
RTOL = 1.0e-11
SIGNIFICANT_DIGITS = 12
ZERO_CUTOFF = 1.0e-12
TOLERANCE_REASON = (
    "Measured on this machine: CI-like Python 3.10.22 with NumPy 2.2.6 versus "
    "Python 3.12.3 with NumPy 2.5.5 differed on 300 of 11111 default values; "
    "max abs diff 4.45e-16 and max rel diff 2.92e-16. Stored expected values use "
    "12 significant digits, which matched across those two environments, and "
    "values with abs < 1e-12 are stored as 0. That storage adds at most "
    "5.0e-12 relative error and 5.0e-5 absolute error, and near-zero values "
    "below 1e-12. atol 1e-11 and rtol 1e-11 cover the version diff, the "
    "12-digit storage, and the zero cutoff, with margin above the measured "
    "4.45e-16 / 2.92e-16 diffs. Changing num_points from 2000 to 100 changed "
    "4011 values, so num_points is pinned on every row."
)
MERKLE_RULE = (
    "Leaf i (equation number i+1) is SHA-256 of the canonical row JSON without "
    "row_sha256 and without a trailing newline. Parent nodes are SHA-256 of the "
    "raw 32-byte left digest followed by the raw 32-byte right digest. Leaves "
    "are ordered eq1 through eq11111. If a level has an odd count, the last "
    "digest is paired with itself. The Merkle root is the lowercase hex of the "
    "final digest."
)


@dataclass(frozen=True)
class VerificationSpec:
    """Platform-independent rules that enter the numeric digest."""

    num_points: int = 2000
    significant_digits: int = 10
    rounding: str = "round-half-even"
    zero_cutoff: str = "1e-12"
    negative_zero: str = "normalize -0.0 to 0.0 before formatting"
    mode_t: str = "(mode+1)/1000"
    mode_phase: str = "2*pi*t"
    mode_alpha: str = "1e-3*(1+(mode%17)/17)"
    grid: str = "linspace(0,2*pi,N) including both endpoints"
    quadrature: str = "trapezoid"
    derivative: str = "np.gradient"
    atol: str = "1e-11"
    rtol: str = "1e-11"
    physical_validity: str = "NOT_VERIFIED"


SPEC = VerificationSpec()


def normalize_zero(value: float) -> float:
    number = float(value)
    if number == 0.0:
        return 0.0
    return number


def require_finite(name: str, value: float) -> float:
    number = normalize_zero(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} is not finite: {value}")
    return number


def canonical_float(value: float) -> str:
    number = require_finite("value", value)
    return format(number, ".17g")


def canonical_expected(value: float) -> str:
    """Store a 12-significant-digit expected value that matched across CI Pythons."""
    number = require_finite("expected", value)
    if abs(number) < ZERO_CUTOFF:
        return "0"
    return format(number, ".11e")


def canonical_digest_value(value: float) -> str:
    """10 significant digits, round-half-even, with -0.0 normalized to 0.0."""
    number = require_finite("digest value", value)
    if abs(number) < ZERO_CUTOFF:
        return "0.000000000e+00"
    return format(number, ".9e")


def canonical_json(payload: Mapping[str, Any] | list[Any]) -> str:
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def spec_payload(spec: VerificationSpec = SPEC) -> dict[str, Any]:
    return asdict(spec)


def digest_payload(expected: list[dict[str, str]], spec: VerificationSpec = SPEC) -> dict[str, Any]:
    """Digest input is the frozen spec plus expected canonical values only."""
    return {"spec": spec_payload(spec), "expected": expected}


def digest_sha256(expected: list[dict[str, str]], spec: VerificationSpec = SPEC) -> str:
    return sha256_text(canonical_json(digest_payload(expected, spec)))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def row_without_hash(row: Mapping[str, Any]) -> dict[str, Any]:
    payload = dict(row)
    payload.pop("row_sha256", None)
    return payload


def row_sha256(row: Mapping[str, Any]) -> str:
    return sha256_text(canonical_json(row_without_hash(row)))


def merkle_root_bytes(leaves: Iterable[bytes]) -> str:
    level = list(leaves)
    if not level:
        raise ValueError("Merkle tree needs at least one leaf")
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        nxt = []
        for index in range(0, len(level), 2):
            nxt.append(hashlib.sha256(level[index] + level[index + 1]).digest())
        level = nxt
    return level[0].hex()


def merkle_root(leaf_hexes: Iterable[str]) -> str:
    return merkle_root_bytes(bytes.fromhex(item) for item in leaf_hexes)


def values_match(observed: float, expected: float, atol: float, rtol: float) -> bool:
    return abs(observed - expected) <= (atol + rtol * abs(expected))
