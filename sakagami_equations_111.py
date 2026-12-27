#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阪上循環方程式群 111式カタログ（Verification Laboratory v2.300）

eq1–eq8  : 主要8式。選択した入力についての数値検算対象。
eq9–eq111: 主要8式とその構成要素から組み立てた補講仮説。
           すべて 仮説 / HYPOTHESIS。物理的妥当性は未検証。

このモジュールは数値評価器と機械可読カタログを提供する。
物理法則・独立再現・査読の証明ではない。
第8式が 1 に近いのは c_bias = 1/(6*sqrt(3)) による正規化の結果である。

実行:
    python sakagami_equations_111.py
    python sakagami_equations_111.py --json
    python sakagami_equations_111.py --write-catalog
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable

import numpy as np

from sakagami_equations import CORE_VERSION, PHYSICAL_FLOOR, SakagamiEquationsBridge
from sakagami_equations_extension import EXTENSION_VERSION, SakagamiExtendedBridge

LABORATORY_VERSION = "2.300"
CATALOG_VERSION = "2.300"
EQUATION_COUNT = 111
DEFAULT_NUM_POINTS = 2000
CATALOG_PATH = Path(__file__).resolve().parent / "equations_111_catalog.json"

CORE_LABEL = "観測・数値検算対象"
HYPOTHESIS_LABEL = "仮説"
HYPOTHESIS_LABEL_EN = "HYPOTHESIS"
CORE_LABEL_EN = "SELECTED_INPUT_NUMERICAL_CHECK"
PHYSICAL_VALIDITY = "NOT_VERIFIED"

_trapezoid = getattr(np, "trapezoid", None) or np.trapz

FAMILY_INFO = {
    "core": {
        "name_ja": "主要8式",
        "name_en": "Core 8 equations",
        "range": [1, 8],
    },
    "existing_supplement": {
        "name_ja": "既存補講式（第9〜12式）",
        "name_en": "Existing supplementary hypotheses (eq9-eq12)",
        "range": [9, 12],
    },
    "fibonacci_golden": {
        "name_ja": "フィボナッチ・カッシーニ・黄金比",
        "name_en": "Fibonacci, Cassini, and golden-ratio identities",
        "range": [13, 24],
    },
    "harmonic_trig": {
        "name_ja": "調和・三角循環モード",
        "name_en": "Harmonic and trigonometric circulation modes",
        "range": [25, 36],
    },
    "matrix_spectral": {
        "name_ja": "行列・行列式・スペクトル不変量",
        "name_en": "Matrix, determinant, and spectral invariants",
        "range": [37, 48],
    },
    "bias_normalization": {
        "name_ja": "c_bias 正規化と感度",
        "name_en": "Normalization and c_bias sensitivity",
        "range": [49, 60],
    },
    "damping_fatigue": {
        "name_ja": "有界減衰・疲労モデル循環",
        "name_en": "Bounded damping and fatigue-aware circulation",
        "range": [61, 72],
    },
    "coupled_modes": {
        "name_ja": "多モード結合項",
        "name_en": "Coupled multi-mode interaction terms",
        "range": [73, 84],
    },
    "grid_refinement": {
        "name_ja": "離散格子・細分化診断",
        "name_en": "Discrete-time and grid-refinement diagnostics",
        "range": [85, 96],
    },
    "conservation_gap": {
        "name_ja": "可逆性・保存ギャップ診断",
        "name_en": "Reversible and conservation-gap diagnostics",
        "range": [97, 108],
    },
    "composite_hypothesis": {
        "name_ja": "複合仮説診断",
        "name_en": "Composite hypothesis diagnostics",
        "range": [109, 111],
    },
}


def _require_finite(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise ValueError(f"{name} must be a finite real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite, got {value}")
    return number


def _require_int(name: str, value: Any, minimum: int | None = None, maximum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer")
    number = int(value)
    if minimum is not None and number < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if maximum is not None and number > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return number


def _require_unit_interval(name: str, value: Any) -> float:
    number = _require_finite(name, value)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")
    return number


def _finite_result(value: Any) -> float:
    if isinstance(value, (bool, np.bool_)):
        return 1.0 if bool(value) else 0.0
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"evaluator produced a non-finite value: {value}")
    return number


def _fibonacci(n: int) -> int:
    n = _require_int("n", n, minimum=0, maximum=78)
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _lucas(n: int) -> int:
    n = _require_int("n", n, minimum=0, maximum=76)
    if n == 0:
        return 2
    return _fibonacci(n - 1) + _fibonacci(n + 1)


def _q_power(n: int) -> tuple[int, int, int, int]:
    n = _require_int("n", n, minimum=0, maximum=78)
    a, b, c, d = 1, 0, 0, 1
    for _ in range(n):
        a, b, c, d = a + b, a, c + d, c
    return a, b, c, d


def _take_params(params: dict[str, Any], allowed: tuple[str, ...], defaults: dict[str, Any]) -> dict[str, Any]:
    unknown = sorted(set(params) - set(allowed))
    if unknown:
        raise ValueError(f"unexpected parameters: {', '.join(unknown)}")
    merged = dict(defaults)
    merged.update(params)
    return merged


class _EvalContext:
    def __init__(self, num_points: int = DEFAULT_NUM_POINTS):
        self.num_points = _require_int("num_points", num_points, minimum=3)
        self.bridge = SakagamiExtendedBridge(num_points=self.num_points)
        self.phi = float(self.bridge.phi)
        self.c_bias = float(self.bridge.c_bias)
        self.theta = self.bridge.theta
        self._eq8 = None
        self._eq12 = None
        self._t7 = None
        self._e_fields: dict[int, np.ndarray] = {}

    def eq8(self) -> float:
        if self._eq8 is None:
            self._eq8 = float(self.bridge.eq8_holonomic_recirculation_integral())
        return self._eq8

    def eq12(self) -> float:
        if self._eq12 is None:
            self._eq12 = float(self.bridge.eq12_holonomic_soul_unanimity_convergence())
        return self._eq12

    def t7(self) -> np.ndarray:
        if self._t7 is None:
            self._t7 = np.asarray(self.bridge.eq7_tensor_T7_norm(), dtype=float)
        return self._t7

    def field(self, k: int) -> np.ndarray:
        k = _require_int("k", k, minimum=1, maximum=24)
        if k not in self._e_fields:
            self._e_fields[k] = np.asarray(self.bridge.eq3_field_E_k(k), dtype=float)
        return self._e_fields[k]

    def e_sum(self, k_max: int = 6) -> np.ndarray:
        return sum(self.field(k) for k in range(1, k_max + 1))


Evaluator = Callable[..., float]


def _eval_eq1(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(ctx.bridge.eq1_quantum_zero())


def _eval_eq2(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("theta_val", "epsilon"), {"theta_val": math.pi / 4, "epsilon": 0.01})
    theta_val = _require_finite("theta_val", p["theta_val"])
    epsilon = _require_finite("epsilon", p["epsilon"])
    return _finite_result(ctx.bridge.eq2_lagrangian_perturbation(theta_val, epsilon))


def _eval_eq3(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("k",), {"k": 1})
    k = _require_int("k", p["k"], minimum=1, maximum=24)
    return _finite_result(float(np.mean(ctx.field(k))))


def _eval_eq4(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 5})
    n = _require_int("n", p["n"], minimum=0)
    return _finite_result(ctx.bridge.eq4_sakagami_matrix_det(n))


def _eval_eq5(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(ctx.bridge.eq5_phase_stability_div())


def _eval_eq6(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("val",), {"val": math.pi / 3})
    val = _require_finite("val", p["val"])
    return _finite_result(ctx.bridge.eq6_time_reversal_symmetry(val))


def _eval_eq7(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(ctx.t7()[0]))


def _eval_eq8(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(ctx.eq8())


def _eval_eq9(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("input_text",), {"input_text": "Kindrithia_OSeirunessa"})
    text = p["input_text"]
    if not isinstance(text, str) or text == "":
        raise ValueError("input_text must be a non-empty string")
    return _finite_result(ctx.bridge.eq9_dirac_information_coupling(text))


def _eval_eq10(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("sentiment_val",), {"sentiment_val": -0.5})
    sentiment = _require_finite("sentiment_val", p["sentiment_val"])
    return _finite_result(ctx.bridge.eq10_riemann_meaning_shift(sentiment))


def _eval_eq11(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("radius_m",), {"radius_m": 50.0})
    radius = _require_finite("radius_m", p["radius_m"])
    return _finite_result(ctx.bridge.eq11_tokoyo_111m_resonance_field(radius))


def _eval_eq12(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(ctx.eq12())


def _eval_eq13(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 5})
    n = _require_int("n", p["n"], minimum=1, maximum=76)
    residual = _fibonacci(n + 1) * _fibonacci(n - 1) - _fibonacci(n) ** 2 - ((-1) ** n)
    return _finite_result(residual)


def _eval_eq14(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(ctx.phi ** 2 - ctx.phi - 1.0))


def _eval_eq15(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 10})
    n = _require_int("n", p["n"], minimum=1, maximum=70)
    binet = (ctx.phi ** n - (1.0 - ctx.phi) ** n) / math.sqrt(5.0)
    return _finite_result(abs(round(binet) - _fibonacci(n)))


def _eval_eq16(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("k",), {"k": 6})
    k = _require_int("k", p["k"], minimum=0, maximum=40)
    return _finite_result(ctx.phi ** (-k))


def _eval_eq17(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 20})
    n = _require_int("n", p["n"], minimum=1, maximum=76)
    denom = _fibonacci(n)
    if denom == 0:
        raise ValueError("Fibonacci denominator is zero")
    return _finite_result(abs(_fibonacci(n + 1) / denom - ctx.phi))


def _eval_eq18(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n_max",), {"n_max": 12})
    n_max = _require_int("n_max", p["n_max"], minimum=1, maximum=40)
    worst = 0.0
    for n in range(1, n_max + 1):
        residual = _fibonacci(n + 1) * _fibonacci(n - 1) - _fibonacci(n) ** 2 - ((-1) ** n)
        worst = max(worst, abs(residual))
    return _finite_result(worst)


def _eval_eq19(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(ctx.phi * (ctx.phi - 1.0) - 1.0))


def _eval_eq20(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("k_max",), {"k_max": 6})
    k_max = _require_int("k_max", p["k_max"], minimum=1, maximum=40)
    return _finite_result(sum(ctx.phi ** (-k) for k in range(1, k_max + 1)))


def _eval_eq21(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 8})
    n = _require_int("n", p["n"], minimum=1, maximum=76)
    return _finite_result(_lucas(n))


def _eval_eq22(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 5})
    n = _require_int("n", p["n"], minimum=0, maximum=78)
    det = ctx.bridge.eq4_sakagami_matrix_det(n)
    return _finite_result(abs(det * det - 1))


