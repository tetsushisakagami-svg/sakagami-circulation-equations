#!/usr/bin/env python3
"""Spec-only recompute of eq1-eq11111 from docs/equations_11111_spec.md.

This module is written from the published generation rules. It does not import
sakagami_equations, sakagami_equations_extension, sakagami_equations_111, or
sakagami_equations_11111. Numerical reproducibility only.
physical_validity remains NOT_VERIFIED.
"""

from __future__ import annotations

import hashlib
import math
from typing import Any

import numpy as np

_trapezoid = getattr(np, "trapezoid", None) or np.trapz

N_DEFAULT = 2000
PHYSICAL_FLOOR = 1e-9
PHI = (1.0 + math.sqrt(5.0)) / 2.0
C_BIAS = 1.0 / (6.0 * math.sqrt(3.0))
SQRT3 = math.sqrt(3.0)
HARMONY = 1.111
RESONANCE_RADIUS_M = 111.0
DEFAULT_EQ9_TEXT = "Kindrithia_OSeirunessa"


def _grid(num_points: int) -> np.ndarray:
    return np.linspace(0.0, 2.0 * math.pi, int(num_points))


def _field(theta: np.ndarray, k: int, bias: float = C_BIAS) -> np.ndarray:
    return bias + (np.sin(k * theta) / (PHI ** k))


def _t7(theta: np.ndarray) -> np.ndarray:
    return np.sqrt(np.cos(theta) ** 2 + np.sin(theta) ** 2 + 1.0 + 1.0)


def _e_sum(theta: np.ndarray, bias: float = C_BIAS) -> np.ndarray:
    return sum(_field(theta, k, bias) for k in range(1, 7))


def _eq8(num_points: int, bias: float = C_BIAS) -> float:
    theta = _grid(num_points)
    integrand = _e_sum(theta, bias) * _t7(theta)
    return float(abs(float(_trapezoid(integrand, theta))) / (2.0 * math.pi))


def _eq5(num_points: int) -> float:
    theta = _grid(num_points)
    return float(np.mean(np.gradient(np.cos(theta), theta)))


def _eq1(num_points: int) -> float:
    theta = _grid(num_points)
    return float(max(float(np.min(np.abs(np.sin(theta)))), PHYSICAL_FLOOR))


def _eq9(input_text: str = DEFAULT_EQ9_TEXT) -> float:
    digest = hashlib.sha256(input_text.encode("utf-8")).hexdigest()
    val_a = int(digest[:8], 16) / (16 ** 8)
    val_b = int(digest[8:16], 16) / (16 ** 8)
    tensor = np.array([[val_a, val_b], [val_b, -val_a]])
    norm = float(np.linalg.norm(tensor))
    return float(norm * np.log(norm + 1.0))


def _eq10(sentiment_val: float) -> float:
    shifted = np.tanh(sentiment_val) + np.tanh(-sentiment_val * HARMONY)
    return float(abs(shifted) + PHYSICAL_FLOOR)


def _eq11(radius_m: float) -> float:
    if radius_m > RESONANCE_RADIUS_M:
        return float(PHYSICAL_FLOOR * np.exp(-(radius_m - RESONANCE_RADIUS_M) / 10.0))
    factor = 1.0 - (radius_m / RESONANCE_RADIUS_M) ** 2
    return float(HARMONY * (PHI ** factor))


def _delta() -> float:
    eq9_val = _eq9(DEFAULT_EQ9_TEXT)
    eq10_val = _eq10(-0.8)
    eq11_val = _eq11(0.0)
    return float((eq10_val / (eq9_val + eq11_val)) * PHYSICAL_FLOOR)


def _eq12(num_points: int) -> float:
    return float(_eq8(num_points) - _delta())


def _fibonacci(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def _lucas(n: int) -> int:
    if n == 0:
        return 2
    return _fibonacci(n - 1) + _fibonacci(n + 1)


def _q_power(n: int) -> tuple[int, int, int, int]:
    a, b, c, d = 1, 0, 0, 1
    for _ in range(n):
        a, b, c, d = a + b, a, c + d, c
    return a, b, c, d


def _q_matrix() -> np.ndarray:
    return np.array([[1.0, 1.0], [1.0, 0.0]], dtype=float)


def _matrix_det(n: int) -> int:
    a, b, c, d = _q_power(n)
    return a * d - b * c


def _safe_corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(a, b)[0, 1])


