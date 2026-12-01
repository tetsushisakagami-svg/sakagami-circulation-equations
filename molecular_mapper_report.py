#!/usr/bin/env python3
"""Read v2 molecular mapper JSON reports without importing private AI code.

The checksum detects accidental changes, not malicious tampering or chemistry.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON number: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _number_or_null(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def load_report(path: Path) -> dict[str, Any]:
    """Validate report structure and SHA-256; no authenticity is implied."""
    data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant,
                      object_pairs_hook=_unique_object)
    if not isinstance(data, dict):
        raise ValueError("report must be a JSON object")
    checksum = data.get("sha256")
    if not isinstance(checksum, str) or re.fullmatch(r"[0-9a-f]{64}", checksum) is None:
        raise ValueError("invalid sha256")
    body = {key: value for key, value in data.items() if key != "sha256"}
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False).encode("utf-8")
    if not hmac.compare_digest(hashlib.sha256(canonical).hexdigest(), checksum):
        raise ValueError("report checksum mismatch")

    if data.get("version") != "2.000" or data.get("status") not in {"PASS", "PASS_WITH_WARNINGS", "FAIL"}:
        raise ValueError("unsupported version or status")
    count = data.get("molecule_count")
    profiles, axes = data.get("profiles"), data.get("derived_axes")
    if type(count) is not int or count < 0 or not isinstance(profiles, list) or len(profiles) != count:
        raise ValueError("invalid profiles or molecule_count")
    if any(not isinstance(profile, dict) for profile in profiles):
        raise ValueError("invalid profile record")
    if not isinstance(axes, list) or (data["status"] != "FAIL" and len(axes) != count):
        raise ValueError("invalid derived_axes")
    axis_names = ("conjugation_score", "reactivity_score", "steric_score", "polarity_score", "confidence")
    for axis in axes:
        if not isinstance(axis, dict) or not isinstance(axis.get("molecule"), str):
            raise ValueError("invalid axis record")
        if any(name not in axis or not _number_or_null(axis[name]) for name in axis_names):
            raise ValueError("invalid axis value")
    if data["status"] != "FAIL" and any(
        not isinstance(profile.get("name"), str) or profile["name"] != axis["molecule"]
        for profile, axis in zip(profiles, axes)
    ):
        raise ValueError("profile and axis names differ")

    matrix = data.get("correlation_matrix")
    if not isinstance(matrix, list) or len(matrix) != 4 or any(
        not isinstance(row, list) or len(row) != 4 or not all(_number_or_null(v) for v in row)
        for row in matrix
    ):
        raise ValueError("invalid correlation matrix")
    findings = data.get("findings")
    if not isinstance(findings, list) or any(
        not isinstance(item, dict) or item.get("severity") not in {"INFO", "WARNING", "ERROR"}
        for item in findings
    ):
        raise ValueError("invalid findings")
    severities = {item["severity"] for item in findings}
    expected = "FAIL" if "ERROR" in severities else "PASS_WITH_WARNINGS" if "WARNING" in severities else "PASS"
    if data["status"] != expected:
        raise ValueError("status contradicts findings")
    epistemic = data.get("epistemic_status")
    if not isinstance(epistemic, dict) or epistemic.get("chemical_truth") != "UNVERIFIED":
        raise ValueError("missing unverified chemical status")
    if not isinstance(data.get("nearest_pairs"), list) or not isinstance(data.get("failure_memory"), list):
        raise ValueError("missing pair or failure records")
    scores = data.get("outlier_scores")
    if not isinstance(scores, list) or any(
        not isinstance(item, dict) or not isinstance(item.get("molecule"), str)
        or item.get("standardized_distance_from_centroid") is None
        or not _number_or_null(item["standardized_distance_from_centroid"])
        or item["standardized_distance_from_centroid"] < 0
        for item in scores
    ):
        raise ValueError("invalid outlier scores")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args(argv)
    try:
        report = load_report(args.report)
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"REPORT: {report['status']} ({report['molecule_count']} profiles)")
    print("SHA-256: consistent (not authentication)")
    print("CHEMICAL STATUS: UNVERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
