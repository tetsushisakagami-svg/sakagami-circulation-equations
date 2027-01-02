#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阪上循環方程式群 11^111 遅延記号補正格子（Verification Laboratory v4.102）

4層の認識論ラベル:
    eq1–eq8       : 観測・数値検算対象
    eq9–eq111     : 仮説 / HYPOTHESIS。physical_validity は NOT_VERIFIED。
    eq112–eq11111 : 仮説。11 補正族 × 1000 モードの物質化済み参照部分集合。
    11^111 格子   : 仮説。materialization_mode = LAZY_SYMBOLIC_BIGINT_BIJECTION。

格子の濃度は厳密に 11**111 であり、十進 116 桁、およそ 3.93 × 10^115 である。
これは観測可能な宇宙の原子数 ~10^80 を大きく上回るため、全状態の列挙は
物理的に不可能である。本モジュールは全状態を保存せず、任意精度整数と
111 桁の base-11 座標のあいだの O(111) 全単射と、有界な閉形式評価器だけを提供する。

物理法則・独立再現・査読・リーマン予想の証明ではない。
過去記録 0.81649658（RESOLVED_INPUT_ERROR）は保持する。
ALL_GREEN / 111% を合格の実測として用いない。

全単射:
    index ∈ [0, 11**111 - 1]
    digits = (d_0, ..., d_110) ∈ {0..10}^111
    index = Σ_{k=0}^{110} d_k * 11^k
    d_k は低位座標（least-significant digit first）。

物質化済み eq112–eq11111 の埋め込み（単射）:
    N = 112..11111
    offset = N - 112
    f = offset // 1000          # 0..10
    m = offset %  1000          # 0..999
    d_0 = f
    m を 3 桁の base-11 で d_1, d_2, d_3 に格納（d_1 が最下位）
    d_4 .. d_110 = 0
    11^3 = 1331 > 999 なので 3 桁で足り、残り座標が 0 かつ復元した m < 1000
    のときだけ eq 番号へ戻せる。

実行:
    python sakagami_equations_11_pow_111.py
    python sakagami_equations_11_pow_111.py --json
    python sakagami_equations_11_pow_111.py --index 0
    python sakagami_equations_11_pow_111.py --write-manifest
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from sakagami_equations import CORE_VERSION, PHYSICAL_FLOOR
from sakagami_equations_111 import (
    CORE_LABEL,
    DEFAULT_NUM_POINTS,
    HYPOTHESIS_LABEL,
    HYPOTHESIS_LABEL_EN,
    PHYSICAL_VALIDITY,
)
from sakagami_equations_11111 import (
    CORRECTION_FAMILIES,
    CORRECTION_START,
    FAMILY_COUNT,
    MODES_PER_FAMILY,
    _EvalContext,
    _apply_correction,
    decode_lattice,
    evaluate_equation as evaluate_equation_11111,
)

LABORATORY_VERSION = "4.102"
DIGEST_LABORATORY_VERSION = "3.900"
CATALOG_VERSION = "2.500"
CORRECTION_BASE = 11
LATTICE_DIMENSION = 111
TOTAL_MODES = 11 ** 111
TOTAL_MODES_STR = str(11 ** 111)
SCIENTIFIC_ORDER_OF_MAGNITUDE = 115
DECIMAL_DIGIT_COUNT = 116
MATERIALIZED_CORRECTION_COUNT = 11000
MATERIALIZED_EQ_END = 11111
BASE11_ALPHABET = "0123456789A"
BASE11_WIDTH = 111
MODE_EMBED_WIDTH = 3
MATERIALIZATION_MODE = "LAZY_SYMBOLIC_BIGINT_BIJECTION"
MANIFEST_PATH = Path(__file__).resolve().parent / "equations_11_pow_111_manifest.json"
DIGEST_FORMAT = "structural-v1-canonical-json"
GEOMETRIC_RATIO_NOTE = "w_k = 2^{-k} / (k+1) for slot k = 0..110"
EVAL_AMPLITUDE = 1.0e-3
RESIDUAL_ABS_BOUND = 2.0e-3
OBSERVABLE_UNIVERSE_ATOMS_ORDER = 80