class _BaseCache:
    def __init__(self, num_points: int = N_DEFAULT):
        self.num_points = num_points
        self.theta = _grid(num_points)
        self._values: dict[int, float] = {}

    def value(self, number: int) -> float:
        if number not in self._values:
            self._values[number] = evaluate_base(number, self.num_points, self)
        return self._values[number]


def evaluate_base(number: int, num_points: int = N_DEFAULT, cache: _BaseCache | None = None) -> float:
    theta = cache.theta if cache is not None and cache.num_points == num_points else _grid(num_points)

    def base(other: int) -> float:
        if cache is not None and cache.num_points == num_points:
            return cache.value(other)
        return evaluate_base(other, num_points)

    if number == 1:
        return _eq1(num_points)
    if number == 2:
        return float(1.0 + 0.01 * math.sin(math.pi / 4))
    if number == 3:
        return float(np.mean(_field(theta, 1)))
    if number == 4:
        return float(_matrix_det(5))
    if number == 5:
        return _eq5(num_points)
    if number == 6:
        val = math.pi / 3
        return 1.0 if bool(np.isclose(np.sin(val), -np.sin(-val))) else 0.0
    if number == 7:
        return float(_t7(theta)[0])
    if number == 8:
        return _eq8(num_points)
    if number == 9:
        return _eq9(DEFAULT_EQ9_TEXT)
    if number == 10:
        return _eq10(-0.5)
    if number == 11:
        return _eq11(50.0)
    if number == 12:
        return _eq12(num_points)
    if number == 13:
        n = 5
        return float(_fibonacci(n + 1) * _fibonacci(n - 1) - _fibonacci(n) ** 2 - ((-1) ** n))
    if number == 14:
        return float(abs(PHI ** 2 - PHI - 1.0))
    if number == 15:
        n = 10
        binet = (PHI ** n - (1.0 - PHI) ** n) / math.sqrt(5.0)
        return float(abs(round(binet) - _fibonacci(n)))
    if number == 16:
        return float(PHI ** (-6))
    if number == 17:
        n = 20
        return float(abs(_fibonacci(n + 1) / _fibonacci(n) - PHI))
    if number == 18:
        worst = 0.0
        for n in range(1, 13):
            residual = _fibonacci(n + 1) * _fibonacci(n - 1) - _fibonacci(n) ** 2 - ((-1) ** n)
            worst = max(worst, abs(residual))
        return float(worst)
    if number == 19:
        return float(abs(PHI * (PHI - 1.0) - 1.0))
    if number == 20:
        return float(sum(PHI ** (-k) for k in range(1, 7)))
    if number == 21:
        return float(_lucas(8))
    if number == 22:
        det = _matrix_det(5)
        return float(abs(det * det - 1))
    if number == 23:
        psi = (1.0 - math.sqrt(5.0)) / 2.0
        return float(abs(PHI + psi - 1.0))
    if number == 24:
        n = 12
        return float(abs(_fibonacci(n) - _fibonacci(n - 1) - _fibonacci(n - 2)))
    if number == 25:
        return float(np.mean(np.sin(theta)))
    if number == 26:
        return float(np.mean(np.cos(theta)))
    if number == 27:
        residual = np.sin(theta) ** 2 + np.cos(theta) ** 2 - 1.0
        return float(np.max(np.abs(residual)))
    if number == 28:
        return float(abs(float(np.mean(_field(theta, 1))) - C_BIAS))
    if number == 29:
        return float(abs(float(_trapezoid(np.sin(1 * theta), theta))))
    if number == 30:
        return float(sum(1.0 / (PHI ** k) for k in range(1, 7)))
    if number == 31:
        val = math.pi / 3
        return float(abs(math.cos(val) - math.cos(-val)))
    if number == 32:
        val = math.pi / 3
        return float(abs(math.sin(val) + math.sin(-val)))
    if number == 33:
        samples = np.sin(theta)
        return float(np.sqrt(np.mean(samples ** 2)))
    if number == 34:
        return float(abs(float(np.mean(_e_sum(theta))) - 6.0 * C_BIAS))
    if number == 35:
        return float(np.max(np.abs(_field(theta, 6) - C_BIAS)))
    if number == 36:
        return float(np.mean(np.sin(theta) * np.cos(theta)))
    if number == 37:
        return float(np.trace(_q_matrix()))
    if number == 38:
        eigvals = np.sort(np.real(np.linalg.eigvals(_q_matrix())))
        return float(eigvals[-1])
    if number == 39:
        eigvals = np.sort(np.real(np.linalg.eigvals(_q_matrix())))
        return float(eigvals[0])
    if number == 40:
        powered = np.linalg.matrix_power(_q_matrix(), 5)
        radius = float(np.max(np.abs(np.linalg.eigvals(powered))))
        return float(abs(radius - PHI ** 5))
    if number == 41:
        return float(np.linalg.norm(_q_matrix(), ord="fro"))
    if number == 42:
        return float(abs(PHI ** 2 - PHI - 1.0))
    if number == 43:
        return float(np.linalg.det(_q_matrix()))
    if number == 44:
        q = _q_matrix()
        residual = q @ q - q - np.eye(2)
        return float(np.max(np.abs(residual)))
    if number == 45:
        a, b, c, d = _q_power(5)
        return float(
            abs(a - _fibonacci(6))
            + abs(b - _fibonacci(5))
            + abs(c - _fibonacci(5))
            + abs(d - _fibonacci(4))
        )
    if number == 46:
        return float(np.linalg.cond(_q_matrix()))
    if number == 47:
        powered = np.linalg.matrix_power(_q_matrix(), 6)
        return float(abs(float(np.trace(powered)) - _lucas(6)))
    if number == 48:
        singular = np.linalg.svd(_q_matrix(), compute_uv=False)
        return float(abs(float(np.prod(singular)) - abs(float(np.linalg.det(_q_matrix())))))
    if number == 49:
        return float(C_BIAS)
    if number == 50:
        return float(abs(6.0 * C_BIAS * math.sqrt(3.0) - 1.0))
    if number == 51:
        return _eq8(num_points)
    if number == 52:
        return float(abs((1.0 / C_BIAS) - 6.0 * math.sqrt(3.0)))
    if number == 53:
        return _eq8(num_points, C_BIAS * 1.01)
    if number == 54:
        return float(abs(_eq8(num_points) - 1.0))
    if number == 55:
        return float(6.0 * C_BIAS * math.sqrt(3.0))
    if number == 56:
        return float(C_BIAS * math.sqrt(3.0))
    if number == 57:
        return float(abs(_eq8(num_points, C_BIAS + 1e-4) - 1.0))
    if number == 58:
        t7 = float(np.mean(_t7(theta)))
        return float(abs(6.0 * C_BIAS * t7 - 1.0))
    if number == 59:
        return float(1.0 / (6.0 * math.sqrt(3.0)))
    if number == 60:
        return float(C_BIAS / PHYSICAL_FLOOR)
    if number == 61:
        return float(math.exp(-0.2))
    if number == 62:
        return float((1.0 / PHI) * math.exp(-0.2))
    if number == 63:
        return float(_eq8(num_points) * math.exp(-PHYSICAL_FLOOR * 0.2))
    if number == 64:
        return float(max(PHYSICAL_FLOOR, 0.2 * PHYSICAL_FLOOR))
    if number == 65:
        return float(1.0 / (1.0 + 0.2))
    if number == 66:
        energy = 1.0
        decay = math.exp(-0.2 / 8)
        for _ in range(8):
            energy *= decay
        return float(energy)
    if number == 67:
        return float(math.tanh(1.0 - 0.2))
    if number == 68:
        return float((PHI ** (-3)) * math.exp(-0.2))
    if number == 69:
        product = 1.0
        for k in range(1, 7):
            product *= math.exp(-0.2 / (PHI ** k))
        return float(product)
    if number == 70:
        return float(1.0 - math.exp(-1.0 / (0.2 + PHYSICAL_FLOOR)))
    if number == 71:
        return float(abs(_eq5(num_points)) / (1.0 + 0.2))
    if number == 72:
        return float(min(abs(_delta()), PHYSICAL_FLOOR))
    if number == 73:
        return _safe_corr(_field(theta, 1), _field(theta, 2))
    if number == 74:
        return float(np.mean(_field(theta, 1))) * float(np.mean(_t7(theta)))
    if number == 75:
        return float(_trapezoid(_field(theta, 1) * _field(theta, 2), theta))
    if number == 76:
        return float(sum(float(np.mean(_field(theta, k) ** 2)) for k in range(1, 7)))
    if number == 77:
        analytic = 6.0 * C_BIAS * math.sqrt(3.0)
        return float(abs(_eq8(num_points) - analytic))
    if number == 78:
        eq2 = 1.0 + 0.01 * math.sin(math.pi / 4)
        return float(eq2 + _eq5(num_points))
    if number == 79:
        weights = np.array([PHI ** (-k) for k in range(1, 7)], dtype=float)
        means = np.array([float(np.mean(_field(theta, k))) for k in range(1, 7)], dtype=float)
        return float(np.dot(weights, means) / np.sum(weights))
    if number == 80:
        overlap = 0.0
        for k in range(1, 6):
            overlap += abs(float(np.mean(_field(theta, k) * _field(theta, k + 1))))
        return float(overlap)
    if number == 81:
        total = 0.0
        for k in range(1, 7):
            total += _fibonacci(k) * float(np.mean(np.sin(k * theta)))
        return float(total)
    if number == 82:
        return float(np.mean(_e_sum(theta) * _t7(theta)))
    if number == 83:
        mixed = np.sin(theta) + np.sin(2.0 * theta)
        return float(abs(float(np.mean(mixed))))
    if number == 84:
        coupled = _field(theta, 1) * _field(theta, 2)
        return float(np.sqrt(np.mean(coupled ** 2)))
    if number == 85:
        return _eq8(1000)
    if number == 86:
        return _eq8(2000)
    if number == 87:
        return float(abs(_eq8(2000) - _eq8(1000)))
    if number == 88:
        return float(abs(_eq5(2000) - _eq5(1000)))
    if number == 89:
        norms = _t7(_grid(2000))
        return float(np.max(np.abs(norms - math.sqrt(3.0))))
    if number == 90:
        analytic = 6.0 * C_BIAS * math.sqrt(3.0)
        return float(abs(_eq8(num_points) - analytic))
    if number == 91:
        return float(2.0 * math.pi / (num_points - 1))
    if number == 92:
        return _eq1(2000)
    if number == 93:
        coarse = abs(_eq8(1000) - 1.0)
        fine = abs(_eq8(2000) - 1.0)
        return float(coarse / (fine + PHYSICAL_FLOOR))
    if number == 94:
        numeric = np.gradient(np.cos(theta), theta)
        analytic = -np.sin(theta)
        interior = slice(1, -1)
        return float(np.max(np.abs(numeric[interior] - analytic[interior])))
    if number == 95:
        return float(abs(math.sin(0.0) - math.sin(2.0 * math.pi)))
    if number == 96:
        discrete = float(np.mean(np.cos(theta)))
        return float(abs(discrete - 0.0))
    if number == 97:
        val = math.pi / 3
        return float(abs(math.sin(val) + math.sin(-val)))
    if number == 98:
        val = math.pi / 3
        return float(abs(math.cos(val) - math.cos(-val)))
    if number == 99:
        val = math.pi / 3
        matched = bool(np.isclose(np.sin(val), -np.sin(-val)))
        return 0.0 if matched else 1.0
    if number == 100:
        derivative = np.gradient(np.cos(theta), theta)
        return float(abs(float(_trapezoid(derivative, theta))))
    if number == 101:
        forward = _eq8(num_points)
        reversed_theta = theta[::-1]
        e_sum = sum(C_BIAS + (np.sin(k * reversed_theta) / (PHI ** k)) for k in range(1, 7))
        t7 = np.sqrt(np.cos(reversed_theta) ** 2 + np.sin(reversed_theta) ** 2 + 1.0 + 1.0)
        backward = abs(float(_trapezoid(e_sum * t7, reversed_theta))) / (2.0 * math.pi)
        return float(abs(forward - backward))
    if number == 102:
        energy = np.sin(theta) ** 2 + np.cos(theta) ** 2
        return float(abs(float(np.mean(energy)) - 1.0))
    if number == 103:
        return float(abs(_matrix_det(5) + _matrix_det(6)))
    if number == 104:
        return float(abs(PHI * (1.0 / PHI) - 1.0))
    if number == 105:
        reverse_field = C_BIAS + (np.sin(-3 * theta) / (PHI ** 3))
        expected = C_BIAS - (np.sin(3 * theta) / (PHI ** 3))
        return float(np.max(np.abs(reverse_field - expected)))
    if number == 106:
        return float(np.var(_t7(theta)))
    if number == 107:
        theta_val = math.pi / 4
        epsilon = 0.01
        forward = 1.0 + epsilon * math.sin(theta_val)
        backward = 1.0 + epsilon * math.sin(-theta_val)
        return float(abs(forward + backward - 2.0))
    if number == 108:
        return float(abs(_eq8(num_points) - _eq12(num_points)))
    if number == 109:
        residuals = [
            abs(base(13)),
            abs(base(14)),
            abs(base(27)),
            abs(base(50)),
            abs(base(54)),
            abs(base(97)),
            abs(base(104)),
        ]
        return float(np.mean(residuals))
    if number == 110:
        gaps = [
            abs(base(18)),
            abs(base(34)),
            abs(base(77)),
            abs(base(100)),
            abs(base(102)),
            abs(base(106)),
            abs(base(108)),
        ]
        return float(max(gaps))
    if number == 111:
        diagnostic = base(109) + base(110)
        return float(_eq8(num_points) - min(diagnostic, PHYSICAL_FLOOR))
    raise ValueError(f"base equation out of range: {number}")


