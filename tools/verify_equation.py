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

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from verification_lib import (  # noqa: E402
    ATOL,
    RTOL,
    SPEC,
    digest_sha256,
    merkle_root_bytes,
    normalize_zero,
    row_sha256,
    spec_payload,
    values_match,
)

PINNED_ATOL = SPEC.atol
PINNED_RTOL = SPEC.rtol
INCOMPLETE_FORMULAS = {
    "eq12": "docs/equations_11111_spec.md#eq12",
    "eq45": "docs/equations_11111_spec.md#eq45",
    "eq57": "docs/equations_11111_spec.md#eq57",
    "eq72": "docs/equations_11111_spec.md#eq72",
    "eq99": "docs/equations_11111_spec.md#eq99",
    "eq109": "docs/equations_11111_spec.md#eq109",
    "eq110": "docs/equations_11111_spec.md#eq110",
    "eq111": "docs/equations_11111_spec.md#eq111",
}

JSONL_PATH = ROOT / "verification" / "equations_11111_verification.jsonl"
MANIFEST_PATH = ROOT / "verification" / "manifest.json"
DIGEST_PATH = ROOT / "verification" / "numeric_digests_n2000.json"
FAMILY_RANGES = (
    ("additive_mode", 112, 1111),
    ("multiplicative_damped", 1112, 2111),
    ("golden_blend", 2112, 3111),
    ("bias_sensitivity", 3112, 4111),
    ("harmonic_mode", 4112, 5111),
    ("eq8_residual", 5112, 6111),
    ("phase_rotation", 6112, 7111),
    ("fibonacci_scale", 7112, 8111),
    ("core_mix", 8112, 9111),
    ("grid_decay", 9112, 10111),
    ("composite_clip", 10112, 11111),
)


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


def pinned_tolerance_error(row: dict[str, Any]) -> str | None:
    if row.get("atol") != PINNED_ATOL or row.get("rtol") != PINNED_RTOL:
        return (
            f"tolerance_not_pinned atol={row.get('atol')!r} rtol={row.get('rtol')!r} "
            f"expected_atol={PINNED_ATOL} expected_rtol={PINNED_RTOL}"
        )
    for key in ("tolerance", "abs_tol", "rel_tol"):
        if key in row:
            return f"tolerance_not_pinned unexpected_field={key}"
    return None


def sha256_equal(left: object, right: object) -> bool:
    if not isinstance(left, str) or not isinstance(right, str):
        return False
    if len(left) != 64 or len(right) != 64:
        return False
    return left == right


def classify_row(row: dict[str, Any], context: object | None = None) -> tuple[str, str, str]:
    tolerance_error = pinned_tolerance_error(row)
    if tolerance_error is not None:
        return "exceeds_tolerance", "MISMATCH", f"{row.get('id', 'unknown')} MISMATCH {tolerance_error}"
    if row.get("physical_validity") != "NOT_VERIFIED":
        return (
            "exceeds_tolerance",
            "MISMATCH",
            f"{row.get('id', 'unknown')} MISMATCH physical_validity={row.get('physical_validity')!r}",
        )
    expected_source = INCOMPLETE_FORMULAS.get(str(row.get("id")))
    if expected_source is not None:
        if row.get("formula_text_complete") is not False or row.get("normative_source") != expected_source:
            return (
                "exceeds_tolerance",
                "MISMATCH",
                f"{row['id']} MISMATCH elided_formula_not_marked",
            )
    elif row.get("formula_text_complete") is False:
        return (
            "exceeds_tolerance",
            "MISMATCH",
            f"{row.get('id', 'unknown')} MISMATCH unexpected_elided_formula",
        )
    expected = float(row["expected_value"])
    atol = ATOL
    rtol = RTOL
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
    digest_ok = sha256_equal(row.get("row_sha256"), row_sha256(row))
    if observed == expected:
        band = "exact"
    elif values_match(observed, expected, atol, rtol):
        band = "within_tolerance"
    else:
        band = "exceeds_tolerance"
    matched = band != "exceeds_tolerance" and digest_ok
    if matched and row.get("formula_text_complete") is False:
        verdict = "REPRODUCED_FROM_SPEC"
    elif matched:
        verdict = "REPRODUCED"
    else:
        verdict = "MISMATCH"
    line = (
        f"{row['id']} observed={observed!r} expected={expected!r} "
        f"abs_diff={abs_diff!r} rel_diff={rel_diff!r} {band} {verdict}"
    )
    if row.get("formula_text_complete") is False:
        line += f" formula_text_complete=false normative_source={row.get('normative_source')}"
    if row.get("duplicate_of"):
        line += f" duplicate_of={row['duplicate_of']}"
    if not digest_ok:
        line += " row_sha256_mismatch"
    if band == "within_tolerance":
        line += " within_tolerance_means_floating_point_reproducibility_only"
    return band, verdict, line


