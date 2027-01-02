#!/usr/bin/env python3
"""Recompute recorded equation values and report REPRODUCED or MISMATCH.

REPRODUCED means the recomputed value matched the recorded value within the
published tolerance. It means numerical reproducibility only. It does not mean
physical correctness. physical_validity remains NOT_VERIFIED.

Usage:
    python3 tools/verify_equation.py eq1234
    python3 tools/verify_equation.py eq112 eq130
    python3 tools/verify_equation.py --all
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from verification_lib import (  # noqa: E402
    merkle_root,
    normalize_zero,
    row_sha256,
    sha256_bytes,
    values_match,
)

JSONL_PATH = ROOT / "verification" / "equations_11111_verification.jsonl"
MANIFEST_PATH = ROOT / "verification" / "manifest.json"


def load_rows() -> list[dict[str, Any]]:
    rows = []
    with JSONL_PATH.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def parse_id(token: str) -> int:
    text = token.strip().lower()
    if text.startswith("eq"):
        text = text[2:]
    if not text.isdigit():
        raise SystemExit(f"invalid equation id: {token}")
    number = int(text)
    if not 1 <= number <= 11111:
        raise SystemExit(f"equation id out of range: {token}")
    return number


def selected_numbers(argv: list[str]) -> list[int] | None:
    if argv == ["--all"]:
        return None
    if len(argv) == 1:
        return [parse_id(argv[0])]
    if len(argv) == 2:
        start = parse_id(argv[0])
        end = parse_id(argv[1])
        if start > end:
            raise SystemExit("range start must be <= range end")
        return list(range(start, end + 1))
    raise SystemExit(
        "usage: python3 tools/verify_equation.py eq1234 | eqSTART eqEND | --all"
    )


def _coerce_parameters(raw: dict[str, Any]) -> dict[str, Any]:
    coerced = {}
    for key, value in raw.items():
        if isinstance(value, str):
            try:
                coerced[key] = float(value)
                continue
            except ValueError:
                coerced[key] = value
                continue
        coerced[key] = value
    return coerced


def recompute(row: dict[str, Any], context: object | None = None) -> float:
    from sakagami_equations_11111 import _EvalContext, _mode_parameters, decode_lattice, evaluate_equation

    number = int(row["id"][2:])
    fixed = row["fixed_input"]
    num_points = int(fixed["num_points"])
    if number <= 111:
        params = _coerce_parameters(fixed.get("parameters", {}))
        return float(evaluate_equation(number, num_points=num_points, **params))
    decoded = decode_lattice(number)
    t, phase, amplitude = _mode_parameters(decoded["mode"])
    if (
        int(fixed["family_index"]) != decoded["family_index"]
        or int(fixed["mode"]) != decoded["mode"]
        or fixed["base_equation"] != decoded["base_equation"]
        or fixed["t"] != format(t, ".17g")
        or fixed["phase"] != format(phase, ".17g")
        or fixed["amplitude"] != format(amplitude, ".17g")
    ):
        raise ValueError(f"{row['id']} fixed input does not match the lattice rule")
    ctx = context if context is not None and getattr(context, "num_points", None) == num_points else _EvalContext(num_points=num_points)
    return float(evaluate_equation(number, context=ctx))


def classify_row(row: dict[str, Any], context: object | None = None) -> tuple[str, str, str]:
    expected = float(row["expected_value"])
    atol = float(row["atol"])
    rtol = float(row["rtol"])
    try:
        observed = recompute(row, context)
    except ValueError as exc:
        return "exceeds_tolerance", "MISMATCH", f"{row['id']} MISMATCH non_finite_or_invalid: {exc}"
    if not math.isfinite(observed) or not math.isfinite(expected):
        return (
            "exceeds_tolerance",
            "MISMATCH",
            f"{row['id']} observed={observed!r} expected={expected!r} MISMATCH non_finite",
        )
    observed = normalize_zero(observed)
    expected = normalize_zero(expected)
    abs_diff = abs(observed - expected)
    rel_diff = abs_diff / abs(expected) if expected != 0.0 else abs_diff
    digest_ok = row.get("row_sha256") == row_sha256(row)
    if observed == expected:
        band = "exact"
    elif values_match(observed, expected, atol, rtol):
        band = "within_tolerance"
    else:
        band = "exceeds_tolerance"
    matched = band != "exceeds_tolerance" and digest_ok and row.get("physical_validity") == "NOT_VERIFIED"
    verdict = "REPRODUCED" if matched else "MISMATCH"
    line = (
        f"{row['id']} observed={observed!r} expected={expected!r} "
        f"abs_diff={abs_diff!r} rel_diff={rel_diff!r} {band} {verdict}"
    )
    if not digest_ok:
        line += " row_sha256_mismatch"
    if band == "within_tolerance":
        line += " within_tolerance_means_floating_point_reproducibility_only"
    return band, verdict, line


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        raise SystemExit(
            "usage: python3 tools/verify_equation.py eq1234 | eqSTART eqEND | --all"
        )
    rows = load_rows()
    by_number = {int(row["id"][2:]): row for row in rows}
    numbers = selected_numbers(args)
    if numbers is None:
        numbers = list(range(1, 11112))
    from sakagami_equations_11111 import _EvalContext

    contexts: dict[int, object] = {}
    reproduced = 0
    mismatch = 0
    exact = 0
    within_tolerance = 0
    exceeds_tolerance = 0
    for number in numbers:
        row = by_number.get(number)
        if row is None:
            print(f"eq{number} MISMATCH missing_row")
            mismatch += 1
            continue
        num_points = int(row["fixed_input"]["num_points"])
        context = contexts.get(num_points)
        if context is None:
            context = _EvalContext(num_points=num_points)
            contexts[num_points] = context
        band, verdict, line = classify_row(row, context)
        print(line)
        if band == "exact":
            exact += 1
        elif band == "within_tolerance":
            within_tolerance += 1
        else:
            exceeds_tolerance += 1
        if verdict == "REPRODUCED":
            reproduced += 1
        else:
            mismatch += 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    file_digest = sha256_bytes(JSONL_PATH.read_bytes())
    root = merkle_root(row["row_sha256"] for row in rows)
    print(f"checked={len(numbers)}")
    print(f"exact={exact}")
    print(f"within_tolerance={within_tolerance}")
    print(f"exceeds_tolerance={exceeds_tolerance}")
    print(f"REPRODUCED={reproduced}")
    print(f"MISMATCH={mismatch}")
    print(
        "within tolerance means floating-point reproducibility only; "
        "it is not mathematical identity or physical validity"
    )
    print(f"jsonl_sha256={file_digest}")
    print(f"manifest_jsonl_sha256={manifest['files'][0]['sha256']}")
    print(f"merkle_root={root}")
    print(f"manifest_merkle_root={manifest['merkle_root']}")
    print("REPRODUCED means numerical reproducibility only; physical_validity=NOT_VERIFIED")
    digests_ok = (
        file_digest == manifest["files"][0]["sha256"]
        and root == manifest["merkle_root"]
        and len(rows) == 11111
    )
    if mismatch or not digests_ok:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
