#!/usr/bin/env python3
"""Build the deterministic 11,111-equation verification bundle.

Generated from sakagami_equations_11111.py and equations_11111_manifest.json.
Stdlib plus the repository evaluators. Does not claim physical validity.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from verification_lib import (  # noqa: E402
    ATOL,
    EQUATION_COUNT,
    GENERATOR_VERSION,
    MERKLE_RULE,
    RTOL,
    SIGNIFICANT_DIGITS,
    SPEC,
    TOLERANCE_REASON,
    canonical_digest_value,
    canonical_expected,
    canonical_float,
    canonical_json,
    digest_sha256,
    merkle_root,
    row_sha256,
    sha256_bytes,
    spec_payload,
)

SOURCE_COMMIT = "00f31326295dc7f37a36d4e22a9d5f534732c2b2"
SOURCE_FILES = (
    "sakagami_equations.py",
    "sakagami_equations_extension.py",
    "sakagami_equations_111.py",
    "sakagami_equations_11111.py",
    "equations_11111_manifest.json",
    "equations_111_catalog.json",
)
BUNDLE_DIR = ROOT / "verification"
DOCS_BUNDLE_DIR = ROOT / "docs" / "verification"
JSONL_NAME = "equations_11111_verification.jsonl"
MANIFEST_NAME = "manifest.json"
INCOMPLETE_FORMULA_SOURCES = {
    12: "docs/equations_11111_spec.md#eq12",
    45: "docs/equations_11111_spec.md#eq45",
    57: "docs/equations_11111_spec.md#eq57",
    72: "docs/equations_11111_spec.md#eq72",
    99: "docs/equations_11111_spec.md#eq99",
    109: "docs/equations_11111_spec.md#eq109",
    110: "docs/equations_11111_spec.md#eq110",
    111: "docs/equations_11111_spec.md#eq111",
}
DUPLICATE_OF = {
    42: "eq14",
    98: "eq31",
    97: "eq32",
    90: "eq77",
}


def laboratory_version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'(?m)^version = "([^"]+)"', text)
    if not match:
        raise SystemExit("pyproject.toml has no project version")
    return match.group(1)


def file_sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _literal_default(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_literal_default(node.operand)
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        if node.value.id == "math" and node.attr == "pi":
            return math.pi
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _literal_default(node.left) / _literal_default(node.right)
    raise ValueError(f"unsupported default expression: {ast.dump(node)}")


def default_parameters() -> dict[int, dict[str, Any]]:
    source = (ROOT / "sakagami_equations_111.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    found: dict[int, dict[str, Any]] = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or not node.name.startswith("_eval_eq"):
            continue
        number = int(node.name.removeprefix("_eval_eq"))
        defaults: dict[str, Any] = {}
        for child in ast.walk(node):
            if not isinstance(child, ast.Call):
                continue
            func = child.func
            if not isinstance(func, ast.Name) or func.id != "_take_params":
                continue
            if len(child.args) < 3 or not isinstance(child.args[2], ast.Dict):
                continue
            for key_node, value_node in zip(child.args[2].keys, child.args[2].values):
                if not isinstance(key_node, ast.Constant) or not isinstance(key_node.value, str):
                    raise ValueError(f"eq{number} default key is not a string")
                defaults[key_node.value] = _literal_default(value_node)
        found[number] = defaults
    if sorted(found) != list(range(1, 112)):
        raise SystemExit("could not read default parameters for eq1..eq111")
    return found


def _jsonable(value: Any) -> Any:
    if isinstance(value, float):
        return canonical_float(value)
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


def build_rows() -> list[dict[str, Any]]:
    from sakagami_equations_111 import DEFAULT_NUM_POINTS
    from sakagami_equations_11111 import (
        CORE_LABEL,
        HYPOTHESIS_LABEL,
        PHYSICAL_VALIDITY,
        _EvalContext,
        _mode_parameters,
        decode_lattice,
        evaluate_equation,
        get_equation,
    )

    defaults = default_parameters()
    manifest = json.loads((ROOT / "equations_11111_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("equation_count") != EQUATION_COUNT:
        raise SystemExit("equations_11111_manifest.json equation_count is not 11111")
    ctx = _EvalContext(num_points=DEFAULT_NUM_POINTS)
    rows = []
    for number in range(1, EQUATION_COUNT + 1):
        record = get_equation(number)
        value = evaluate_equation(number, context=ctx)
        if not math.isfinite(value):
            raise SystemExit(f"eq{number} did not return a finite value")
        label = record["epistemic_label"]
        expected_label = CORE_LABEL if number <= 8 else HYPOTHESIS_LABEL
        if label != expected_label:
            raise SystemExit(f"eq{number} label {label!r} != {expected_label!r}")
        if record["physical_validity"] != PHYSICAL_VALIDITY:
            raise SystemExit(f"eq{number} physical_validity changed")
        inputs: dict[str, Any] = {
            "num_points": DEFAULT_NUM_POINTS,
            "parameters": _jsonable(defaults.get(number, {})),
        }
        if number >= 112:
            decoded = decode_lattice(number)
            t, phase, amplitude = _mode_parameters(decoded["mode"])
            base_number = int(decoded["base_number"])
            inputs = {
                "num_points": DEFAULT_NUM_POINTS,
                "family_index": decoded["family_index"],
                "mode": decoded["mode"],
                "base_equation": decoded["base_equation"],
                "base_parameters": _jsonable(defaults.get(base_number, {})),
                "t": canonical_float(t),
                "phase": canonical_float(phase),
                "amplitude": canonical_float(amplitude),
            }
        row = {
            "id": record["id"],
            "layer": record["layer"],
            "family": record["family"],
            "epistemic_label": label,
            "physical_validity": "NOT_VERIFIED",
            "fixed_input": inputs,
            "expected_value": canonical_expected(value),
            "canonical": canonical_digest_value(value),
            "value_17g": canonical_float(value),
            "significant_digits": SIGNIFICANT_DIGITS,
            "atol": "1e-11",
            "rtol": "1e-11",
        }
        if number in INCOMPLETE_FORMULA_SOURCES:
            row["formula_text_complete"] = False
            row["normative_source"] = INCOMPLETE_FORMULA_SOURCES[number]
        if number in DUPLICATE_OF:
            row["duplicate_of"] = DUPLICATE_OF[number]
        row["row_sha256"] = row_sha256(row)
        rows.append(row)
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(canonical_json(row) + "\n")


def build_manifest(rows: list[dict[str, Any]], jsonl_path: Path) -> dict[str, Any]:
    leaves = [row["row_sha256"] for row in rows]
    source_hashes = {name: file_sha256(ROOT / name) for name in SOURCE_FILES}
    payload = {
        "generator": "tools/build_verification_bundle.py",
        "generator_version": GENERATOR_VERSION,
        "laboratory_version": laboratory_version(),
        "source_commit": SOURCE_COMMIT,
        "source_commit_note": (
            "source_commit is the main commit this laboratory branch started from. "
            "source_file_sha256 identifies the evaluator and manifest files actually read."
        ),
        "source_file_sha256": source_hashes,
        "equation_count": len(rows),
        "physical_validity": "NOT_VERIFIED",
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "verifiable_means": (
            "numerical reproducibility of the recorded expected values; "
            "not physical correctness"
        ),
        "reproduced_means": "numerical reproducibility only",
        "atol": "1e-11",
        "rtol": "1e-11",
        "tolerance_reason": TOLERANCE_REASON,
        "significant_digits": SIGNIFICANT_DIGITS,
        "canonical_json": "UTF-8, sort_keys=True, separators=(',', ':'), ensure_ascii=False",
        "merkle_rule": MERKLE_RULE,
        "merkle_root": merkle_root(leaves),
        "files": [
            {
                "path": "verification/equations_11111_verification.jsonl",
                "pages_path": "docs/verification/equations_11111_verification.jsonl",
                "sha256": file_sha256(jsonl_path),
                "rows": len(rows),
                "bytes": jsonl_path.stat().st_size,
            }
        ],
        "pages": {
            "jsonl": (
                "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/"
                "verification/equations_11111_verification.jsonl"
            ),
            "manifest": (
                "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/"
                "verification/manifest.json"
            ),
            "catalog_manifest": (
                "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/"
                "equations_11111_manifest.json"
            ),
        },
    }
    return payload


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


def _digest_entries(rows: list[dict[str, Any]], start: int, end: int) -> list[dict[str, str]]:
    return [{"id": row["id"], "canonical": row["canonical"]} for row in rows[start - 1 : end]]


def build_numeric_digests(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Pin the 14 spec-bound digests from each row's published canonical string."""
    payload = {
        "num_points": SPEC.num_points,
        "rounding": "10 significant digits, round-half-even, abs(x)<1e-12 -> 0, -0.0 -> 0.0",
        "digest_payload": (
            'canonical JSON of {"spec": asdict(SPEC), "expected": '
            '[{"id": row["id"], "canonical": row["canonical"]}, ...]}; '
            "the digest consumes the published 10-digit canonical string, not expected_value"
        ),
        "spec": spec_payload(SPEC),
        "physical_validity": "NOT_VERIFIED",
        "whole_set": {
            "range": ["eq1", "eq11111"],
            "num_points": SPEC.num_points,
            "digest": digest_sha256(_digest_entries(rows, 1, 11111)),
        },
        "tiers": [
            {
                "id": "base",
                "range": ["eq1", "eq111"],
                "num_points": SPEC.num_points,
                "digest": digest_sha256(_digest_entries(rows, 1, 111)),
            },
            {
                "id": "corrections",
                "range": ["eq112", "eq11111"],
                "num_points": SPEC.num_points,
                "digest": digest_sha256(_digest_entries(rows, 112, 11111)),
            },
        ],
        "families": [
            {
                "id": family_id,
                "range": [f"eq{start}", f"eq{end}"],
                "num_points": SPEC.num_points,
                "digest": digest_sha256(_digest_entries(rows, start, end)),
            }
            for family_id, start, end in FAMILY_RANGES
        ],
    }
    return payload