def safe_div(numerator: float, denominator: float) -> float:
    if abs(denominator) < PHYSICAL_FLOOR:
        signed = math.copysign(PHYSICAL_FLOOR, denominator if denominator != 0.0 else 1.0)
        return numerator / signed
    return numerator / denominator


def evaluate_correction(number: int, cache: _BaseCache) -> float:
    offset = number - 112
    family_index = offset // 1000
    mode = offset % 1000
    base_number = 1 + (mode % 111)
    t = (mode + 1) / 1000.0
    phase = 2.0 * math.pi * t
    amplitude = 1e-3 * (1.0 + (mode % 17) / 17.0)
    b = cache.value(base_number)
    if family_index == 0:
        return float(b + amplitude * math.sin(phase) * C_BIAS)
    if family_index == 1:
        return float(b * (1.0 + amplitude * math.cos(phase)))
    if family_index == 2:
        return float((1.0 - amplitude) * b + amplitude * safe_div(PHI, 1.0 + t))
    if family_index == 3:
        return float(b + amplitude * math.tanh(b) * C_BIAS * math.cos(phase))
    if family_index == 4:
        return float(
            b
            + amplitude * (math.sin(phase) ** 2 + math.cos(phase) ** 2 - 1.0)
            + amplitude * 1e-6 * math.sin(phase)
        )
    if family_index == 5:
        return float(b + amplitude * math.tanh(cache.value(8) - b) * math.sin(phase))
    if family_index == 6:
        return float(b * math.cos(amplitude * phase) + amplitude * math.sin(phase))
    if family_index == 7:
        return float(b + amplitude * safe_div(math.sin(phase), PHI))
    if family_index == 8:
        core_mean = sum(cache.value(k) for k in range(1, 9)) / 8.0
        return float((1.0 - amplitude) * b + amplitude * core_mean * math.cos(phase))
    if family_index == 9:
        return float(b * math.exp(-amplitude * t) + amplitude * PHYSICAL_FLOOR * math.sin(phase))
    if family_index == 10:
        inner = cache.value(1) + safe_div(cache.value(7), SQRT3) - 1.0 + C_BIAS * math.sin(phase)
        return float(b + amplitude * math.tanh(inner))
    raise ValueError(f"correction family out of range: {number}")


