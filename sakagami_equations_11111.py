#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阪上循環方程式群 11111式 仮説補正カタログ（Verification Laboratory v4.106）

eq1–eq8     : 主要8式。選択した入力についての数値検算対象。
eq9–eq111   : 111式カタログの補講仮説。仮説 / HYPOTHESIS。
eq112–eq11111: 111式基盤と主要8式不変量に対する決定論的な補正・拡張仮説。
               すべて 仮説 / HYPOTHESIS。physical_validity は NOT_VERIFIED。

このモジュールは数値評価器とコンパクトなマニフェストを提供する。
物理法則・独立再現・査読の証明ではない。
第8式が 1 に近いのは c_bias = 1/(6*sqrt(3)) による正規化の結果である。
過去記録 0.81649658（RESOLVED_INPUT_ERROR）は保持する。

格子の全単射:
    N = 112..11111 について
    offset = N - 112
    family_index = offset // 1000   (0..10)
    mode         = offset %  1000   (0..999)
    11 補正族 × 1000 モード = 11000 式。

実行:
    python sakagami_equations_11111.py
    python sakagami_equations_11111.py --json
    python sakagami_equations_11111.py --equation eq11111
    python sakagami_equations_11111.py --range 112 130
    python sakagami_equations_11111.py --export-json /path/to/out.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

from sakagami_equations import CORE_VERSION, PHYSICAL_FLOOR
from sakagami_equations_111 import (
    CORE_LABEL,
    CORE_LABEL_EN,
    DEFAULT_NUM_POINTS,
    FAMILY_INFO,
    HYPOTHESIS_LABEL,
    HYPOTHESIS_LABEL_EN,
    PHYSICAL_VALIDITY,
    evaluate_equation as evaluate_equation_111,
    get_equation as get_equation_111,
    list_equations as list_equations_111,
)
from sakagami_equations_extension import EXTENSION_VERSION

LABORATORY_VERSION = "4.106"
CATALOG_VERSION = "2.400"
EQUATION_COUNT = 11111
BASE_EQUATION_COUNT = 111
CORE_EQUATION_COUNT = 8
BASE_HYPOTHESIS_COUNT = 103
CORRECTION_EQUATION_COUNT = 11000
HYPOTHESIS_EQUATION_COUNT = 11103
CORRECTION_START = 112
FAMILY_COUNT = 11
MODES_PER_FAMILY = 1000
MANIFEST_PATH = Path(__file__).resolve().parent / "equations_11111_manifest.json"
HIERARCHY_INDEX_PATH = Path(__file__).resolve().parent / "equations_11111_hierarchy.json"
DIGEST_FORMAT = "structural-v1-canonical-json"
DIGEST_SIGNIFICANT_DIGITS = 10
DIGEST_ZERO_EPS = 1e-12
STRUCTURAL_DIGEST_FIELDS = (
    "id",
    "number",
    "name_ja",
    "name_en",
    "family",
    "category",
    "base_equation",
    "formula",
    "epistemic_label",
    "physical_validity",
)

PHI = (1.0 + math.sqrt(5.0)) / 2.0
C_BIAS = 1.0 / (6.0 * math.sqrt(3.0))
SQRT3 = math.sqrt(3.0)

HISTORY_RECORD = {
    "value": 0.81649658,
    "status": "RESOLVED_INPUT_ERROR",
    "note": "sqrt3 was checked as sqrt2; record kept",
}

CORRECTION_FAMILIES: tuple[dict[str, str], ...] = (
    {
        "id": "additive_mode",
        "name_ja": "加算モード補正",
        "name_en": "Additive mode correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "multiplicative_damped",
        "name_ja": "乗法減衰補正",
        "name_en": "Multiplicative damped correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "golden_blend",
        "name_ja": "黄金比ブレンド補正",
        "name_en": "Golden-ratio blend correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "bias_sensitivity",
        "name_ja": "c_bias 感度補正",
        "name_en": "c_bias sensitivity correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "harmonic_mode",
        "name_ja": "調和モード補正",
        "name_en": "Harmonic mode correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "eq8_residual",
        "name_ja": "第8式残差補正",
        "name_en": "Equation-8 residual correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "phase_rotation",
        "name_ja": "位相回転補正",
        "name_en": "Phase-rotation correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "fibonacci_scale",
        "name_ja": "フィボナッチ尺度補正",
        "name_en": "Fibonacci-scale correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "core_mix",
        "name_ja": "主要8式混合補正",
        "name_en": "Major-8 mixture correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "grid_decay",
        "name_ja": "格子減衰補正",
        "name_en": "Grid-decay correction",
        "category": "correction_hypothesis",
    },
    {
        "id": "composite_clip",
        "name_ja": "複合クリップ補正",
        "name_en": "Composite clipped correction",
        "category": "correction_hypothesis",
    },
)