def write_outputs() -> dict[str, Any]:
    rows = build_rows()
    if len(rows) != EQUATION_COUNT:
        raise SystemExit(f"expected {EQUATION_COUNT} rows, got {len(rows)}")
    jsonl_path = BUNDLE_DIR / JSONL_NAME
    write_jsonl(jsonl_path, rows)
    manifest = build_manifest(rows, jsonl_path)
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    (BUNDLE_DIR / MANIFEST_NAME).write_text(manifest_text, encoding="utf-8")
    digest_text = json.dumps(build_numeric_digests(rows), ensure_ascii=False, indent=2) + "\n"
    (BUNDLE_DIR / "numeric_digests_n2000.json").write_text(digest_text, encoding="utf-8")
    DOCS_BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_BUNDLE_DIR / JSONL_NAME).write_bytes(jsonl_path.read_bytes())
    (DOCS_BUNDLE_DIR / MANIFEST_NAME).write_text(manifest_text, encoding="utf-8")
    (DOCS_BUNDLE_DIR / "numeric_digests_n2000.json").write_text(digest_text, encoding="utf-8")
    catalog = (ROOT / "equations_11111_manifest.json").read_bytes()
    (ROOT / "docs" / "equations_11111_manifest.json").write_bytes(catalog)
    return manifest


if __name__ == "__main__":
    written = write_outputs()
    print(
        f"rows={written['equation_count']} merkle_root={written['merkle_root']} "
        f"sha256={written['files'][0]['sha256']} bytes={written['files'][0]['bytes']}"
    )