def _eval_eq23(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    psi = (1.0 - math.sqrt(5.0)) / 2.0
    return _finite_result(abs(ctx.phi + psi - 1.0))


def _eval_eq24(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 12})
    n = _require_int("n", p["n"], minimum=2, maximum=78)
    return _finite_result(abs(_fibonacci(n) - _fibonacci(n - 1) - _fibonacci(n - 2)))


def _eval_eq25(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.mean(np.sin(ctx.theta))))


def _eval_eq26(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.mean(np.cos(ctx.theta))))


def _eval_eq27(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    residual = np.sin(ctx.theta) ** 2 + np.cos(ctx.theta) ** 2 - 1.0
    return _finite_result(float(np.max(np.abs(residual))))


def _eval_eq28(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(float(np.mean(ctx.field(1))) - ctx.c_bias))


def _eval_eq29(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("k",), {"k": 1})
    k = _require_int("k", p["k"], minimum=1, maximum=24)
    return _finite_result(abs(float(_trapezoid(np.sin(k * ctx.theta), ctx.theta))))


def _eval_eq30(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(sum(1.0 / (ctx.phi ** k) for k in range(1, 7)))


def _eval_eq31(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("val",), {"val": math.pi / 3})
    val = _require_finite("val", p["val"])
    return _finite_result(abs(math.cos(val) - math.cos(-val)))


def _eval_eq32(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("val",), {"val": math.pi / 3})
    val = _require_finite("val", p["val"])
    return _finite_result(abs(math.sin(val) + math.sin(-val)))


def _eval_eq33(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    samples = np.sin(ctx.theta)
    return _finite_result(float(np.sqrt(np.mean(samples ** 2))))


def _eval_eq34(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(float(np.mean(ctx.e_sum())) - 6.0 * ctx.c_bias))


def _eval_eq35(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("k",), {"k": 6})
    k = _require_int("k", p["k"], minimum=1, maximum=24)
    return _finite_result(float(np.max(np.abs(ctx.field(k) - ctx.c_bias))))


def _eval_eq36(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.mean(np.sin(ctx.theta) * np.cos(ctx.theta))))


def _q_matrix() -> np.ndarray:
    return np.array([[1.0, 1.0], [1.0, 0.0]], dtype=float)


def _eval_eq37(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.trace(_q_matrix())))


def _eval_eq38(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    eigvals = np.sort(np.real(np.linalg.eigvals(_q_matrix())))
    return _finite_result(float(eigvals[-1]))


def _eval_eq39(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    eigvals = np.sort(np.real(np.linalg.eigvals(_q_matrix())))
    return _finite_result(float(eigvals[0]))


def _eval_eq40(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 5})
    n = _require_int("n", p["n"], minimum=0, maximum=40)
    powered = np.linalg.matrix_power(_q_matrix(), n)
    radius = float(np.max(np.abs(np.linalg.eigvals(powered))))
    return _finite_result(abs(radius - ctx.phi ** n))


def _eval_eq41(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.linalg.norm(_q_matrix(), ord="fro")))


def _eval_eq42(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(ctx.phi ** 2 - ctx.phi - 1.0))


def _eval_eq43(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.linalg.det(_q_matrix())))


def _eval_eq44(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    q = _q_matrix()
    residual = q @ q - q - np.eye(2)
    return _finite_result(float(np.max(np.abs(residual))))


def _eval_eq45(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 5})
    n = _require_int("n", p["n"], minimum=1, maximum=40)
    a, b, c, d = _q_power(n)
    return _finite_result(abs(a - _fibonacci(n + 1)) + abs(b - _fibonacci(n)) + abs(c - _fibonacci(n)) + abs(d - _fibonacci(n - 1)))


def _eval_eq46(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.linalg.cond(_q_matrix())))


def _eval_eq47(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 6})
    n = _require_int("n", p["n"], minimum=0, maximum=40)
    powered = np.linalg.matrix_power(_q_matrix(), n)
    return _finite_result(abs(float(np.trace(powered)) - _lucas(n)))