if len(CORRECTION_FAMILIES) != FAMILY_COUNT:
    raise RuntimeError("correction family count must be 11")
if FAMILY_COUNT * MODES_PER_FAMILY != CORRECTION_EQUATION_COUNT:
    raise RuntimeError("11 families x 1000 modes must equal 11000")
if CORRECTION_START + CORRECTION_EQUATION_COUNT - 1 != EQUATION_COUNT:
    raise RuntimeError("correction range must end at eq11111")


def _require_finite(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite, got {value}")
    return number


def _require_int(name: str, value: Any, minimum: int | None = None, maximum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return value


def _finite_result(value: Any) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"evaluator produced a non-finite value: {value}")
    return number


def _safe_div(numerator: float, denominator: float) -> float:
    denom = denominator if abs(denominator) >= PHYSICAL_FLOOR else math.copysign(PHYSICAL_FLOOR, denominator or 1.0)
    return numerator / denom


def _normalize_equation_key(eq_id: str | int) -> int:
    if isinstance(eq_id, bool):
        raise ValueError("equation id must be eq1..eq11111 or an integer 1..11111")
    if isinstance(eq_id, int):
        number = eq_id
    elif isinstance(eq_id, str):
        text = eq_id.strip().lower()
        if text.startswith("eq"):
            text = text[2:]
        if not text.isdigit():
            raise ValueError("equation id must be eq1..eq11111 or an integer 1..11111")
        number = int(text)
    else:
        raise ValueError("equation id must be eq1..eq11111 or an integer 1..11111")
    if not 1 <= number <= EQUATION_COUNT:
        raise ValueError("equation id must be eq1..eq11111 or an integer 1..11111")
    return number


def decode_lattice(eq_id: str | int) -> dict[str, Any]:
    """Decode eq112..eq11111 into the 11 x 1000 correction lattice."""
    number = _normalize_equation_key(eq_id)
    if number < CORRECTION_START:
        raise ValueError("lattice decoding applies to eq112..eq11111")
    offset = number - CORRECTION_START
    family_index = offset // MODES_PER_FAMILY
    mode = offset % MODES_PER_FAMILY
    base_number = 1 + (mode % BASE_EQUATION_COUNT)
    family = CORRECTION_FAMILIES[family_index]
    return {
        "number": number,
        "offset": offset,
        "family_index": family_index,
        "mode": mode,
        "base_number": base_number,
        "base_equation": f"eq{base_number}",
        "family": family["id"],
        "family_ja": family["name_ja"],
        "family_en": family["name_en"],
        "category": family["category"],
    }


def _mode_parameters(mode: int) -> tuple[float, float, float]:
    t = (mode + 1) / float(MODES_PER_FAMILY)
    phase = 2.0 * math.pi * t
    amplitude = 1.0e-3 * (1.0 + (mode % 17) / 17.0)
    return t, phase, amplitude


def _correction_formula(family_index: int, mode: int, base_number: int, number: int) -> str:
    family_id = CORRECTION_FAMILIES[family_index]["id"]
    prefix = rf"\mathrm{{eq}}_{{{number}}}="
    base = rf"b_{{{base_number}}}"
    amp = rf"\alpha_{{{family_index},{mode}}}"
    phase = rf"\theta_{{{mode}}}"
    templates = {
        "additive_mode": rf"{base}+{amp}\sin({phase})\,c_{{\mathrm{{bias}}}}",
        "multiplicative_damped": rf"{base}\bigl(1+{amp}\cos({phase})\bigr)",
        "golden_blend": rf"(1-{amp}){base}+{amp}\varphi/(1+t_{{{mode}}})",
        "bias_sensitivity": rf"{base}+{amp}\tanh({base})\,c_{{\mathrm{{bias}}}}\cos({phase})",
        "harmonic_mode": rf"{base}+{amp}(\sin^{{2}}{phase}+\cos^{{2}}{phase}-1)+{amp}10^{{-6}}\sin({phase})",
        "eq8_residual": rf"{base}+{amp}\tanh(\mathrm{{eq}}_{{8}}-{base})\sin({phase})",
        "phase_rotation": rf"{base}\cos({amp}{phase})+{amp}\sin({phase})",
        "fibonacci_scale": rf"{base}+{amp}\sin({phase})/\varphi",
        "core_mix": rf"(1-{amp}){base}+{amp}\bar{{b}}_{{1..8}}\cos({phase})",
        "grid_decay": rf"{base}\exp(-{amp} t_{{{mode}}})+{amp}\varepsilon_{{\mathrm{{floor}}}}\sin({phase})",
        "composite_clip": rf"{base}+{amp}\tanh(\mathrm{{eq}}_{{1}}+\mathrm{{eq}}_{{7}}/\sqrt{{3}}-1+c_{{\mathrm{{bias}}}}\sin({phase}))",
    }
    return prefix + templates[family_id]


def _base_record(number: int) -> dict[str, Any]:
    source = get_equation_111(number)
    is_core = number <= CORE_EQUATION_COUNT
    return {
        "id": source["id"],
        "number": source["number"],
        "name_ja": source["name_ja"],
        "name_en": source["name_en"],
        "family": source["family"],
        "family_ja": source["family_ja"],
        "family_en": source["family_en"],
        "category": source["category"],
        "base_equation": source["id"],
        "formula": source["formula"],
        "epistemic_label": CORE_LABEL if is_core else HYPOTHESIS_LABEL,
        "epistemic_label_en": CORE_LABEL_EN if is_core else HYPOTHESIS_LABEL_EN,
        "physical_validity": PHYSICAL_VALIDITY,
        "parameters": list(source.get("parameters", [])),
        "source": source.get("source", "sakagami_equations_111.py"),
        "layer": "core" if is_core else "base_hypothesis",
    }


def _correction_record(number: int) -> dict[str, Any]:
    decoded = decode_lattice(number)
    family_index = decoded["family_index"]
    mode = decoded["mode"]
    base_number = decoded["base_number"]
    family = CORRECTION_FAMILIES[family_index]
    return {
        "id": f"eq{number}",
        "number": number,
        "name_ja": f"{family['name_ja']} モード{mode}（基底 eq{base_number}）",
        "name_en": f"{family['name_en']} mode {mode} of eq{base_number}",
        "family": family["id"],
        "family_ja": family["name_ja"],
        "family_en": family["name_en"],
        "category": family["category"],
        "base_equation": f"eq{base_number}",
        "formula": _correction_formula(family_index, mode, base_number, number),
        "epistemic_label": HYPOTHESIS_LABEL,
        "epistemic_label_en": HYPOTHESIS_LABEL_EN,
        "physical_validity": PHYSICAL_VALIDITY,
        "parameters": [],
        "source": "sakagami_equations_11111.py",
        "layer": "correction_hypothesis",
        "family_index": family_index,
        "mode": mode,
    }


def get_equation(eq_id: str | int) -> dict[str, Any]:
    """Return metadata for one equation in eq1..eq11111."""
    number = _normalize_equation_key(eq_id)
    if number <= BASE_EQUATION_COUNT:
        return _base_record(number)
    return _correction_record(number)


def list_equations() -> list[dict[str, Any]]:
    """Return metadata for eq1..eq11111. Values are omitted."""
    return [get_equation(number) for number in range(1, EQUATION_COUNT + 1)]


def locate_equation(eq_id: str | int) -> dict[str, Any]:
    """Map one equation to exactly one hierarchy place.

    The place is derived from catalog structure only: core / base family /
    correction family / mode. No physical meaning is assigned.
    """
    number = _normalize_equation_key(eq_id)
    record = get_equation(number)
    if number <= CORE_EQUATION_COUNT:
        family_id = "core"
        family_range = list(FAMILY_INFO[family_id]["range"])
        return {
            "id": record["id"],
            "number": number,
            "layer": "core",
            "layer_range": [1, CORE_EQUATION_COUNT],
            "family": family_id,
            "family_ja": FAMILY_INFO[family_id]["name_ja"],
            "family_en": FAMILY_INFO[family_id]["name_en"],
            "family_range": family_range,
            "family_index": None,
            "mode": None,
            "mode_range": None,
            "base_equation": record["base_equation"],
            "path": f"core/{family_id}/eq{number}",
            "epistemic_label": record["epistemic_label"],
            "physical_validity": PHYSICAL_VALIDITY,
        }
    if number <= BASE_EQUATION_COUNT:
        family_id = record["family"]
        family_range = list(FAMILY_INFO[family_id]["range"])
        return {
            "id": record["id"],
            "number": number,
            "layer": "base_hypothesis",
            "layer_range": [CORE_EQUATION_COUNT + 1, BASE_EQUATION_COUNT],
            "family": family_id,
            "family_ja": record["family_ja"],
            "family_en": record["family_en"],
            "family_range": family_range,
            "family_index": None,
            "mode": None,
            "mode_range": None,
            "base_equation": record["base_equation"],
            "path": f"base_hypothesis/{family_id}/eq{number}",
            "epistemic_label": HYPOTHESIS_LABEL,
            "physical_validity": PHYSICAL_VALIDITY,
        }
    decoded = decode_lattice(number)
    family_index = decoded["family_index"]
    start = CORRECTION_START + family_index * MODES_PER_FAMILY
    end = start + MODES_PER_FAMILY - 1
    mode = decoded["mode"]
    return {
        "id": record["id"],
        "number": number,
        "layer": "correction_hypothesis",
        "layer_range": [CORRECTION_START, EQUATION_COUNT],
        "family": decoded["family"],
        "family_ja": decoded["family_ja"],
        "family_en": decoded["family_en"],
        "family_range": [start, end],
        "family_index": family_index,
        "mode": mode,
        "mode_range": [0, MODES_PER_FAMILY - 1],
        "base_equation": decoded["base_equation"],
        "path": (
            f"correction_hypothesis/{decoded['family']}/mode-{mode}/eq{number}"
        ),
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
    }


def hierarchy_index() -> dict[str, Any]:
    """Return a compact machine-readable hierarchy. Does not dump 11111 rows."""
    base_families = []
    for family_id, info in FAMILY_INFO.items():
        start, end = info["range"]
        layer = "core" if family_id == "core" else "base_hypothesis"
        label = CORE_LABEL if family_id == "core" else HYPOTHESIS_LABEL
        base_families.append(
            {
                "id": family_id,
                "name_ja": info["name_ja"],
                "name_en": info["name_en"],
                "layer": layer,
                "range": [start, end],
                "count": end - start + 1,
                "epistemic_label": label,
                "physical_validity": PHYSICAL_VALIDITY,
            }
        )
    correction_families = []
    for index, family in enumerate(CORRECTION_FAMILIES):
        start = CORRECTION_START + index * MODES_PER_FAMILY
        end = start + MODES_PER_FAMILY - 1
        correction_families.append(
            {
                "id": family["id"],
                "name_ja": family["name_ja"],
                "name_en": family["name_en"],
                "layer": "correction_hypothesis",
                "family_index": index,
                "range": [start, end],
                "mode_range": [0, MODES_PER_FAMILY - 1],
                "count": MODES_PER_FAMILY,
                "base_equation_rule": "base_number = 1 + (mode % 111)",
                "epistemic_label": HYPOTHESIS_LABEL,
                "physical_validity": PHYSICAL_VALIDITY,
            }
        )
    core_count = CORE_EQUATION_COUNT
    base_hypothesis_count = BASE_HYPOTHESIS_COUNT
    correction_count = CORRECTION_EQUATION_COUNT
    return {
        "name": "sakagami-circulation-equations-11111-hierarchy",
        "laboratory_version": LABORATORY_VERSION,
        "catalog_version": CATALOG_VERSION,
        "equation_count": EQUATION_COUNT,
        "generated_from": "sakagami_equations_11111.hierarchy_index",
        "materialization": "STRUCTURAL_RANGES_ONLY",
        "full_row_dump": False,
        "counts": {
            "core": core_count,
            "base_hypotheses": base_hypothesis_count,
            "base_catalog": BASE_EQUATION_COUNT,
            "correction_families": FAMILY_COUNT,
            "modes_per_family": MODES_PER_FAMILY,
            "correction_hypotheses": correction_count,
            "hypotheses": HYPOTHESIS_EQUATION_COUNT,
            "total": EQUATION_COUNT,
            "identity": (
                "11111 = 8 core + 103 base hypotheses + "
                "11 correction families x 1000 modes"
            ),
        },
        "bijection": lattice_spec(),
        "layers": [
            {
                "id": "core",
                "range": [1, CORE_EQUATION_COUNT],
                "count": core_count,
                "epistemic_label": CORE_LABEL,
                "physical_validity": PHYSICAL_VALIDITY,
                "families": [row for row in base_families if row["layer"] == "core"],
            },
            {
                "id": "base_hypothesis",
                "range": [CORE_EQUATION_COUNT + 1, BASE_EQUATION_COUNT],
                "count": base_hypothesis_count,
                "epistemic_label": HYPOTHESIS_LABEL,
                "physical_validity": PHYSICAL_VALIDITY,
                "families": [row for row in base_families if row["layer"] == "base_hypothesis"],
            },
            {
                "id": "correction_hypothesis",
                "range": [CORRECTION_START, EQUATION_COUNT],
                "count": correction_count,
                "epistemic_label": HYPOTHESIS_LABEL,
                "physical_validity": PHYSICAL_VALIDITY,
                "families": correction_families,
            },
        ],
        "locate": (
            "Use locate_equation(N). eq1-eq8 -> core; eq9-eq111 -> base family "
            "from FAMILY_INFO; eq112-eq11111 -> family_index=(N-112)//1000, "
            "mode=(N-112)%1000."
        ),
        "epistemic_policy": {
            "eq1_eq8": CORE_LABEL,
            "eq9_eq11111": HYPOTHESIS_LABEL,
            "physical_validity": PHYSICAL_VALIDITY,
            "note": (
                "eq9-eq11111 remain hypotheses. Hierarchy membership is a catalog "
                "address, not a physical-validity claim. A long numerical run does "
                "not increase the validity of these entries."
            ),
        },
        "history": [dict(HISTORY_RECORD)],
        "c_bias_origin": "normalization so that eq8 = 1; geometric origin unconfirmed",
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
    }


def write_hierarchy_index(path: Path | str | None = None) -> Path:
    target = Path(path) if path is not None else HIERARCHY_INDEX_PATH
    target.write_text(
        json.dumps(hierarchy_index(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return target


def family_breakdown() -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in list_equations_111():
        counts[record["family"]] = counts.get(record["family"], 0) + 1
    for family in CORRECTION_FAMILIES:
        counts[family["id"]] = MODES_PER_FAMILY
    return counts


def lattice_spec() -> dict[str, Any]:
    return {
        "bijection": (
            "For N in 112..11111: offset=N-112, family_index=offset//1000, "
            "mode=offset%1000, base_number=1+(mode%111)"
        ),
        "family_count": FAMILY_COUNT,
        "modes_per_family": MODES_PER_FAMILY,
        "correction_start": CORRECTION_START,
        "correction_end": EQUATION_COUNT,
        "correction_count": CORRECTION_EQUATION_COUNT,
        "base_cycle": BASE_EQUATION_COUNT,
    }


class _EvalContext:
    def __init__(self, num_points: int = DEFAULT_NUM_POINTS):
        self.num_points = _require_int("num_points", num_points, minimum=3)
        self._base_values: dict[int, float] = {}
        self._invariants: dict[str, float] | None = None

    def base_value(self, number: int) -> float:
        cached = self._base_values.get(number)
        if cached is None:
            cached = _finite_result(evaluate_equation_111(number, num_points=self.num_points))
            self._base_values[number] = cached
        return cached

    def invariants(self) -> dict[str, float]:
        if self._invariants is None:
            core = [self.base_value(n) for n in range(1, CORE_EQUATION_COUNT + 1)]
            self._invariants = {
                "eq1": core[0],
                "eq7": core[6],
                "eq8": core[7],
                "core_mean": sum(core) / float(CORE_EQUATION_COUNT),
                "phi": PHI,
                "c_bias": C_BIAS,
                "sqrt3": SQRT3,
            }
        return self._invariants


def _apply_correction(family_index: int, mode: int, base_value: float, invariants: dict[str, float]) -> float:
    t, phase, amplitude = _mode_parameters(mode)
    base = _require_finite("base_value", base_value)
    sine = math.sin(phase)
    cosine = math.cos(phase)
    family_id = CORRECTION_FAMILIES[family_index]["id"]

    if family_id == "additive_mode":
        value = base + amplitude * sine * invariants["c_bias"]
    elif family_id == "multiplicative_damped":
        value = base * (1.0 + amplitude * cosine)
    elif family_id == "golden_blend":
        target = _safe_div(invariants["phi"], 1.0 + t)
        value = (1.0 - amplitude) * base + amplitude * target
    elif family_id == "bias_sensitivity":
        value = base + amplitude * math.tanh(base) * invariants["c_bias"] * cosine
    elif family_id == "harmonic_mode":
        trig = sine * sine + cosine * cosine
        value = base + amplitude * (trig - 1.0) + amplitude * 1.0e-6 * sine
    elif family_id == "eq8_residual":
        value = base + amplitude * math.tanh(invariants["eq8"] - base) * sine
    elif family_id == "phase_rotation":
        value = base * math.cos(amplitude * phase) + amplitude * sine
    elif family_id == "fibonacci_scale":
        value = base + amplitude * _safe_div(sine, invariants["phi"])
    elif family_id == "core_mix":
        value = (1.0 - amplitude) * base + amplitude * invariants["core_mean"] * cosine
    elif family_id == "grid_decay":
        value = base * math.exp(-amplitude * t) + amplitude * PHYSICAL_FLOOR * sine
    elif family_id == "composite_clip":
        mix = invariants["eq1"] + _safe_div(invariants["eq7"], invariants["sqrt3"]) - 1.0
        mix += invariants["c_bias"] * sine
        value = base + amplitude * math.tanh(mix)
    else:
        raise ValueError(f"unknown correction family: {family_id}")
    return _finite_result(value)


def evaluate_equation(
    eq_id: str | int,
    *,
    num_points: int = DEFAULT_NUM_POINTS,
    context: _EvalContext | None = None,
    **params: Any,
) -> float:
    """Evaluate one equation and return a finite float."""
    number = _normalize_equation_key(eq_id)
    ctx = context if context is not None else _EvalContext(num_points=num_points)
    if context is not None and num_points != DEFAULT_NUM_POINTS and num_points != ctx.num_points:
        raise ValueError("num_points must match the evaluation context")
    if number <= BASE_EQUATION_COUNT:
        if params:
            return _finite_result(evaluate_equation_111(number, num_points=ctx.num_points, **params))
        return ctx.base_value(number)
    if params:
        unknown = ", ".join(sorted(params))
        raise ValueError(f"unexpected parameters: {unknown}")
    decoded = decode_lattice(number)
    base = ctx.base_value(decoded["base_number"])
    return _apply_correction(decoded["family_index"], decoded["mode"], base, ctx.invariants())


def evaluate_range(
    start: str | int,
    end: str | int,
    *,
    num_points: int = DEFAULT_NUM_POINTS,
    context: _EvalContext | None = None,
) -> list[dict[str, Any]]:
    """Evaluate an inclusive equation range and return compact result rows."""
    first = _normalize_equation_key(start)
    last = _normalize_equation_key(end)
    if first > last:
        raise ValueError("range start must be <= range end")
    ctx = context if context is not None else _EvalContext(num_points=num_points)
    rows = []
    for number in range(first, last + 1):
        record = get_equation(number)
        value = evaluate_equation(number, context=ctx)
        rows.append({
            "id": record["id"],
            "number": number,
            "value": value,
            "finite": math.isfinite(value),
            "epistemic_label": record["epistemic_label"],
            "physical_validity": record["physical_validity"],
            "family": record["family"],
            "base_equation": record["base_equation"],
        })
    return rows


def evaluate_all(num_points: int = DEFAULT_NUM_POINTS) -> dict[str, Any]:
    """Evaluate eq1..eq11111 on default inputs and report measured counts."""
    ctx = _EvalContext(num_points=num_points)
    results = evaluate_range(1, EQUATION_COUNT, context=ctx)
    finite_count = sum(1 for row in results if row["finite"])
    hypothesis_count = sum(1 for row in results if row["epistemic_label"] == HYPOTHESIS_LABEL)
    return {
        "laboratory_version": LABORATORY_VERSION,
        "catalog_version": CATALOG_VERSION,
        "core_version": CORE_VERSION,
        "extension_version": EXTENSION_VERSION,
        "equation_count": len(results),
        "finite_count": finite_count,
        "hypothesis_count": hypothesis_count,
        "core_check_count": len(results) - hypothesis_count,
        "correction_count": CORRECTION_EQUATION_COUNT,
        "family_breakdown": family_breakdown(),
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "num_points": ctx.num_points,
        "results": results,
        "note": (
            "eq1-eq8 are selected-input numerical checks. "
            "eq9-eq11111 are exploratory numerical correction hypotheses. "
            "Finite numerical values are not physical validation."
        ),
    }


def canonical_digest_float(value: Any) -> str:
    """Format a finite float with 10 significant figures for portable hashing.

    Fixed decimal formats such as ``.10f`` are not portable here: some catalog
    values are O(1e7), where one IEEE-754 ULP is already larger than 1e-10.
    Ten significant figures in scientific notation stayed stable under ±64 ULP
    perturbations of every default evaluation. Values smaller than 1e-12 are
    canonicalized to zero so an exact residual and a 1e-16 platform remainder
    hash identically.
    """
    number = _finite_result(value)
    if number == 0.0:
        number = 0.0
    if abs(number) < DIGEST_ZERO_EPS:
        return "0.000000000e+00"
    return format(number, f".{DIGEST_SIGNIFICANT_DIGITS - 1}e")


def structural_catalog_records() -> list[dict[str, Any]]:
    """Return the bit-stable structural fields for eq1..eq11111."""
    records = []
    for record in list_equations():
        records.append({field: record[field] for field in STRUCTURAL_DIGEST_FIELDS})
    return records


def catalog_digest(num_points: int | None = None) -> str:
    """SHA-256 of the canonical structural catalog. Independent of numeric evaluation."""
    del num_points  # retained for call-site compatibility; structure does not use grids
    payload = structural_catalog_records()
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def runtime_evaluation_digest(num_points: int = DEFAULT_NUM_POINTS) -> str:
    """Runtime-only SHA-256 of finite evaluations. Not pinned in the git manifest."""
    ctx = _EvalContext(num_points=num_points)
    hasher = hashlib.sha256()
    hasher.update(
        f"sakagami-11111-runtime-v{CATALOG_VERSION}-points{ctx.num_points}\n".encode("utf-8")
    )
    for number in range(1, EQUATION_COUNT + 1):
        value = evaluate_equation(number, context=ctx)
        hasher.update(f"eq{number}:{canonical_digest_float(value)}\n".encode("utf-8"))
    return hasher.hexdigest()


def summarize_catalog(num_points: int = DEFAULT_NUM_POINTS, *, include_digest: bool = True) -> dict[str, Any]:
    """Return a compact catalog summary without listing all 11111 values."""
    ctx = _EvalContext(num_points=num_points)
    finite_count = 0
    for number in range(1, EQUATION_COUNT + 1):
        value = evaluate_equation(number, context=ctx)
        if math.isfinite(value):
            finite_count += 1
    payload = {
        "name": "sakagami-circulation-equations-11111",
        "laboratory_version": LABORATORY_VERSION,
        "catalog_version": CATALOG_VERSION,
        "core_version": CORE_VERSION,
        "extension_version": EXTENSION_VERSION,
        "equation_count": EQUATION_COUNT,
        "core_equations": CORE_EQUATION_COUNT,
        "base_hypothesis_equations": BASE_HYPOTHESIS_COUNT,
        "correction_hypothesis_equations": CORRECTION_EQUATION_COUNT,
        "hypothesis_equations": HYPOTHESIS_EQUATION_COUNT,
        "finite_count": finite_count,
        "family_breakdown": family_breakdown(),
        "lattice": lattice_spec(),
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "num_points": ctx.num_points,
        "epistemic_policy": {
            "eq1_eq8": CORE_LABEL,
            "eq9_eq11111": HYPOTHESIS_LABEL,
            "note": (
                "eq9-eq11111 are exploratory numerical correction hypotheses. "
                "They are not established physical laws, proofs, independently "
                "replicated results, or peer-reviewed findings."
            ),
        },
        "history": [dict(HISTORY_RECORD)],
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": "normalization so that eq8 = 1; geometric origin unconfirmed",
        "digest_format": DIGEST_FORMAT,
        "digest_fields": list(STRUCTURAL_DIGEST_FIELDS),
        "note": (
            "Distinguish 観測・推論・仮説・比喩. "
            "Hardcoded pass labels and percentage claims are not live measurements."
        ),
    }
    if include_digest:
        payload["catalog_digest_sha256"] = catalog_digest()
        payload["runtime_evaluation_digest_sha256"] = runtime_evaluation_digest(
            num_points=ctx.num_points
        )
    return payload


def _family_manifest_rows() -> list[dict[str, Any]]:
    rows = []
    for record in list_equations_111():
        family = record["family"]
        if any(row["id"] == family for row in rows):
            continue
        members = [item["number"] for item in list_equations_111() if item["family"] == family]
        rows.append({
            "id": family,
            "name_ja": record["family_ja"],
            "name_en": record["family_en"],
            "range": [min(members), max(members)],
            "count": len(members),
            "layer": "base_catalog",
        })
    for index, family in enumerate(CORRECTION_FAMILIES):
        start = CORRECTION_START + index * MODES_PER_FAMILY
        end = start + MODES_PER_FAMILY - 1
        rows.append({
            "id": family["id"],
            "name_ja": family["name_ja"],
            "name_en": family["name_en"],
            "range": [start, end],
            "count": MODES_PER_FAMILY,
            "layer": "correction_hypothesis",
            "family_index": index,
        })
    return rows


HISTORICAL_SAMPLE_VALUES = {
    # Kept from the published manifest. The live eq9 evaluation is one ULP away.
    9: 0.20889525031542,
}


def representative_samples(num_points: int = DEFAULT_NUM_POINTS) -> list[dict[str, Any]]:
    ctx = _EvalContext(num_points=num_points)
    samples = []
    for number in (1, 8, 9, 12, 111, 112, 1111, 2111, 11111):
        record = get_equation(number)
        live = evaluate_equation(number, context=ctx)
        samples.append({
            **record,
            "value": HISTORICAL_SAMPLE_VALUES.get(number, live),
            "value_full_precision": live,
            "num_points": ctx.num_points,
        })
    return samples


def export_manifest(num_points: int = DEFAULT_NUM_POINTS) -> dict[str, Any]:
    """Return the compact machine-readable 11111-equation manifest."""
    summary = summarize_catalog(num_points=num_points, include_digest=True)
    return {
        "name": summary["name"],
        "laboratory_version": LABORATORY_VERSION,
        "catalog_version": CATALOG_VERSION,
        "equation_count": EQUATION_COUNT,
        "counts": {
            "core": CORE_EQUATION_COUNT,
            "base_hypotheses": BASE_HYPOTHESIS_COUNT,
            "correction_hypotheses": CORRECTION_EQUATION_COUNT,
            "hypotheses": HYPOTHESIS_EQUATION_COUNT,
            "total": EQUATION_COUNT,
            "identity": "11111 = 8 core + 103 base hypotheses + 11000 correction hypotheses",
        },
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "epistemic_policy": summary["epistemic_policy"],
        "lattice": lattice_spec(),
        "families": _family_manifest_rows(),
        "catalog_digest_sha256": catalog_digest(),
        "digest_format": DIGEST_FORMAT,
        "digest_fields": list(STRUCTURAL_DIGEST_FIELDS),
        "samples": representative_samples(num_points=num_points),
        "history": [dict(HISTORY_RECORD)],
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": "normalization so that eq8 = 1; geometric origin unconfirmed",
        "full_catalog_export": "python sakagami_equations_11111.py --export-json /path/to/out.json",
        "note": (
            "This manifest is compact metadata. The full 11111-entry JSON is generated "
            "locally on request and is not stored in git. eq9-eq11111 remain hypotheses."
        ),
    }


def export_full_catalog(num_points: int = DEFAULT_NUM_POINTS) -> dict[str, Any]:
    """Return the full 11111-equation catalog, including default evaluations."""
    ctx = _EvalContext(num_points=num_points)
    equations = []
    for number in range(1, EQUATION_COUNT + 1):
        record = get_equation(number)
        record["value"] = evaluate_equation(number, context=ctx)
        equations.append(record)
    manifest = export_manifest(num_points=num_points)
    return {
        **{key: manifest[key] for key in (
            "name",
            "laboratory_version",
            "catalog_version",
            "equation_count",
            "counts",
            "physical_validity",
            "physical_validity_established",
            "independent_replication",
            "peer_reviewed",
            "epistemic_policy",
            "lattice",
            "families",
            "catalog_digest_sha256",
            "digest_format",
            "history",
        )},
        "equations": equations,
        "note": manifest["note"],
    }


def write_json(path: Path | str, payload: dict[str, Any]) -> Path:
    target = Path(path)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def write_manifest(path: Path | None = None, num_points: int = DEFAULT_NUM_POINTS) -> Path:
    return write_json(path if path is not None else MANIFEST_PATH, export_manifest(num_points=num_points))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--points", type=int, default=DEFAULT_NUM_POINTS)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--equation", type=str, default=None)
    parser.add_argument("--range", nargs=2, metavar=("START", "END"), default=None)
    parser.add_argument("--export-json", type=str, default=None)
    parser.add_argument("--write-manifest", action="store_true")
    parser.add_argument("--hierarchy-json", action="store_true")
    parser.add_argument("--write-hierarchy", action="store_true")
    parser.add_argument("--locate", type=str, default=None)
    args = parser.parse_args(argv)
    try:
        points = _require_int("points", args.points, minimum=3)
        if args.write_manifest:
            path = write_manifest(num_points=points)
            print(f"wrote {path}")
            return 0
        if args.write_hierarchy:
            path = write_hierarchy_index()
            print(f"wrote {path}")
            return 0
        if args.hierarchy_json:
            print(json.dumps(hierarchy_index(), ensure_ascii=False, indent=2, allow_nan=False))
            return 0
        if args.locate:
            payload = locate_equation(args.locate)
            print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
            return 0
        if args.export_json:
            path = write_json(args.export_json, export_full_catalog(num_points=points))
            print(f"wrote {path}")
            return 0
        if args.equation:
            record = get_equation(args.equation)
            value = evaluate_equation(args.equation, num_points=points)
            payload = {**record, "value": value, "physical_validity": PHYSICAL_VALIDITY}
            if args.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(f"{record['id']}: {value}")
                print(f"{record['name_ja']} / {record['name_en']}")
                print(f"label={record['epistemic_label']} physical_validity={record['physical_validity']}")
                print(f"formula={record['formula']}")
            return 0
        if args.range:
            rows = evaluate_range(args.range[0], args.range[1], num_points=points)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                for row in rows:
                    print(f"{row['id']}: {row['value']}  [{row['epistemic_label']}]")
            return 0 if all(row["finite"] for row in rows) else 1
        summary = summarize_catalog(num_points=points, include_digest=True)
        dumped = json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False)
        if "ALL_GREEN" in dumped or "111%" in dumped:
            raise RuntimeError("summary must not hardcode ALL_GREEN or 111% claims")
        if args.json:
            print(dumped)
        else:
            print(f"阪上循環方程式群 11111式カタログ laboratory v{LABORATORY_VERSION}")
            print("eq1-eq8: 観測・数値検算対象 / eq9-eq11111: 仮説。物理的妥当性は未検証。")
            print(
                f"equation_count={summary['equation_count']} "
                f"finite_count={summary['finite_count']} "
                f"hypothesis_count={summary['hypothesis_equations']}"
            )
            print(f"physical_validity={summary['physical_validity']}")
            print(f"catalog_digest_sha256={summary['catalog_digest_sha256']}")
            print(f"runtime_evaluation_digest_sha256={summary['runtime_evaluation_digest_sha256']}")
            for family, count in summary["family_breakdown"].items():
                print(f"  {family}: {count}")
        return 0 if summary["finite_count"] == summary["equation_count"] else 1
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