HISTORY_RECORD = {
    "value": 0.81649658,
    "status": "RESOLVED_INPUT_ERROR",
    "note": "sqrt3 was checked as sqrt2; record kept",
}

if CORRECTION_BASE != FAMILY_COUNT:
    raise RuntimeError("lattice base must match the 11 correction families")
if len(CORRECTION_FAMILIES) != CORRECTION_BASE:
    raise RuntimeError("correction family metadata drifted from base 11")
if TOTAL_MODES != CORRECTION_BASE ** LATTICE_DIMENSION:
    raise RuntimeError("TOTAL_MODES must equal 11**111")
if len(TOTAL_MODES_STR) != DECIMAL_DIGIT_COUNT:
    raise RuntimeError("11**111 must have 116 decimal digits")
if CORRECTION_BASE ** MODE_EMBED_WIDTH <= MODES_PER_FAMILY - 1:
    raise RuntimeError("three base-11 digits must cover modes 0..999")

SLOT_WEIGHTS: tuple[float, ...] = tuple(
    (0.5 ** slot) / float(slot + 1) for slot in range(LATTICE_DIMENSION)
)
ENVELOPE_WEIGHT_SUM = float(sum(SLOT_WEIGHTS))

_CONTEXT_CACHE: dict[int, _EvalContext] = {}