def _eval_eq48(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    singular = np.linalg.svd(_q_matrix(), compute_uv=False)
    return _finite_result(abs(float(np.prod(singular)) - abs(float(np.linalg.det(_q_matrix())))))


def _eval_eq49(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(ctx.c_bias)


def _eval_eq50(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(6.0 * ctx.c_bias * math.sqrt(3.0) - 1.0))


def _eval_eq51(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(ctx.eq8())


def _eval_eq52(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs((1.0 / ctx.c_bias) - 6.0 * math.sqrt(3.0)))


def _eq8_with_bias(num_points: int, bias: float) -> float:
    model = SakagamiEquationsBridge(num_points=num_points)
    model.c_bias = bias
    return float(model.eq8_holonomic_recirculation_integral())


def _eval_eq53(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("scale",), {"scale": 1.01})
    scale = _require_finite("scale", p["scale"])
    if scale <= 0.0:
        raise ValueError("scale must be > 0")
    return _finite_result(_eq8_with_bias(ctx.num_points, ctx.c_bias * scale))


def _eval_eq54(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(ctx.eq8() - 1.0))


def _eval_eq55(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(6.0 * ctx.c_bias * math.sqrt(3.0))


def _eval_eq56(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(ctx.c_bias * math.sqrt(3.0))


def _eval_eq57(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("delta",), {"delta": 1e-4})
    delta = _require_finite("delta", p["delta"])
    bias = ctx.c_bias + delta
    if bias <= 0.0:
        raise ValueError("perturbed c_bias must stay positive")
    return _finite_result(abs(_eq8_with_bias(ctx.num_points, bias) - 1.0))


def _eval_eq58(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    t7 = float(np.mean(ctx.t7()))
    return _finite_result(abs(6.0 * ctx.c_bias * t7 - 1.0))


def _eval_eq59(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(1.0 / (6.0 * math.sqrt(3.0)))


def _eval_eq60(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(ctx.c_bias / PHYSICAL_FLOOR)


def _eval_eq61(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    return _finite_result(math.exp(-fatigue))


def _eval_eq62(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    return _finite_result((1.0 / ctx.phi) * math.exp(-fatigue))


def _eval_eq63(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    return _finite_result(ctx.eq8() * math.exp(-PHYSICAL_FLOOR * fatigue))


def _eval_eq64(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    return _finite_result(max(PHYSICAL_FLOOR, fatigue * PHYSICAL_FLOOR))


def _eval_eq65(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    return _finite_result(1.0 / (1.0 + fatigue))


def _eval_eq66(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue", "steps"), {"fatigue": 0.2, "steps": 8})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    steps = _require_int("steps", p["steps"], minimum=1, maximum=64)
    energy = 1.0
    decay = math.exp(-fatigue / steps)
    for _ in range(steps):
        energy *= decay
    return _finite_result(energy)


def _eval_eq67(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    return _finite_result(math.tanh(1.0 - fatigue))


def _eval_eq68(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue", "k"), {"fatigue": 0.2, "k": 3})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    k = _require_int("k", p["k"], minimum=1, maximum=24)
    return _finite_result((ctx.phi ** (-k)) * math.exp(-fatigue))


def _eval_eq69(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    product = 1.0
    for k in range(1, 7):
        product *= math.exp(-fatigue / (ctx.phi ** k))
    return _finite_result(product)


def _eval_eq70(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    return _finite_result(1.0 - math.exp(-1.0 / (fatigue + PHYSICAL_FLOOR)))


def _eval_eq71(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("fatigue",), {"fatigue": 0.2})
    fatigue = _require_unit_interval("fatigue", p["fatigue"])
    return _finite_result(abs(ctx.bridge.eq5_phase_stability_div()) / (1.0 + fatigue))


def _eval_eq72(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(min(abs(ctx.bridge.eq12_correction_term()), PHYSICAL_FLOOR))


def _safe_corr(a: np.ndarray, b: np.ndarray) -> float:
    if a.shape != b.shape:
        raise ValueError("correlation inputs must have the same shape")
    if float(np.std(a)) == 0.0 or float(np.std(b)) == 0.0:
        raise ValueError("correlation is undefined for a constant series")
    return float(np.corrcoef(a, b)[0, 1])


def _eval_eq73(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(_safe_corr(ctx.field(1), ctx.field(2)))


def _eval_eq74(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.mean(ctx.field(1))) * float(np.mean(ctx.t7())))


def _eval_eq75(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(_trapezoid(ctx.field(1) * ctx.field(2), ctx.theta)))


def _eval_eq76(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(sum(float(np.mean(ctx.field(k) ** 2)) for k in range(1, 7)))


def _eval_eq77(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    analytic = 6.0 * ctx.c_bias * math.sqrt(3.0)
    return _finite_result(abs(ctx.eq8() - analytic))


def _eval_eq78(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    eq2 = ctx.bridge.eq2_lagrangian_perturbation(math.pi / 4)
    eq5 = ctx.bridge.eq5_phase_stability_div()
    return _finite_result(eq2 + eq5)


def _eval_eq79(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    weights = np.array([ctx.phi ** (-k) for k in range(1, 7)], dtype=float)
    means = np.array([float(np.mean(ctx.field(k))) for k in range(1, 7)], dtype=float)
    return _finite_result(float(np.dot(weights, means) / np.sum(weights)))


def _eval_eq80(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    overlap = 0.0
    for k in range(1, 6):
        overlap += abs(float(np.mean(ctx.field(k) * ctx.field(k + 1))))
    return _finite_result(overlap)


def _eval_eq81(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    total = 0.0
    for k in range(1, 7):
        total += _fibonacci(k) * float(np.mean(np.sin(k * ctx.theta)))
    return _finite_result(total)


def _eval_eq82(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.mean(ctx.e_sum() * ctx.t7())))


def _eval_eq83(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    mixed = np.sin(ctx.theta) + np.sin(2.0 * ctx.theta)
    return _finite_result(abs(float(np.mean(mixed))))


def _eval_eq84(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    coupled = ctx.field(1) * ctx.field(2)
    return _finite_result(float(np.sqrt(np.mean(coupled ** 2))))


def _eval_eq85(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("points",), {"points": 1000})
    points = _require_int("points", p["points"], minimum=3)
    return _finite_result(SakagamiEquationsBridge(num_points=points).eq8_holonomic_recirculation_integral())


def _eval_eq86(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("points",), {"points": 2000})
    points = _require_int("points", p["points"], minimum=3)
    return _finite_result(SakagamiEquationsBridge(num_points=points).eq8_holonomic_recirculation_integral())


def _eval_eq87(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    coarse = SakagamiEquationsBridge(num_points=1000).eq8_holonomic_recirculation_integral()
    fine = SakagamiEquationsBridge(num_points=2000).eq8_holonomic_recirculation_integral()
    return _finite_result(abs(fine - coarse))


def _eval_eq88(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    coarse = SakagamiEquationsBridge(num_points=1000).eq5_phase_stability_div()
    fine = SakagamiEquationsBridge(num_points=2000).eq5_phase_stability_div()
    return _finite_result(abs(fine - coarse))


def _eval_eq89(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    norms = SakagamiEquationsBridge(num_points=2000).eq7_tensor_T7_norm()
    return _finite_result(float(np.max(np.abs(norms - math.sqrt(3.0)))))


def _eval_eq90(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    analytic = 6.0 * ctx.c_bias * math.sqrt(3.0)
    return _finite_result(abs(ctx.eq8() - analytic))


def _eval_eq91(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(2.0 * math.pi / (ctx.num_points - 1))


def _eval_eq92(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(SakagamiEquationsBridge(num_points=2000).eq1_quantum_zero())


def _eval_eq93(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    coarse = abs(SakagamiEquationsBridge(num_points=1000).eq8_holonomic_recirculation_integral() - 1.0)
    fine = abs(SakagamiEquationsBridge(num_points=2000).eq8_holonomic_recirculation_integral() - 1.0)
    return _finite_result(coarse / (fine + PHYSICAL_FLOOR))


def _eval_eq94(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    numeric = np.gradient(np.cos(ctx.theta), ctx.theta)
    analytic = -np.sin(ctx.theta)
    interior = slice(1, -1)
    return _finite_result(float(np.max(np.abs(numeric[interior] - analytic[interior]))))


def _eval_eq95(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(math.sin(0.0) - math.sin(2.0 * math.pi)))


def _eval_eq96(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    discrete = float(np.mean(np.cos(ctx.theta)))
    continuous = 0.0
    return _finite_result(abs(discrete - continuous))


def _eval_eq97(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("val",), {"val": math.pi / 3})
    val = _require_finite("val", p["val"])
    return _finite_result(abs(math.sin(val) + math.sin(-val)))


def _eval_eq98(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("val",), {"val": math.pi / 3})
    val = _require_finite("val", p["val"])
    return _finite_result(abs(math.cos(val) - math.cos(-val)))


def _eval_eq99(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("val",), {"val": math.pi / 3})
    val = _require_finite("val", p["val"])
    return _finite_result(0.0 if ctx.bridge.eq6_time_reversal_symmetry(val) else 1.0)


def _eval_eq100(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    derivative = np.gradient(np.cos(ctx.theta), ctx.theta)
    return _finite_result(abs(float(_trapezoid(derivative, ctx.theta))))


def _eval_eq101(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    forward = ctx.eq8()
    reversed_theta = ctx.theta[::-1]
    e_sum = sum(ctx.c_bias + (np.sin(k * reversed_theta) / (ctx.phi ** k)) for k in range(1, 7))
    t7 = np.sqrt(np.cos(reversed_theta) ** 2 + np.sin(reversed_theta) ** 2 + 1.0 + 1.0)
    backward = abs(float(_trapezoid(e_sum * t7, reversed_theta))) / (2.0 * math.pi)
    return _finite_result(abs(forward - backward))


def _eval_eq102(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    energy = np.sin(ctx.theta) ** 2 + np.cos(ctx.theta) ** 2
    return _finite_result(abs(float(np.mean(energy)) - 1.0))


def _eval_eq103(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("n",), {"n": 5})
    n = _require_int("n", p["n"], minimum=0, maximum=78)
    det_n = ctx.bridge.eq4_sakagami_matrix_det(n)
    det_next = ctx.bridge.eq4_sakagami_matrix_det(n + 1)
    return _finite_result(abs(det_n + det_next))


def _eval_eq104(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(ctx.phi * (1.0 / ctx.phi) - 1.0))


def _eval_eq105(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("k",), {"k": 3})
    k = _require_int("k", p["k"], minimum=1, maximum=24)
    reverse_field = ctx.c_bias + (np.sin(-k * ctx.theta) / (ctx.phi ** k))
    expected = ctx.c_bias - (np.sin(k * ctx.theta) / (ctx.phi ** k))
    return _finite_result(float(np.max(np.abs(reverse_field - expected))))


def _eval_eq106(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(float(np.var(ctx.t7())))


def _eval_eq107(ctx: _EvalContext, **params: Any) -> float:
    p = _take_params(params, ("theta_val", "epsilon"), {"theta_val": math.pi / 4, "epsilon": 0.01})
    theta_val = _require_finite("theta_val", p["theta_val"])
    epsilon = _require_finite("epsilon", p["epsilon"])
    forward = ctx.bridge.eq2_lagrangian_perturbation(theta_val, epsilon)
    backward = ctx.bridge.eq2_lagrangian_perturbation(-theta_val, epsilon)
    return _finite_result(abs(forward + backward - 2.0))


def _eval_eq108(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    return _finite_result(abs(ctx.eq8() - ctx.eq12()))


def _eval_eq109(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    residuals = [
        abs(_eval_eq13(ctx)),
        abs(_eval_eq14(ctx)),
        abs(_eval_eq27(ctx)),
        abs(_eval_eq50(ctx)),
        abs(_eval_eq54(ctx)),
        abs(_eval_eq97(ctx)),
        abs(_eval_eq104(ctx)),
    ]
    return _finite_result(float(np.mean(residuals)))


def _eval_eq110(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    gaps = [
        abs(_eval_eq18(ctx)),
        abs(_eval_eq34(ctx)),
        abs(_eval_eq77(ctx)),
        abs(_eval_eq100(ctx)),
        abs(_eval_eq102(ctx)),
        abs(_eval_eq106(ctx)),
        abs(_eval_eq108(ctx)),
    ]
    return _finite_result(max(gaps))


def _eval_eq111(ctx: _EvalContext, **params: Any) -> float:
    _take_params(params, (), {})
    diagnostic = _eval_eq109(ctx) + _eval_eq110(ctx)
    return _finite_result(ctx.eq8() - min(diagnostic, PHYSICAL_FLOOR))


_SPECS: list[dict[str, Any]] = [
    {"number": 1, "name_ja": "偏差0量子整合式", "name_en": "Quantum zero-deviation alignment", "family": "core",
     "formula": r"\mathrm{eq}_1=\max(\min_\theta|\sin\theta|,\,\varepsilon_{\mathrm{floor}})",
     "evaluator": _eval_eq1, "params": []},
    {"number": 2, "name_ja": "ラグランジアン潜伏干渉式", "name_en": "Lagrangian latent interference", "family": "core",
     "formula": r"\mathrm{eq}_2(\theta,\varepsilon)=1+\varepsilon\sin\theta",
     "evaluator": _eval_eq2, "params": ["theta_val", "epsilon"]},
    {"number": 3, "name_ja": "群層流接続式", "name_en": "Group laminar-flow connection", "family": "core",
     "formula": r"E_k(\theta)=c_{\mathrm{bias}}+\sin(k\theta)/\varphi^{k}",
     "evaluator": _eval_eq3, "params": ["k"]},
    {"number": 4, "name_ja": "フィボナッチ行列式", "name_en": "Fibonacci matrix determinant", "family": "core",
     "formula": r"\det(Q^{n})=(-1)^{n},\quad Q=\begin{pmatrix}1&1\\1&0\end{pmatrix}",
     "evaluator": _eval_eq4, "params": ["n"]},
    {"number": 5, "name_ja": "位相安定式", "name_en": "Phase stability", "family": "core",
     "formula": r"\mathrm{eq}_5=\langle\partial_\theta\cos\theta\rangle",
     "evaluator": _eval_eq5, "params": []},
    {"number": 6, "name_ja": "時間反転対称性", "name_en": "Time-reversal symmetry", "family": "core",
     "formula": r"\sin t=-\sin(-t)",
     "evaluator": _eval_eq6, "params": ["val"]},
    {"number": 7, "name_ja": "位相テンソルノルム", "name_en": "Phase tensor norm", "family": "core",
     "formula": r"\|T_7(\theta)\|=\sqrt{\cos^{2}\theta+\sin^{2}\theta+1+1}=\sqrt{3}",
     "evaluator": _eval_eq7, "params": []},
    {"number": 8, "name_ja": "全環循環統括式", "name_en": "Holonomic recirculation integral", "family": "core",
     "formula": r"\mathrm{eq}_8=\frac{1}{2\pi}\left|\int_0^{2\pi}\Bigl(\sum_{k=1}^{6}E_k(\theta)\Bigr)\|T_7(\theta)\|\,d\theta\right|",
     "evaluator": _eval_eq8, "params": []},
    {"number": 9, "name_ja": "阪上–Dirac情報結合式", "name_en": "Sakagami-Dirac information coupling", "family": "existing_supplement",
     "formula": r"\mathrm{eq}_9=\|M(h)\|\,\log(\|M(h)\|+1)",
     "evaluator": _eval_eq9, "params": ["input_text"]},
    {"number": 10, "name_ja": "阪上–Riemann意味反転写像", "name_en": "Sakagami-Riemann meaning-reversal map", "family": "existing_supplement",
     "formula": r"\mathrm{eq}_{10}=|\tanh s+\tanh(-1.111 s)|+\varepsilon_{\mathrm{floor}}",
     "evaluator": _eval_eq10, "params": ["sentiment_val"]},
    {"number": 11, "name_ja": "常世111m最共鳴空間場", "name_en": "Tokoyo 111 m resonance field", "family": "existing_supplement",
     "formula": r"\mathrm{eq}_{11}(r)=1.111\,\varphi^{1-(r/111)^{2}}\ (r\le 111)",
     "evaluator": _eval_eq11, "params": ["radius_m"]},
    {"number": 12, "name_ja": "統合収束演算", "name_en": "Integrated convergence operator", "family": "existing_supplement",
     "formula": r"\mathrm{eq}_{12}=\mathrm{eq}_8-\delta_{9..11},\quad |\delta|\le\varepsilon_{\mathrm{floor}}",
     "evaluator": _eval_eq12, "params": []},
    {"number": 13, "name_ja": "カッシーニ残差式", "name_en": "Cassini residual", "family": "fibonacci_golden",
     "formula": r"F_{n+1}F_{n-1}-F_n^{2}-(-1)^{n}",
     "evaluator": _eval_eq13, "params": ["n"]},
    {"number": 14, "name_ja": "黄金比二次恒等式残差", "name_en": "Golden-ratio quadratic residual", "family": "fibonacci_golden",
     "formula": r"|\varphi^{2}-\varphi-1|",
     "evaluator": _eval_eq14, "params": []},
    {"number": 15, "name_ja": "ビネ公式残差", "name_en": "Binet formula residual", "family": "fibonacci_golden",
     "formula": r"\bigl|\mathrm{round}((\varphi^{n}-(1-\varphi)^{n})/\sqrt{5})-F_n\bigr|",
     "evaluator": _eval_eq15, "params": ["n"]},
    {"number": 16, "name_ja": "黄金比減衰振幅", "name_en": "Golden-ratio decay amplitude", "family": "fibonacci_golden",
     "formula": r"\varphi^{-k}",
     "evaluator": _eval_eq16, "params": ["k"]},
    {"number": 17, "name_ja": "フィボナッチ比の黄金比偏差", "name_en": "Fibonacci ratio deviation from phi", "family": "fibonacci_golden",
     "formula": r"|F_{n+1}/F_n-\varphi|",
     "evaluator": _eval_eq17, "params": ["n"]},
    {"number": 18, "name_ja": "カッシーニ最大残差", "name_en": "Maximum Cassini residual", "family": "fibonacci_golden",
     "formula": r"\max_{1\le n\le N}|F_{n+1}F_{n-1}-F_n^{2}-(-1)^{n}|",
     "evaluator": _eval_eq18, "params": ["n_max"]},
    {"number": 19, "name_ja": "黄金比倒数恒等式残差", "name_en": "Golden-ratio reciprocal residual", "family": "fibonacci_golden",
     "formula": r"|\varphi(\varphi-1)-1|",
     "evaluator": _eval_eq19, "params": []},
    {"number": 20, "name_ja": "黄金比逆冪和", "name_en": "Sum of inverse golden powers", "family": "fibonacci_golden",
     "formula": r"\sum_{k=1}^{K}\varphi^{-k}",
     "evaluator": _eval_eq20, "params": ["k_max"]},
    {"number": 21, "name_ja": "リュカ数", "name_en": "Lucas number", "family": "fibonacci_golden",
     "formula": r"L_n=F_{n-1}+F_{n+1}",
     "evaluator": _eval_eq21, "params": ["n"]},
    {"number": 22, "name_ja": "行列式平方の単位残差", "name_en": "Squared determinant unit residual", "family": "fibonacci_golden",
     "formula": r"|\det(Q^{n})^{2}-1|",
     "evaluator": _eval_eq22, "params": ["n"]},
    {"number": 23, "name_ja": "黄金共役和残差", "name_en": "Golden conjugate sum residual", "family": "fibonacci_golden",
     "formula": r"|\varphi+\psi-1|,\ \psi=(1-\sqrt{5})/2",
     "evaluator": _eval_eq23, "params": []},
    {"number": 24, "name_ja": "フィボナッチ漸化残差", "name_en": "Fibonacci recurrence residual", "family": "fibonacci_golden",
     "formula": r"|F_n-F_{n-1}-F_{n-2}|",
     "evaluator": _eval_eq24, "params": ["n"]},
    {"number": 25, "name_ja": "正弦平均モード", "name_en": "Sine mean mode", "family": "harmonic_trig",
     "formula": r"\langle\sin\theta\rangle",
     "evaluator": _eval_eq25, "params": []},
    {"number": 26, "name_ja": "余弦平均モード", "name_en": "Cosine mean mode", "family": "harmonic_trig",
     "formula": r"\langle\cos\theta\rangle",
     "evaluator": _eval_eq26, "params": []},
    {"number": 27, "name_ja": "ピタゴラス三角残差", "name_en": "Pythagorean trigonometric residual", "family": "harmonic_trig",
     "formula": r"\max_\theta|\sin^{2}\theta+\cos^{2}\theta-1|",
     "evaluator": _eval_eq27, "params": []},
    {"number": 28, "name_ja": "第1モード場のバイアス偏差", "name_en": "Mode-1 field bias deviation", "family": "harmonic_trig",
     "formula": r"|\langle E_1\rangle-c_{\mathrm{bias}}|",
     "evaluator": _eval_eq28, "params": []},
    {"number": 29, "name_ja": "正弦直交積分", "name_en": "Sine orthogonality integral", "family": "harmonic_trig",
     "formula": r"\bigl|\int_0^{2\pi}\sin(k\theta)\,d\theta\bigr|",
     "evaluator": _eval_eq29, "params": ["k"]},
    {"number": 30, "name_ja": "黄金比調和振幅和", "name_en": "Golden harmonic amplitude sum", "family": "harmonic_trig",
     "formula": r"\sum_{k=1}^{6}\varphi^{-k}",
     "evaluator": _eval_eq30, "params": []},
    {"number": 31, "name_ja": "余弦偶関数残差", "name_en": "Cosine evenness residual", "family": "harmonic_trig",
     "formula": r"|\cos t-\cos(-t)|",
     "evaluator": _eval_eq31, "params": ["val"]},
    {"number": 32, "name_ja": "正弦奇関数残差", "name_en": "Sine oddness residual", "family": "harmonic_trig",
     "formula": r"|\sin t+\sin(-t)|",
     "evaluator": _eval_eq32, "params": ["val"]},
    {"number": 33, "name_ja": "正弦RMS", "name_en": "Sine RMS", "family": "harmonic_trig",
     "formula": r"\sqrt{\langle\sin^{2}\theta\rangle}",
     "evaluator": _eval_eq33, "params": []},
    {"number": 34, "name_ja": "合成場平均のバイアス偏差", "name_en": "Composite-field mean bias deviation", "family": "harmonic_trig",
     "formula": r"\bigl|\langle\sum_{k=1}^{6}E_k\rangle-6c_{\mathrm{bias}}\bigr|",
     "evaluator": _eval_eq34, "params": []},
    {"number": 35, "name_ja": "高次モード最大振幅", "name_en": "High-mode maximum amplitude", "family": "harmonic_trig",
     "formula": r"\max_\theta|E_k(\theta)-c_{\mathrm{bias}}|",
     "evaluator": _eval_eq35, "params": ["k"]},
    {"number": 36, "name_ja": "正弦余弦交差平均", "name_en": "Sine-cosine cross mean", "family": "harmonic_trig",
     "formula": r"\langle\sin\theta\cos\theta\rangle",
     "evaluator": _eval_eq36, "params": []},
    {"number": 37, "name_ja": "フィボナッチ行列の跡", "name_en": "Trace of the Fibonacci matrix", "family": "matrix_spectral",
     "formula": r"\mathrm{tr}(Q)=1",
     "evaluator": _eval_eq37, "params": []},
    {"number": 38, "name_ja": "フィボナッチ行列の主固有値", "name_en": "Principal eigenvalue of Q", "family": "matrix_spectral",
     "formula": r"\lambda_{+}(Q)=\varphi",
     "evaluator": _eval_eq38, "params": []},
    {"number": 39, "name_ja": "フィボナッチ行列の副固有値", "name_en": "Secondary eigenvalue of Q", "family": "matrix_spectral",
     "formula": r"\lambda_{-}(Q)=1-\varphi",
     "evaluator": _eval_eq39, "params": []},
    {"number": 40, "name_ja": "冪行列のスペクトル半径残差", "name_en": "Spectral-radius residual of Q^n", "family": "matrix_spectral",
     "formula": r"|\rho(Q^{n})-\varphi^{n}|",
     "evaluator": _eval_eq40, "params": ["n"]},
    {"number": 41, "name_ja": "フィボナッチ行列のフロベニウスノルム", "name_en": "Frobenius norm of Q", "family": "matrix_spectral",
     "formula": r"\|Q\|_F",
     "evaluator": _eval_eq41, "params": []},
    {"number": 42, "name_ja": "特性多項式の黄金比残差", "name_en": "Characteristic polynomial residual at phi", "family": "matrix_spectral",
     "formula": r"|\varphi^{2}-\varphi-1|",
     "evaluator": _eval_eq42, "params": []},
    {"number": 43, "name_ja": "フィボナッチ行列式", "name_en": "Determinant of Q", "family": "matrix_spectral",
     "formula": r"\det(Q)=-1",
     "evaluator": _eval_eq43, "params": []},
    {"number": 44, "name_ja": "ケイリー・ハミルトン残差", "name_en": "Cayley-Hamilton residual", "family": "matrix_spectral",
     "formula": r"\|Q^{2}-Q-I\|_{\max}",
     "evaluator": _eval_eq44, "params": []},
    {"number": 45, "name_ja": "行列冪とフィボナッチ成分残差", "name_en": "Matrix-power Fibonacci entry residual", "family": "matrix_spectral",
     "formula": r"|Q^{n}_{11}-F_{n+1}|+\cdots",
     "evaluator": _eval_eq45, "params": ["n"]},
    {"number": 46, "name_ja": "フィボナッチ行列の条件数", "name_en": "Condition number of Q", "family": "matrix_spectral",
     "formula": r"\kappa(Q)",
     "evaluator": _eval_eq46, "params": []},
    {"number": 47, "name_ja": "冪行列の跡とリュカ数残差", "name_en": "Trace-Lucas residual of Q^n", "family": "matrix_spectral",
     "formula": r"|\mathrm{tr}(Q^{n})-L_n|",
     "evaluator": _eval_eq47, "params": ["n"]},
    {"number": 48, "name_ja": "特異値積と行列式残差", "name_en": "Singular-value product residual", "family": "matrix_spectral",
     "formula": r"|\prod\sigma_i(Q)-|\det Q||",
     "evaluator": _eval_eq48, "params": []},
    {"number": 49, "name_ja": "正規化バイアス定数", "name_en": "Normalization bias constant", "family": "bias_normalization",
     "formula": r"c_{\mathrm{bias}}=1/(6\sqrt{3})",
     "evaluator": _eval_eq49, "params": []},
    {"number": 50, "name_ja": "バイアス正規化恒等式残差", "name_en": "Bias normalization identity residual", "family": "bias_normalization",
     "formula": r"|6 c_{\mathrm{bias}}\sqrt{3}-1|",
     "evaluator": _eval_eq50, "params": []},
    {"number": 51, "name_ja": "標準バイアスでの第8式", "name_en": "Equation 8 at canonical bias", "family": "bias_normalization",
     "formula": r"\mathrm{eq}_8(c_{\mathrm{bias}})",
     "evaluator": _eval_eq51, "params": []},
    {"number": 52, "name_ja": "バイアス逆数と正規化係数の残差", "name_en": "Inverse-bias normalization residual", "family": "bias_normalization",
     "formula": r"|1/c_{\mathrm{bias}}-6\sqrt{3}|",
     "evaluator": _eval_eq52, "params": []},
    {"number": 53, "name_ja": "スケールしたバイアスでの第8式", "name_en": "Equation 8 under scaled bias", "family": "bias_normalization",
     "formula": r"\mathrm{eq}_8(s\cdot c_{\mathrm{bias}})",
     "evaluator": _eval_eq53, "params": ["scale"]},
    {"number": 54, "name_ja": "第8式の1からの偏差", "name_en": "Equation 8 gap from 1", "family": "bias_normalization",
     "formula": r"|\mathrm{eq}_8-1|",
     "evaluator": _eval_eq54, "params": []},
    {"number": 55, "name_ja": "正規化積", "name_en": "Normalization product", "family": "bias_normalization",
     "formula": r"6 c_{\mathrm{bias}}\sqrt{3}",
     "evaluator": _eval_eq55, "params": []},
    {"number": 56, "name_ja": "バイアスと平方根3の積", "name_en": "Bias times square root of 3", "family": "bias_normalization",
     "formula": r"c_{\mathrm{bias}}\sqrt{3}",
     "evaluator": _eval_eq56, "params": []},
    {"number": 57, "name_ja": "バイアス摂動後の第8式偏差", "name_en": "Equation 8 gap after bias perturbation", "family": "bias_normalization",
     "formula": r"|\mathrm{eq}_8(c_{\mathrm{bias}}+\delta)-1|",
     "evaluator": _eval_eq57, "params": ["delta"]},
    {"number": 58, "name_ja": "テンソルノルム込み正規化残差", "name_en": "Tensor-norm normalization residual", "family": "bias_normalization",
     "formula": r"|6 c_{\mathrm{bias}}\langle\|T_7\|\rangle-1|",
     "evaluator": _eval_eq58, "params": []},
    {"number": 59, "name_ja": "正規化分母の逆数", "name_en": "Reciprocal of the normalization denominator", "family": "bias_normalization",
     "formula": r"1/(6\sqrt{3})",
     "evaluator": _eval_eq59, "params": []},
    {"number": 60, "name_ja": "バイアス対フロア比", "name_en": "Bias-to-floor ratio", "family": "bias_normalization",
     "formula": r"c_{\mathrm{bias}}/\varepsilon_{\mathrm{floor}}",
     "evaluator": _eval_eq60, "params": []},
    {"number": 61, "name_ja": "指数減衰因子", "name_en": "Exponential damping factor", "family": "damping_fatigue",
     "formula": r"e^{-f}",
     "evaluator": _eval_eq61, "params": ["fatigue"]},
    {"number": 62, "name_ja": "黄金比減衰と疲労の積", "name_en": "Golden decay times fatigue damping", "family": "damping_fatigue",
     "formula": r"\varphi^{-1}e^{-f}",
     "evaluator": _eval_eq62, "params": ["fatigue"]},
    {"number": 63, "name_ja": "疲労減衰付き循環率", "name_en": "Fatigue-damped circulation rate", "family": "damping_fatigue",
     "formula": r"\mathrm{eq}_8\,e^{-\varepsilon_{\mathrm{floor}} f}",
     "evaluator": _eval_eq63, "params": ["fatigue"]},
    {"number": 64, "name_ja": "疲労付きフロア", "name_en": "Fatigue-aware floor", "family": "damping_fatigue",
     "formula": r"\max(\varepsilon_{\mathrm{floor}}, f\cdot\varepsilon_{\mathrm{floor}})",
     "evaluator": _eval_eq64, "params": ["fatigue"]},
    {"number": 65, "name_ja": "ロジスティック疲労減衰", "name_en": "Logistic fatigue damping", "family": "damping_fatigue",
     "formula": r"1/(1+f)",
     "evaluator": _eval_eq65, "params": ["fatigue"]},
    {"number": 66, "name_ja": "離散減衰後の残存エネルギー", "name_en": "Residual energy after discrete damping", "family": "damping_fatigue",
     "formula": r"\prod_{i=1}^{N}e^{-f/N}",
     "evaluator": _eval_eq66, "params": ["fatigue", "steps"]},
    {"number": 67, "name_ja": "双曲線正接疲労減衰", "name_en": "Hyperbolic-tangent fatigue damping", "family": "damping_fatigue",
     "formula": r"\tanh(1-f)",
     "evaluator": _eval_eq67, "params": ["fatigue"]},
    {"number": 68, "name_ja": "疲労減衰モード振幅", "name_en": "Fatigue-damped mode amplitude", "family": "damping_fatigue",
     "formula": r"\varphi^{-k}e^{-f}",
     "evaluator": _eval_eq68, "params": ["fatigue", "k"]},
    {"number": 69, "name_ja": "累積黄金比疲労減衰", "name_en": "Cumulative golden fatigue damping", "family": "damping_fatigue",
     "formula": r"\prod_{k=1}^{6}e^{-f/\varphi^{k}}",
     "evaluator": _eval_eq69, "params": ["fatigue"]},
    {"number": 70, "name_ja": "疲労回復因子", "name_en": "Fatigue recovery factor", "family": "damping_fatigue",
     "formula": r"1-e^{-1/(f+\varepsilon_{\mathrm{floor}})}",
     "evaluator": _eval_eq70, "params": ["fatigue"]},
    {"number": 71, "name_ja": "疲労正規化位相残差", "name_en": "Fatigue-normalized phase residual", "family": "damping_fatigue",
     "formula": r"|\mathrm{eq}_5|/(1+f)",
     "evaluator": _eval_eq71, "params": ["fatigue"]},
    {"number": 72, "name_ja": "有界な第12式補正量", "name_en": "Bounded equation-12 correction", "family": "damping_fatigue",
     "formula": r"\min(|\delta_{12}|,\varepsilon_{\mathrm{floor}})",
     "evaluator": _eval_eq72, "params": []},
    {"number": 73, "name_ja": "第1・第2モード相関", "name_en": "Mode-1/mode-2 correlation", "family": "coupled_modes",
     "formula": r"\mathrm{corr}(E_1,E_2)",
     "evaluator": _eval_eq73, "params": []},
    {"number": 74, "name_ja": "場平均とテンソルノルムの積", "name_en": "Mean field times tensor norm", "family": "coupled_modes",
     "formula": r"\langle E_1\rangle\langle\|T_7\|\rangle",
     "evaluator": _eval_eq74, "params": []},
    {"number": 75, "name_ja": "第1・第2モード交差積分", "name_en": "Mode-1/mode-2 cross integral", "family": "coupled_modes",
     "formula": r"\int_0^{2\pi}E_1(\theta)E_2(\theta)\,d\theta",
     "evaluator": _eval_eq75, "params": []},
    {"number": 76, "name_ja": "モードエネルギー和", "name_en": "Mode energy sum", "family": "coupled_modes",
     "formula": r"\sum_{k=1}^{6}\langle E_k^{2}\rangle",
     "evaluator": _eval_eq76, "params": []},
    {"number": 77, "name_ja": "第8式と解析正規化の結合残差", "name_en": "Equation 8 analytic coupling residual", "family": "coupled_modes",
     "formula": r"|\mathrm{eq}_8-6 c_{\mathrm{bias}}\sqrt{3}|",
     "evaluator": _eval_eq77, "params": []},
    {"number": 78, "name_ja": "摂動と位相残差の結合", "name_en": "Perturbation-phase coupling", "family": "coupled_modes",
     "formula": r"\mathrm{eq}_2(\pi/4)+\mathrm{eq}_5",
     "evaluator": _eval_eq78, "params": []},
    {"number": 79, "name_ja": "黄金比重み付きモード混合", "name_en": "Golden-weighted mode mixture", "family": "coupled_modes",
     "formula": r"\sum w_k\langle E_k\rangle/\sum w_k,\ w_k=\varphi^{-k}",
     "evaluator": _eval_eq79, "params": []},
    {"number": 80, "name_ja": "隣接モード重なり", "name_en": "Adjacent-mode overlap", "family": "coupled_modes",
     "formula": r"\sum_{k=1}^{5}|\langle E_k E_{k+1}\rangle|",
     "evaluator": _eval_eq80, "params": []},
    {"number": 81, "name_ja": "フィボナッチ重み付き正弦結合", "name_en": "Fibonacci-weighted sine coupling", "family": "coupled_modes",
     "formula": r"\sum_{k=1}^{6}F_k\langle\sin(k\theta)\rangle",
     "evaluator": _eval_eq81, "params": []},
    {"number": 82, "name_ja": "合成場とテンソルの結合平均", "name_en": "Composite field-tensor coupling mean", "family": "coupled_modes",
     "formula": r"\langle(\sum E_k)\|T_7\|\rangle",
     "evaluator": _eval_eq82, "params": []},
    {"number": 83, "name_ja": "二モード位相ロック残差", "name_en": "Two-mode phase-lock residual", "family": "coupled_modes",
     "formula": r"|\langle\sin\theta+\sin 2\theta\rangle|",
     "evaluator": _eval_eq83, "params": []},
    {"number": 84, "name_ja": "交差モードRMS", "name_en": "Cross-mode RMS", "family": "coupled_modes",
     "formula": r"\sqrt{\langle(E_1 E_2)^{2}\rangle}",
     "evaluator": _eval_eq84, "params": []},
    {"number": 85, "name_ja": "粗い格子の第8式", "name_en": "Equation 8 on a coarse grid", "family": "grid_refinement",
     "formula": r"\mathrm{eq}_8(N=1000)",
     "evaluator": _eval_eq85, "params": ["points"]},
    {"number": 86, "name_ja": "細かい格子の第8式", "name_en": "Equation 8 on a fine grid", "family": "grid_refinement",
     "formula": r"\mathrm{eq}_8(N=2000)",
     "evaluator": _eval_eq86, "params": ["points"]},
    {"number": 87, "name_ja": "第8式の格子細分化差", "name_en": "Equation 8 grid-refinement gap", "family": "grid_refinement",
     "formula": r"|\mathrm{eq}_8(2000)-\mathrm{eq}_8(1000)|",
     "evaluator": _eval_eq87, "params": []},
    {"number": 88, "name_ja": "第5式の格子細分化差", "name_en": "Equation 5 grid-refinement gap", "family": "grid_refinement",
     "formula": r"|\mathrm{eq}_5(2000)-\mathrm{eq}_5(1000)|",
     "evaluator": _eval_eq88, "params": []},
    {"number": 89, "name_ja": "第7式ノルムの格子偏差", "name_en": "Equation 7 grid deviation from sqrt(3)", "family": "grid_refinement",
     "formula": r"\max|\|T_7\|-\sqrt{3}|",
     "evaluator": _eval_eq89, "params": []},
    {"number": 90, "name_ja": "台形積分と解析値の差", "name_en": "Trapezoid versus analytic equation-8 gap", "family": "grid_refinement",
     "formula": r"|\mathrm{eq}_8-6 c_{\mathrm{bias}}\sqrt{3}|",
     "evaluator": _eval_eq90, "params": []},
    {"number": 91, "name_ja": "格子間隔", "name_en": "Grid spacing", "family": "grid_refinement",
     "formula": r"\Delta\theta=2\pi/(N-1)",
     "evaluator": _eval_eq91, "params": []},
    {"number": 92, "name_ja": "細格子の第1式", "name_en": "Equation 1 on a 2000-point grid", "family": "grid_refinement",
     "formula": r"\mathrm{eq}_1(N=2000)",
     "evaluator": _eval_eq92, "params": []},
    {"number": 93, "name_ja": "第8式誤差の細分化比", "name_en": "Equation 8 error refinement ratio", "family": "grid_refinement",
     "formula": r"|\mathrm{eq}_8(1000)-1|/(|\mathrm{eq}_8(2000)-1|+\varepsilon_{\mathrm{floor}})",
     "evaluator": _eval_eq93, "params": []},
    {"number": 94, "name_ja": "余弦勾配の離散残差", "name_en": "Discrete cosine-gradient residual", "family": "grid_refinement",
     "formula": r"\max|\nabla\cos\theta+\sin\theta|",
     "evaluator": _eval_eq94, "params": []},
    {"number": 95, "name_ja": "端点周期性残差", "name_en": "Endpoint periodicity residual", "family": "grid_refinement",
     "formula": r"|\sin 0-\sin 2\pi|",
     "evaluator": _eval_eq95, "params": []},
    {"number": 96, "name_ja": "余弦平均の離散連続差", "name_en": "Discrete-continuous cosine-mean gap", "family": "grid_refinement",
     "formula": r"|\langle\cos\theta\rangle-0|",
     "evaluator": _eval_eq96, "params": []},
    {"number": 97, "name_ja": "正弦時間反転残差", "name_en": "Sine time-reversal residual", "family": "conservation_gap",
     "formula": r"|\sin t+\sin(-t)|",
     "evaluator": _eval_eq97, "params": ["val"]},
    {"number": 98, "name_ja": "余弦反転残差", "name_en": "Cosine reversal residual", "family": "conservation_gap",
     "formula": r"|\cos t-\cos(-t)|",
     "evaluator": _eval_eq98, "params": ["val"]},
    {"number": 99, "name_ja": "第6式の失敗ギャップ", "name_en": "Equation 6 failure gap", "family": "conservation_gap",
     "formula": r"1-\mathbf{1}_{\mathrm{eq}_6}",
     "evaluator": _eval_eq99, "params": ["val"]},
    {"number": 100, "name_ja": "余弦微分の保存積分", "name_en": "Conservation integral of cosine derivative", "family": "conservation_gap",
     "formula": r"\bigl|\int\partial_\theta\cos\theta\,d\theta\bigr|",
     "evaluator": _eval_eq100, "params": []},
    {"number": 101, "name_ja": "順逆格子の第8式差", "name_en": "Forward-backward equation-8 gap", "family": "conservation_gap",
     "formula": r"|\mathrm{eq}_8^{\rightarrow}-\mathrm{eq}_8^{\leftarrow}|",
     "evaluator": _eval_eq101, "params": []},
    {"number": 102, "name_ja": "三角エネルギー保存ギャップ", "name_en": "Trigonometric energy conservation gap", "family": "conservation_gap",
     "formula": r"|\langle\sin^{2}\theta+\cos^{2}\theta\rangle-1|",
     "evaluator": _eval_eq102, "params": []},
    {"number": 103, "name_ja": "行列式符号反転残差", "name_en": "Determinant sign-flip residual", "family": "conservation_gap",
     "formula": r"|\det(Q^{n})+\det(Q^{n+1})|",
     "evaluator": _eval_eq103, "params": ["n"]},
    {"number": 104, "name_ja": "黄金比往復残差", "name_en": "Golden-ratio round-trip residual", "family": "conservation_gap",
     "formula": r"|\varphi\cdot\varphi^{-1}-1|",
     "evaluator": _eval_eq104, "params": []},
    {"number": 105, "name_ja": "逆モード場の奇関数残差", "name_en": "Reverse-mode field oddness residual", "family": "conservation_gap",
     "formula": r"\max|E_{-k}-(c_{\mathrm{bias}}-\sin(k\theta)/\varphi^{k})|",
     "evaluator": _eval_eq105, "params": ["k"]},
    {"number": 106, "name_ja": "テンソルノルム分散", "name_en": "Tensor-norm variance", "family": "conservation_gap",
     "formula": r"\mathrm{Var}(\|T_7\|)",
     "evaluator": _eval_eq106, "params": []},
    {"number": 107, "name_ja": "摂動の可逆ギャップ", "name_en": "Perturbation reversibility gap", "family": "conservation_gap",
     "formula": r"|\mathrm{eq}_2(\theta)+\mathrm{eq}_2(-\theta)-2|",
     "evaluator": _eval_eq107, "params": ["theta_val", "epsilon"]},
    {"number": 108, "name_ja": "第8式と第12式のホロノミーギャップ", "name_en": "Equation 8/12 holonomy gap", "family": "conservation_gap",
     "formula": r"|\mathrm{eq}_8-\mathrm{eq}_{12}|",
     "evaluator": _eval_eq108, "params": []},
    {"number": 109, "name_ja": "選択診断残差の平均", "name_en": "Mean of selected diagnostic residuals", "family": "composite_hypothesis",
     "formula": r"\langle r_{\mathrm{Cassini}},r_{\varphi},r_{\mathrm{Pyth}},r_{\mathrm{bias}},r_8,r_{\mathrm{rev}},r_{\mathrm{round}}\rangle",
     "evaluator": _eval_eq109, "params": []},
    {"number": 110, "name_ja": "保存ギャップの最大値", "name_en": "Maximum conservation gap", "family": "composite_hypothesis",
     "formula": r"\max(g_{\mathrm{Cassini}},g_{\mathrm{field}},g_8,g_{\mathrm{cons}},g_{\mathrm{energy}},g_{T7},g_{8,12})",
     "evaluator": _eval_eq110, "params": []},
    {"number": 111, "name_ja": "複合仮説循環指標", "name_en": "Composite hypothesis circulation index", "family": "composite_hypothesis",
     "formula": r"\mathrm{eq}_8-\min(r_{109}+g_{110},\varepsilon_{\mathrm{floor}})",
     "evaluator": _eval_eq111, "params": []},
]


def _build_record(spec: dict[str, Any]) -> dict[str, Any]:
    number = spec["number"]
    is_core = number <= 8
    family = spec["family"]
    return {
        "id": f"eq{number}",
        "number": number,
        "name_ja": spec["name_ja"],
        "name_en": spec["name_en"],
        "family": family,
        "family_ja": FAMILY_INFO[family]["name_ja"],
        "family_en": FAMILY_INFO[family]["name_en"],
        "category": family,
        "formula": spec["formula"],
        "epistemic_label": CORE_LABEL if is_core else HYPOTHESIS_LABEL,
        "epistemic_label_en": CORE_LABEL_EN if is_core else HYPOTHESIS_LABEL_EN,
        "physical_validity": PHYSICAL_VALIDITY,
        "parameters": list(spec["params"]),
        "source": (
            "sakagami_equations.py" if is_core
            else "sakagami_equations_extension.py" if number <= 12
            else "sakagami_equations_111.py"
        ),
    }


if len(_SPECS) != EQUATION_COUNT:
    raise RuntimeError(f"catalog must contain {EQUATION_COUNT} equations, got {len(_SPECS)}")
if [spec["number"] for spec in _SPECS] != list(range(1, EQUATION_COUNT + 1)):
    raise RuntimeError("catalog numbers must be 1..111 in order")

_CATALOG = [_build_record(spec) for spec in _SPECS]
_EVALUATORS = {spec["number"]: spec["evaluator"] for spec in _SPECS}
_BY_ID = {record["id"]: record for record in _CATALOG}


def _normalize_equation_key(eq_id: str | int) -> int:
    if isinstance(eq_id, bool):
        raise ValueError("equation id must be eq1..eq111 or an integer 1..111")
    if isinstance(eq_id, (int, np.integer)):
        number = int(eq_id)
    elif isinstance(eq_id, str):
        text = eq_id.strip().lower()
        if text.startswith("eq"):
            text = text[2:]
        if not text.isdigit():
            raise ValueError("equation id must be eq1..eq111 or an integer 1..111")
        number = int(text)
    else:
        raise ValueError("equation id must be eq1..eq111 or an integer 1..111")
    if not 1 <= number <= EQUATION_COUNT:
        raise ValueError("equation id must be eq1..eq111 or an integer 1..111")
    return number


def list_equations() -> list[dict[str, Any]]:
    """Return metadata for eq1..eq111. Evaluators are omitted."""
    return [dict(record) for record in _CATALOG]


def get_equation(eq_id: str | int) -> dict[str, Any]:
    """Return metadata for one equation."""
    return dict(_CATALOG[_normalize_equation_key(eq_id) - 1])


def family_breakdown() -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in _CATALOG:
        counts[record["family"]] = counts.get(record["family"], 0) + 1
    return counts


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
    return _finite_result(_EVALUATORS[number](ctx, **params))


def evaluate_all(num_points: int = DEFAULT_NUM_POINTS) -> dict[str, Any]:
    """Evaluate eq1..eq111 on default inputs and report measured counts."""
    ctx = _EvalContext(num_points=num_points)
    results = []
    finite_count = 0
    hypothesis_count = 0
    for record in _CATALOG:
        value = evaluate_equation(record["id"], context=ctx)
        finite = math.isfinite(value)
        if finite:
            finite_count += 1
        if record["epistemic_label"] == HYPOTHESIS_LABEL:
            hypothesis_count += 1
        results.append({
            "id": record["id"],
            "number": record["number"],
            "value": value,
            "finite": finite,
            "epistemic_label": record["epistemic_label"],
            "physical_validity": record["physical_validity"],
            "family": record["family"],
        })
    return {
        "laboratory_version": LABORATORY_VERSION,
        "catalog_version": CATALOG_VERSION,
        "core_version": CORE_VERSION,
        "extension_version": EXTENSION_VERSION,
        "equation_count": len(results),
        "finite_count": finite_count,
        "hypothesis_count": hypothesis_count,
        "core_check_count": len(results) - hypothesis_count,
        "family_breakdown": family_breakdown(),
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "num_points": ctx.num_points,
        "results": results,
        "note": (
            "eq1-eq8 are selected-input numerical checks. "
            "eq9-eq111 are hypotheses. "
            "Finite numerical values are not physical validation."
        ),
    }


def export_catalog() -> dict[str, Any]:
    """Return the machine-readable 111-equation catalog."""
    families = []
    counts = family_breakdown()
    for key, info in FAMILY_INFO.items():
        families.append({
            "id": key,
            "name_ja": info["name_ja"],
            "name_en": info["name_en"],
            "range": list(info["range"]),
            "count": counts[key],
        })
    return {
        "name": "sakagami-circulation-equations-111",
        "laboratory_version": LABORATORY_VERSION,
        "catalog_version": CATALOG_VERSION,
        "equation_count": EQUATION_COUNT,
        "core_equations": 8,
        "hypothesis_equations": 103,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "epistemic_policy": {
            "eq1_eq8": CORE_LABEL,
            "eq9_eq111": HYPOTHESIS_LABEL,
            "note": (
                "eq9-eq111 are exploratory supplementary hypotheses derived from "
                "the core 8 equations and their building blocks. They are not "
                "physically verified laws."
            ),
        },
        "families": families,
        "equations": list_equations(),
        "history": [
            {
                "value": 0.81649658,
                "status": "RESOLVED_INPUT_ERROR",
                "note": "sqrt3 was checked as sqrt2; record kept",
            }
        ],
    }


def write_catalog(path: Path | None = None) -> Path:
    target = Path(path) if path is not None else CATALOG_PATH
    target.write_text(json.dumps(export_catalog(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--points", type=int, default=DEFAULT_NUM_POINTS)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--write-catalog", action="store_true")
    parser.add_argument("--equation", type=str, default=None)
    args = parser.parse_args(argv)
    try:
        if args.write_catalog:
            path = write_catalog()
            print(f"wrote {path}")
            return 0
        if args.equation:
            record = get_equation(args.equation)
            value = evaluate_equation(args.equation, num_points=args.points)
            payload = {**record, "value": value}
            print(json.dumps(payload, ensure_ascii=False, indent=2) if args.json else f"{record['id']}: {value}")
            return 0
        summary = evaluate_all(num_points=args.points)
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print(f"阪上循環方程式群 111式カタログ laboratory v{LABORATORY_VERSION}")
            print("eq1-eq8: 観測・数値検算対象 / eq9-eq111: 仮説。物理的妥当性は未検証。")
            print(f"equation_count={summary['equation_count']} finite_count={summary['finite_count']}")
            print(f"hypothesis_count={summary['hypothesis_count']} physical_validity={summary['physical_validity']}")
            for family, count in summary["family_breakdown"].items():
                print(f"  {family}: {count}")
        return 0 if summary["finite_count"] == summary["equation_count"] else 1
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
