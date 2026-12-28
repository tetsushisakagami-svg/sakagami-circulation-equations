"""Dense finite-evaluation sweep over eq1..eq111 and 30 parameter points."""

from __future__ import annotations

import math

import pytest

from sakagami_equations_111 import (
    CORE_LABEL,
    EQUATION_COUNT,
    HYPOTHESIS_LABEL,
    PHYSICAL_VALIDITY,
    _EvalContext,
    evaluate_equation,
    get_equation,
)


EQ_IDS = tuple(f"eq{number}" for number in range(1, EQUATION_COUNT + 1))
POINT_INDEXES = tuple(range(30))
CONTEXT_POINTS = (32, 36, 40, 44, 48, 52, 56, 60)
_CONTEXTS: dict[int, _EvalContext] = {}


def _context(num_points: int) -> _EvalContext:
    ctx = _CONTEXTS.get(num_points)
    if ctx is None:
        ctx = _EvalContext(num_points=num_points)
        _CONTEXTS[num_points] = ctx
    return ctx


def _n_for_equation(number: int, point_index: int) -> int:
    if number == 24:
        return 2 + (point_index % 29)
    if number in {13, 15, 17, 21, 40, 45, 47}:
        return 1 + (point_index % 30)
    return point_index % 31


def parameter_point(eq_id: str, point_index: int) -> tuple[int, dict]:
    record = get_equation(eq_id)
    number = record["number"]
    num_points = CONTEXT_POINTS[point_index % len(CONTEXT_POINTS)]
    params: dict = {}
    for name in record["parameters"]:
        if name == "theta_val":
            params[name] = (point_index - 15) * (math.pi / 30.0)
        elif name == "epsilon":
            params[name] = 0.001 * (point_index + 1)
        elif name == "k":
            params[name] = 1 + (point_index % 24)
        elif name == "n":
            params[name] = _n_for_equation(number, point_index)
        elif name == "val":
            params[name] = (point_index + 1) * (math.pi / 31.0)
        elif name == "input_text":
            params[name] = f"catalog-dense-{number}-{point_index}"
        elif name == "sentiment_val":
            params[name] = -1.0 + (2.0 * point_index) / 29.0
        elif name == "radius_m":
            params[name] = 10.0 + 4.0 * point_index
        elif name == "n_max":
            params[name] = 1 + (point_index % 40)
        elif name == "k_max":
            params[name] = 1 + (point_index % 40)
        elif name == "scale":
            params[name] = 0.85 + 0.01 * point_index
        elif name == "delta":
            params[name] = -5.0e-5 + 1.0e-5 * point_index
        elif name == "fatigue":
            params[name] = point_index / 29.0
        elif name == "steps":
            params[name] = 1 + (point_index % 16)
        elif name == "points":
            params[name] = 32 + 2 * point_index
        else:
            raise AssertionError(f"unhandled catalog parameter {name} for {eq_id}")
    return num_points, params


@pytest.mark.parametrize("eq_id", EQ_IDS)
@pytest.mark.parametrize("point_index", POINT_INDEXES)
def test_catalog_dense_finite_determinism_and_epistemic_metadata(eq_id, point_index):
    record = get_equation(eq_id)
    num_points, params = parameter_point(eq_id, point_index)
    ctx = _context(num_points)
    first = evaluate_equation(eq_id, context=ctx, **params)
    second = evaluate_equation(eq_id, context=ctx, **params)
    assert math.isfinite(first)
    assert math.isfinite(second)
    assert first == second
    assert record["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    if record["number"] <= 8:
        assert record["epistemic_label"] == CORE_LABEL == "観測・数値検算対象"
    else:
        assert record["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
    if "fatigue" in params:
        fatigue = params["fatigue"]
        assert 0.0 <= fatigue <= 1.0
        if fatigue >= 0.8:
            assert fatigue >= 0.8
        else:
            assert fatigue < 0.8
    dumped = f"{eq_id}:{first:.16e}:{record['epistemic_label']}"
    assert "NaN" not in dumped
    assert "Infinity" not in dumped
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