def _require_plain_int(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a plain int")
    return value


def _require_index(index: Any) -> int:
    number = _require_plain_int("index", index)
    if number < 0 or number >= TOTAL_MODES:
        raise ValueError(f"index must satisfy 0 <= index < 11**111")
    return number


def _require_digit(name: str, value: Any) -> int:
    digit = _require_plain_int(name, value)
    if digit < 0 or digit >= CORRECTION_BASE:
        raise ValueError(f"{name} must satisfy 0 <= digit < 11")
    return digit


def _require_num_points(value: Any) -> int:
    number = _require_plain_int("num_points", value)
    if number < 3:
        raise ValueError("num_points must be >= 3")
    return number


def _finite_result(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite, got {value}")
    return number


def index_to_mode_tuple(index: int) -> tuple[int, ...]:
    """Decode a lattice index into the 111-tuple (d_0, ..., d_110)."""
    remaining = _require_index(index)
    digits = [0] * LATTICE_DIMENSION
    for slot in range(LATTICE_DIMENSION):
        remaining, digits[slot] = divmod(remaining, CORRECTION_BASE)
    if remaining != 0:
        raise RuntimeError("index decoding left a non-zero remainder")
    return tuple(digits)


def mode_tuple_to_index(digits: Sequence[int]) -> int:
    """Encode a 111-tuple in {0..10}^111 as a lattice index."""
    if isinstance(digits, (str, bytes, bytearray)) or not isinstance(digits, Sequence):
        raise TypeError("digits must be a sequence of 111 ints")
    if len(digits) != LATTICE_DIMENSION:
        raise ValueError("digits must contain exactly 111 coordinates")
    index = 0
    place = 1
    for slot, raw in enumerate(digits):
        digit = _require_digit(f"digits[{slot}]", raw)
        index += digit * place
        place *= CORRECTION_BASE
    if index >= TOTAL_MODES:
        raise RuntimeError("encoded index escaped the lattice range")
    return index


def index_to_base11_str(index: int) -> str:
    """Return the canonical 111-character base-11 string, most-significant digit first."""
    digits = index_to_mode_tuple(index)
    chars = [BASE11_ALPHABET[digit] for digit in reversed(digits)]
    text = "".join(chars)
    if len(text) != BASE11_WIDTH:
        raise RuntimeError("canonical base-11 encoding must be 111 characters")
    return text


def base11_str_to_index(s: str) -> int:
    """Decode a canonical 111-character base-11 string using digits 0-9A."""
    if not isinstance(s, str):
        raise TypeError("base-11 id must be a string")
    if len(s) != BASE11_WIDTH:
        raise ValueError("base-11 id must be exactly 111 characters")
    digits_msd_first: list[int] = []
    for offset, char in enumerate(s):
        position = BASE11_ALPHABET.find(char)
        if position < 0:
            raise ValueError(f"base-11 id contains an invalid digit at position {offset}")
        digits_msd_first.append(position)
    digits = tuple(reversed(digits_msd_first))
    return mode_tuple_to_index(digits)


def _encode_mode_base11(mode: int) -> tuple[int, int, int]:
    remaining = mode
    encoded = []
    for _ in range(MODE_EMBED_WIDTH):
        remaining, digit = divmod(remaining, CORRECTION_BASE)
        encoded.append(digit)
    if remaining != 0:
        raise RuntimeError("mode does not fit in three base-11 digits")
    return encoded[0], encoded[1], encoded[2]


def _decode_mode_base11(d1: int, d2: int, d3: int) -> int:
    return d1 + CORRECTION_BASE * d2 + (CORRECTION_BASE ** 2) * d3


def eq11111_id_to_lattice_index(eq_number: int) -> int:
    """Inject eq112..eq11111 into the low coordinates of the 11^111 lattice."""
    number = _require_plain_int("eq_number", eq_number)
    if number < CORRECTION_START or number > MATERIALIZED_EQ_END:
        raise ValueError("eq_number must be in 112..11111")
    decoded = decode_lattice(number)
    family_index = decoded["family_index"]
    mode = decoded["mode"]
    d1, d2, d3 = _encode_mode_base11(mode)
    digits = [0] * LATTICE_DIMENSION
    digits[0] = family_index
    digits[1] = d1
    digits[2] = d2
    digits[3] = d3
    return mode_tuple_to_index(digits)


def lattice_index_to_eq11111_id(index: int) -> int | None:
    """Return the embedded eq112..eq11111 id, or None if the index is outside the slice."""
    digits = index_to_mode_tuple(index)
    if any(digit != 0 for digit in digits[4:]):
        return None
    family_index = digits[0]
    mode = _decode_mode_base11(digits[1], digits[2], digits[3])
    if family_index >= FAMILY_COUNT or mode >= MODES_PER_FAMILY:
        return None
    eq_number = CORRECTION_START + family_index * MODES_PER_FAMILY + mode
    if eq11111_id_to_lattice_index(eq_number) != index:
        raise RuntimeError("embedded slice failed the reverse injection check")
    return eq_number


def _evaluation_context(num_points: int) -> _EvalContext:
    cached = _CONTEXT_CACHE.get(num_points)
    if cached is None:
        cached = _EvalContext(num_points=num_points)
        _CONTEXT_CACHE[num_points] = cached
    return cached


def _num_points_from_state(state: dict | None) -> int:
    if state is None:
        return DEFAULT_NUM_POINTS
    if not isinstance(state, dict):
        raise TypeError("state must be a dict or None")
    unknown = sorted(key for key in state if key != "num_points")
    if unknown:
        raise ValueError(f"unexpected state keys: {', '.join(unknown)}")
    if "num_points" not in state:
        return DEFAULT_NUM_POINTS
    return _require_num_points(state["num_points"])


def _family_histogram(digits: Sequence[int]) -> dict[str, int]:
    counts = {family["id"]: 0 for family in CORRECTION_FAMILIES}
    for digit in digits:
        counts[CORRECTION_FAMILIES[digit]["id"]] += 1
    if sum(counts.values()) != LATTICE_DIMENSION:
        raise RuntimeError("family histogram must sum to 111")
    return counts


def _dominant_family(histogram: dict[str, int]) -> str:
    best_id = CORRECTION_FAMILIES[0]["id"]
    best_count = -1
    for family in CORRECTION_FAMILIES:
        count = histogram[family["id"]]
        if count > best_count:
            best_count = count
            best_id = family["id"]
    return best_id


def evaluate_lattice_mode(index: int, state: dict | None = None) -> dict[str, Any]:
    """Evaluate one lattice state with a bounded O(111) closed-form envelope."""
    lattice_index = _require_index(index)
    num_points = _num_points_from_state(state)
    digits = index_to_mode_tuple(lattice_index)
    ctx = _evaluation_context(num_points)
    invariants = ctx.invariants()
    residual = 0.0
    for slot, family_index in enumerate(digits):
        mode = slot % MODES_PER_FAMILY
        base_number = 1 + (slot % 111)
        base = ctx.base_value(base_number)
        corrected = _apply_correction(family_index, mode, base, invariants)
        delta = _finite_result("slot_delta", corrected - base)
        signal = math.tanh(delta)
        contribution = SLOT_WEIGHTS[slot] * EVAL_AMPLITUDE * signal
        residual = _finite_result("residual", residual + contribution)
    if abs(residual) > RESIDUAL_ABS_BOUND:
        raise ValueError(f"lattice residual exceeded bound: {residual}")
    eq8 = _finite_result("eq8", invariants["eq8"])
    value = _finite_result("value", eq8 + residual)
    histogram = _family_histogram(digits)
    embedded = lattice_index_to_eq11111_id(lattice_index)
    payload = {
        "index": lattice_index,
        "index_str": str(lattice_index),
        "base11_id": index_to_base11_str(lattice_index),
        "digits": list(digits),
        "family_histogram": histogram,
        "dominant_family": _dominant_family(histogram),
        "epistemic_label": HYPOTHESIS_LABEL,
        "epistemic_label_en": HYPOTHESIS_LABEL_EN,
        "physical_validity": PHYSICAL_VALIDITY,
        "materialization_mode": MATERIALIZATION_MODE,
        "embedded_eq11111_id": embedded,
        "value": value,
        "residual": residual,
        "eq8": eq8,
        "envelope_weight_sum": ENVELOPE_WEIGHT_SUM,
        "residual_abs_bound": RESIDUAL_ABS_BOUND,
        "finite": True,
        "num_points": num_points,
        "laboratory_version": LABORATORY_VERSION,
        "catalog_version": CATALOG_VERSION,
    }
    if embedded is not None:
        payload["embedded_eq11111_value"] = _finite_result(
            "embedded_eq11111_value",
            evaluate_equation_11111(embedded, context=ctx),
        )
    dumped = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    if "ALL_GREEN" in dumped or "111%" in dumped:
        raise RuntimeError("evaluation must not hardcode ALL_GREEN or 111% claims")
    return payload


def _required_sample_indices() -> list[int]:
    indices = [0, TOTAL_MODES - 1]
    indices.extend(CORRECTION_BASE ** power for power in range(LATTICE_DIMENSION))
    indices.append(eq11111_id_to_lattice_index(CORRECTION_START))
    indices.append(eq11111_id_to_lattice_index(MATERIALIZED_EQ_END))
    unique: list[int] = []
    seen: set[int] = set()
    for index in indices:
        if index not in seen:
            seen.add(index)
            unique.append(index)
    return unique


def _deterministic_lattice_index(seed: int, counter: int) -> int:
    seed_value = _require_plain_int("seed", seed)
    counter_value = _require_plain_int("counter", counter)
    nbytes = 64
    blocks = bytearray()
    block = 0
    while len(blocks) < nbytes:
        payload = (
            f"sakagami-11pow111-sample:{seed_value}:{counter_value}:{block}"
        ).encode("utf-8")
        blocks.extend(hashlib.sha256(payload).digest())
        block += 1
    raw = int.from_bytes(bytes(blocks[:nbytes]), "big")
    return raw % TOTAL_MODES


def sample_lattice_modes(count: int = 111, seed: int = 11111) -> list[dict[str, Any]]:
    """Return a deterministic stratified sample of lattice evaluations.

    The required anchors (0, 11**111-1, powers of 11, embedded eq112 and
    eq11111) are always included. ``count`` is the minimum sample size.
    """
    sample_count = _require_plain_int("count", count)
    seed_value = _require_plain_int("seed", seed)
    if sample_count < 1:
        raise ValueError("count must be >= 1")
    indices = _required_sample_indices()
    seen = set(indices)
    counter = 0
    target = max(sample_count, len(indices))
    while len(indices) < target:
        candidate = _deterministic_lattice_index(seed_value, counter)
        counter += 1
        if candidate in seen:
            continue
        seen.add(candidate)
        indices.append(candidate)
        if counter > target * 16 + 1024:
            raise RuntimeError("deterministic sampler failed to fill unique indices")
    return [evaluate_lattice_mode(index) for index in indices]


def lattice_spec() -> dict[str, Any]:
    return {
        "correction_base": CORRECTION_BASE,
        "lattice_dimension": LATTICE_DIMENSION,
        "total_modes_str": TOTAL_MODES_STR,
        "decimal_digit_count": DECIMAL_DIGIT_COUNT,
        "scientific_order_of_magnitude": SCIENTIFIC_ORDER_OF_MAGNITUDE,
        "index_domain": "0 <= index < 11**111",
        "digit_domain": "{0..10}^111",
        "place_value": "index = sum_{k=0}^{110} d_k * 11^k",
        "tuple_endianness": "least-significant digit first: digits[0] is d_0",
        "base11_string": (
            "canonical 111-character string, most-significant digit first, "
            "alphabet 0123456789A"
        ),
        "materialization_mode": MATERIALIZATION_MODE,
        "enumeration": (
            "11**111 is approximately 3.93e115 and exceeds the ~1e80 atoms in "
            "the observable universe, so exhaustive enumeration is physically "
            "impossible. The lattice is an exact O(111) on-demand BigInt "
            "bijection plus a bounded closed-form evaluator."
        ),
        "observable_universe_atoms_order": OBSERVABLE_UNIVERSE_ATOMS_ORDER,
        "complexity": "O(111) encode/decode and O(111) evaluation",
    }


def embedding_spec() -> dict[str, Any]:
    return {
        "source_range": [CORRECTION_START, MATERIALIZED_EQ_END],
        "source_count": MATERIALIZED_CORRECTION_COUNT,
        "family_slot": 0,
        "mode_slots": [1, 2, 3],
        "mode_encoding": "m = d_1 + 11*d_2 + 121*d_3 with m in 0..999",
        "unused_slots": "d_4 .. d_110 remain 0",
        "injective": True,
        "reverse": (
            "return eq id only when d_4..d_110 are 0 and decoded mode is < 1000; "
            "otherwise None"
        ),
        "identity": (
            "eq N in 112..11111 maps to family f=offset//1000 in slot 0 and "
            "mode m=offset%1000 in base-11 slots 1..3"
        ),
    }


def family_manifest_rows() -> list[dict[str, Any]]:
    rows = []
    for index, family in enumerate(CORRECTION_FAMILIES):
        rows.append({
            "id": family["id"],
            "name_ja": family["name_ja"],
            "name_en": family["name_en"],
            "category": family["category"],
            "family_index": index,
            "digit": index,
        })
    return rows


def structural_manifest_payload() -> dict[str, Any]:
    """Canonical structural metadata hashed into the portable manifest digest."""
    return {
        "name": "sakagami-circulation-equations-11-pow-111",
        "laboratory_version": DIGEST_LABORATORY_VERSION,
        "catalog_version": CATALOG_VERSION,
        "core_version": CORE_VERSION,
        "correction_base": CORRECTION_BASE,
        "lattice_dimension": LATTICE_DIMENSION,
        "total_modes_str": TOTAL_MODES_STR,
        "decimal_digit_count": DECIMAL_DIGIT_COUNT,
        "scientific_order_of_magnitude": SCIENTIFIC_ORDER_OF_MAGNITUDE,
        "materialization_mode": MATERIALIZATION_MODE,
        "epistemic_label": HYPOTHESIS_LABEL,
        "epistemic_label_en": HYPOTHESIS_LABEL_EN,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "lattice": lattice_spec(),
        "embedding": embedding_spec(),
        "families": family_manifest_rows(),
        "evaluator": {
            "kind": "bounded-closed-form-envelope",
            "slot_weight": GEOMETRIC_RATIO_NOTE,
            "amplitude": "1e-3",
            "signal": "tanh(family_correction - base)",
            "residual_abs_bound": "2e-3",
            "reuse": "CORRECTION_FAMILIES and _apply_correction from sakagami_equations_11111.py",
        },
        "epistemic_policy": {
            "eq1_eq8": CORE_LABEL,
            "eq9_eq111": HYPOTHESIS_LABEL,
            "eq112_eq11111": HYPOTHESIS_LABEL,
            "lattice_11_pow_111": HYPOTHESIS_LABEL,
            "eq112_eq11111_note": "materialized canonical subset of 11 families x 1000 modes",
            "lattice_note": (
                "11^111 states are hypotheses with materialization_mode "
                "LAZY_SYMBOLIC_BIGINT_BIJECTION. Finite evaluations are not "
                "physical validation."
            ),
        },
        "history": [dict(HISTORY_RECORD)],
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": "normalization so that eq8 = 1; geometric origin unconfirmed",
        "digest_format": DIGEST_FORMAT,
        "computability_boundary": (
            "Do not attempt to materialize 11**111 catalog rows. Address states "
            "by BigInt index or 111-tuple and evaluate on demand."
        ),
    }


def catalog_digest() -> str:
    """SHA-256 of canonical structural metadata. Independent of float evaluation."""
    blob = json.dumps(
        structural_manifest_payload(),
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def runtime_evaluation_digest(
    count: int = 111,
    seed: int = 11111,
    num_points: int = DEFAULT_NUM_POINTS,
) -> str:
    """Runtime-only SHA-256 of sampled finite evaluations. Not pinned in git."""
    points = _require_num_points(num_points)
    hasher = hashlib.sha256()
    hasher.update(
        f"sakagami-11pow111-runtime-v{CATALOG_VERSION}-points{points}-seed{seed}\n".encode(
            "utf-8"
        )
    )
    for row in sample_lattice_modes(count=count, seed=seed):
        evaluated = evaluate_lattice_mode(int(row["index"]), state={"num_points": points})
        hasher.update(
            f"{evaluated['index_str']}:{evaluated['base11_id']}:"
            f"{evaluated['value'].hex()}:{evaluated['residual'].hex()}\n".encode("utf-8")
        )
    return hasher.hexdigest()


def representative_structural_samples() -> list[dict[str, Any]]:
    samples = []
    for label, index in (
        ("zero", 0),
        ("one", 1),
        ("power_11_55", CORRECTION_BASE ** 55),
        ("max", TOTAL_MODES - 1),
        ("embedded_eq112", eq11111_id_to_lattice_index(112)),
        ("embedded_eq11111", eq11111_id_to_lattice_index(11111)),
    ):
        samples.append({
            "label": label,
            "index_str": str(index),
            "base11_id": index_to_base11_str(index),
            "digits": list(index_to_mode_tuple(index)),
            "embedded_eq11111_id": lattice_index_to_eq11111_id(index),
            "epistemic_label": HYPOTHESIS_LABEL,
            "physical_validity": PHYSICAL_VALIDITY,
            "materialization_mode": MATERIALIZATION_MODE,
        })
    return samples


def export_manifest() -> dict[str, Any]:
    """Return compact machine-readable metadata. No 11**111 dump is produced."""
    payload = structural_manifest_payload()
    payload["laboratory_version"] = LABORATORY_VERSION
    payload["digest_laboratory_version"] = DIGEST_LABORATORY_VERSION
    payload["catalog_digest_sha256"] = catalog_digest()
    payload["digest_fields"] = "structural_manifest_payload"
    payload["samples"] = representative_structural_samples()
    payload["note"] = (
        "This manifest stores structural metadata and a SHA-256 of that structure. "
        "It does not store 11**111 evaluations. Runtime numeric digests are "
        "computed on demand and are not pinned here. Lattice states remain hypotheses."
    )
    return payload


def summarize_lattice(
    *,
    include_runtime_digest: bool = True,
    sample_count: int = 111,
    seed: int = 11111,
    num_points: int = DEFAULT_NUM_POINTS,
) -> dict[str, Any]:
    samples = sample_lattice_modes(count=sample_count, seed=seed)
    finite_count = 0
    for row in samples:
        evaluated = evaluate_lattice_mode(int(row["index"]), state={"num_points": num_points})
        if evaluated["finite"] and math.isfinite(evaluated["value"]):
            finite_count += 1
    payload = {
        **structural_manifest_payload(),
        "laboratory_version": LABORATORY_VERSION,
        "digest_laboratory_version": DIGEST_LABORATORY_VERSION,
        "catalog_digest_sha256": catalog_digest(),
        "sample_count": len(samples),
        "finite_count": finite_count,
        "physical_floor": PHYSICAL_FLOOR,
        "note": (
            "Distinguish 観測・推論・仮説・比喩. "
            "Hardcoded pass labels and percentage claims are not live measurements. "
            "11**111 states cannot be enumerated."
        ),
    }
    if include_runtime_digest:
        payload["runtime_evaluation_digest_sha256"] = runtime_evaluation_digest(
            count=sample_count,
            seed=seed,
            num_points=num_points,
        )
    dumped = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    if "ALL_GREEN" in dumped or "111%" in dumped:
        raise RuntimeError("summary must not hardcode ALL_GREEN or 111% claims")
    return payload


def write_json(path: Path | str, payload: dict[str, Any]) -> Path:
    target = Path(path)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def write_manifest(path: Path | None = None) -> Path:
    return write_json(path if path is not None else MANIFEST_PATH, export_manifest())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--index", type=str, default=None)
    parser.add_argument("--eq", type=int, default=None)
    parser.add_argument("--sample", type=int, default=None)
    parser.add_argument("--seed", type=int, default=11111)
    parser.add_argument("--points", type=int, default=DEFAULT_NUM_POINTS)
    parser.add_argument("--write-manifest", action="store_true")
    args = parser.parse_args(argv)
    try:
        points = _require_num_points(args.points)
        if args.write_manifest:
            path = write_manifest()
            print(f"wrote {path}")
            return 0
        if args.eq is not None:
            index = eq11111_id_to_lattice_index(args.eq)
            payload = evaluate_lattice_mode(index, state={"num_points": points})
            if args.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(f"eq{args.eq} -> index {payload['index_str']}")
                print(f"value={payload['value']} residual={payload['residual']}")
                print(
                    f"label={payload['epistemic_label']} "
                    f"physical_validity={payload['physical_validity']}"
                )
            return 0
        if args.index is not None:
            text = args.index.strip()
            if text.lower().startswith("0x"):
                raise ValueError("index must be a decimal integer or 111-character base-11 id")
            if text.isdigit():
                index = int(text)
            elif len(text) == BASE11_WIDTH and all(char in BASE11_ALPHABET for char in text):
                index = base11_str_to_index(text)
            else:
                raise ValueError("index must be a decimal integer or 111-character base-11 id")
            payload = evaluate_lattice_mode(index, state={"num_points": points})
            if args.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(f"index={payload['index_str']}")
                print(f"base11_id={payload['base11_id']}")
                print(f"value={payload['value']} residual={payload['residual']}")
                print(
                    f"label={payload['epistemic_label']} "
                    f"physical_validity={payload['physical_validity']} "
                    f"materialization_mode={payload['materialization_mode']}"
                )
            return 0
        if args.sample is not None:
            rows = sample_lattice_modes(count=args.sample, seed=args.seed)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(f"samples={len(rows)} seed={args.seed}")
                for row in rows:
                    print(
                        f"{row['index_str']}: value={row['value']} "
                        f"dominant={row['dominant_family']}"
                    )
            return 0 if all(row["finite"] for row in rows) else 1
        summary = summarize_lattice(num_points=points)
        dumped = json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False)
        if args.json:
            print(dumped)
        else:
            print(f"阪上循環方程式群 11^111 補正格子 laboratory v{LABORATORY_VERSION}")
            print("格子状態は仮説。physical_validity=NOT_VERIFIED。全列挙は不可能。")
            print(f"total_modes={TOTAL_MODES_STR}")
            print(f"decimal_digit_count={DECIMAL_DIGIT_COUNT}")
            print(f"materialization_mode={MATERIALIZATION_MODE}")
            print(f"catalog_digest_sha256={summary['catalog_digest_sha256']}")
            print(
                "runtime_evaluation_digest_sha256="
                f"{summary['runtime_evaluation_digest_sha256']}"
            )
            print(f"sample_count={summary['sample_count']} finite_count={summary['finite_count']}")
        return 0 if summary["finite_count"] == summary["sample_count"] else 1
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