def iter_jsonl(path: Path) -> Iterator[tuple[int, dict[str, Any] | None, str | None]]:
    with path.open("rb") as handle:
        for lineno, raw in enumerate(handle, 1):
            if not raw.strip():
                continue
            try:
                text = raw.decode("utf-8")
                row = json.loads(text)
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                yield lineno, None, f"malformed row: {exc}"
                continue
            if not isinstance(row, dict) or "id" not in row:
                yield lineno, None, "malformed row: missing object or id"
                continue
            yield lineno, row, None


def file_sha256_incremental(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def _digest_entries(canonicals: list[str], start: int, end: int) -> list[dict[str, str]]:
    return [
        {"id": f"eq{number}", "canonical": canonicals[number - 1]}
        for number in range(start, end + 1)
    ]


def check_digest_file(canonicals: list[str]) -> tuple[bool, list[str]]:
    notes: list[str] = []
    if len(canonicals) != 11111 or any(item is None for item in canonicals):
        notes.append("digest_rebuild_missing_canonical")
        return False, notes
    try:
        pinned = json.loads(DIGEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        notes.append(f"digest_file_unreadable: {exc}")
        return False, notes
    ok = True
    if pinned.get("num_points") != SPEC.num_points:
        notes.append(
            f"digest_num_points_mismatch published={pinned.get('num_points')!r} expected={SPEC.num_points}"
        )
        ok = False
    if pinned.get("spec") != spec_payload(SPEC):
        notes.append("digest_spec_mismatch")
        ok = False
    expected_whole = digest_sha256(_digest_entries(canonicals, 1, 11111))
    published_whole = pinned.get("whole_set", {}).get("digest")
    if published_whole != expected_whole:
        notes.append("digest_whole_set_mismatch")
        ok = False
    if pinned.get("whole_set", {}).get("num_points") != SPEC.num_points:
        notes.append("digest_whole_set_num_points_mismatch")
        ok = False
    tiers = {item.get("id"): item for item in pinned.get("tiers", [])}
    for tier_id, start, end in (("base", 1, 111), ("corrections", 112, 11111)):
        item = tiers.get(tier_id, {})
        if item.get("num_points") != SPEC.num_points:
            notes.append(f"digest_tier_{tier_id}_num_points_mismatch")
            ok = False
        if item.get("digest") != digest_sha256(_digest_entries(canonicals, start, end)):
            notes.append(f"digest_tier_{tier_id}_mismatch")
            ok = False
    families = {item.get("id"): item for item in pinned.get("families", [])}
    for family_id, start, end in FAMILY_RANGES:
        item = families.get(family_id, {})
        if item.get("num_points") != SPEC.num_points:
            notes.append(f"digest_family_{family_id}_num_points_mismatch")
            ok = False
        if item.get("digest") != digest_sha256(_digest_entries(canonicals, start, end)):
            notes.append(f"digest_family_{family_id}_mismatch")
            ok = False
    if ok:
        notes.append("digest_file_ok")
    return ok, notes


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        raise SystemExit(
            "usage: python3 tools/verify_equation.py eq1234 | eqSTART eqEND | --all"
        )
    numbers = selected_numbers(args)
    wanted = None if numbers is None else set(numbers)
    from sakagami_equations_11111 import _EvalContext

    contexts: dict[int, object] = {}
    reproduced = 0
    reproduced_from_spec = 0
    mismatch = 0
    exact = 0
    within_tolerance = 0
    exceeds_tolerance = 0
    checked = 0
    leaves: list[bytes] = []
    canonicals: list[str | None] = []
    seen: set[int] = set()
    expected_order = 1
    for lineno, row, error in iter_jsonl(JSONL_PATH):
        if error is not None or row is None:
            print(f"line{lineno} MISMATCH {error or 'malformed row'}")
            mismatch += 1
            exceeds_tolerance += 1
            continue
        try:
            number = int(str(row["id"])[2:])
        except (TypeError, ValueError):
            print(f"line{lineno} MISMATCH malformed row: invalid id")
            mismatch += 1
            exceeds_tolerance += 1
            continue
        digest_hex = row.get("row_sha256")
        if isinstance(digest_hex, str) and len(digest_hex) == 64:
            leaves.append(bytes.fromhex(digest_hex))
        else:
            print(f"{row.get('id', f'line{lineno}')} MISMATCH malformed row: missing row_sha256")
            mismatch += 1
            exceeds_tolerance += 1
        canonicals.append(row.get("canonical"))
        if number in seen:
            print(f"{row['id']} MISMATCH duplicate_row")
            mismatch += 1
            exceeds_tolerance += 1
        if wanted is None and number != expected_order:
            print(f"{row['id']} MISMATCH reordered_or_deleted_row expected=eq{expected_order}")
            mismatch += 1
            exceeds_tolerance += 1
        expected_order += 1
        seen.add(number)
        if wanted is not None and number not in wanted:
            continue
        checked += 1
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
        elif verdict == "REPRODUCED_FROM_SPEC":
            reproduced_from_spec += 1
        else:
            mismatch += 1
    missing_range = numbers if wanted is not None else list(range(1, 11112))
    for number in missing_range:
        if number not in seen:
            print(f"eq{number} MISMATCH missing_row")
            mismatch += 1
            checked += 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    file_digest = file_sha256_incremental(JSONL_PATH)
    root = merkle_root_bytes(leaves) if leaves else ""
    print(f"checked={checked if wanted is not None else len(seen)}")
    print(f"exact={exact}")
    print(f"within_tolerance={within_tolerance}")
    print(f"exceeds_tolerance={exceeds_tolerance}")
    print(f"REPRODUCED={reproduced}")
    print(f"REPRODUCED_FROM_SPEC={reproduced_from_spec}")
    print(f"MISMATCH={mismatch}")
    print(
        "expected values were produced by the repository evaluators; "
        "verify --all also checks them with tools/spec_recompute.py"
    )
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
        and len(leaves) == 11111
        and len(seen) == 11111
    )
    digest_file_ok = True
    spec_ok = True
    if wanted is None:
        digest_file_ok, digest_notes = check_digest_file(canonicals)  # type: ignore[arg-type]
        for note in digest_notes:
            print(note)
        spec_ok = check_spec_recompute()
    if mismatch or not digests_ok or not digest_file_ok or not spec_ok:
        return 1
    return 0


def check_spec_recompute() -> bool:
    """Compare published expected values with the spec-only recompute path."""
    from spec_recompute import recompute_all

    values = recompute_all()
    mismatches = 0
    checked = 0
    for _lineno, row, error in iter_jsonl(JSONL_PATH):
        if error is not None or row is None:
            mismatches += 1
            continue
        number = int(str(row["id"])[2:])
        observed = values[number - 1]
        expected = float(row["expected_value"])
        checked += 1
        if pinned_tolerance_error(row) is not None:
            print(f"{row['id']} SPEC_MISMATCH tolerance_not_pinned")
            mismatches += 1
            continue
        if not values_match(observed, expected, ATOL, RTOL) and observed != expected:
            print(f"{row['id']} SPEC_MISMATCH observed={observed!r} expected={expected!r}")
            mismatches += 1
    print(f"spec_recompute_checked={checked}")
    print(f"spec_recompute_mismatch={mismatches}")
    print("spec_recompute path: tools/spec_recompute.py, written from the spec, no evaluator imports")
    return mismatches == 0 and checked == 11111


if __name__ == "__main__":
    raise SystemExit(main())