def evaluate_equation(number: int, num_points: int = N_DEFAULT, cache: _BaseCache | None = None) -> float:
    if number <= 111:
        return evaluate_base(number, num_points, cache)
    ctx = cache if cache is not None else _BaseCache(num_points)
    return evaluate_correction(number, ctx)


def recompute_all(num_points: int = N_DEFAULT) -> list[float]:
    cache = _BaseCache(num_points)
    return [evaluate_equation(number, num_points, cache) for number in range(1, 11112)]


def check_against_jsonl(path: str | None = None) -> int:
    import json
    from pathlib import Path

    jsonl = Path(path) if path else Path(__file__).resolve().parents[1] / "verification" / "equations_11111_verification.jsonl"
    values = recompute_all()
    mismatches = 0
    with jsonl.open(encoding="utf-8") as handle:
        for index, line in enumerate(handle, 1):
            row = json.loads(line)
            expected = float(row["expected_value"])
            observed = values[index - 1]
            atol = float(row["atol"])
            rtol = float(row["rtol"])
            if abs(observed - expected) > atol + rtol * abs(expected):
                mismatches += 1
    return mismatches


def module_imports_evaluators() -> bool:
    banned = (
        "sakagami_equations",
        "sakagami_equations_extension",
        "sakagami_equations_111",
        "sakagami_equations_11111",
    )
    source = open(__file__, encoding="utf-8").read()
    return any(f"import {name}" in source or f"from {name}" in source for name in banned)


if __name__ == "__main__":
    import sys

    failed = check_against_jsonl()
    print(f"spec_recompute_mismatch={failed}")
    raise SystemExit(0 if failed == 0 else 1)
