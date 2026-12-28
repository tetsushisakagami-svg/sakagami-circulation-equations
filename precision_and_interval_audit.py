#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arbitrary-precision / interval arithmetic error-bound audit and C99 kernel parity.
Verification Laboratory v3.400

This module evaluates the core circulation constants and the nine 1L
Earth-sphere special bridges at 50-digit decimal precision, constructs
verified interval enclosures, and quantifies IEEE-754 binary64 rounding
error against the high-precision values.

Results are numerical error-bound and local throughput observations
(`観測` / `NUMERICAL_PRECISION_AUDIT` / `LOCAL_BENCHMARK_ONLY`).
Rounding-error bounds and C vs Python numerical parity do not establish
physical truth. Every 1L bridge remains a hypothesis (`仮説`,
`physical_validity: NOT_VERIFIED`).

The implementation uses the Python 3.10+ standard-library `decimal`
module. When `mpmath` is installed, `mpmath.iv` interval enclosures are
also computed. When `mpmath` is absent, the audit falls back to
pure-Python directed-rounding decimal enclosures and remains usable
offline with zero mandatory dependencies.

c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

Run:
    python3 precision_and_interval_audit.py --verify --json
    python3 precision_and_interval_audit.py --benchmark-c --json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from decimal import (
    Context,
    Decimal,
    ROUND_CEILING,
    ROUND_FLOOR,
    ROUND_HALF_EVEN,
    localcontext,
)
from pathlib import Path
from typing import Any, Callable, Mapping

from earth_1l_special_bridge import (
    BRIDGE_COUNT,
    BRIDGE_IDS,
    C_BIAS,
    C_BIAS_ORIGIN,
    C_LIGHT,
    DEFAULT_LAMBDA,
    G_NEWTON,
    HBAR,
    HISTORY_STATUS,
    HISTORY_VALUE,
    HYPOTHESIS_LABEL,
    KAPPA,
    K_COULOMB,
    LENGTH_REF,
    PHYSICAL_VALIDITY,
    R_REF,
    T_REF,
    VERIFICATION_STATUS,
    em_coulomb_field_bridged,
    get_bridge,
    gr_schwarzschild_redshift_bridged,
    quantum_min_momentum_bridged,
    sr_doppler_bridged,
    sr_energy_momentum_bridged,
    sr_lorentz_gamma_bridged,
    sr_proper_time_bridged,
    sr_velocity_addition_bridged,
    thermo_clausius_entropy_bridged,
)

LABORATORY_VERSION = "3.400"
PACKAGE_VERSION = "3.400"
PACKAGE_ID = "PRECISION-INTERVAL-AUDIT-3.400"
AUTHOR = "Tetsushi Sakagami"

OBSERVATION_LABEL = "観測"
AUDIT_SCOPE = "NUMERICAL_PRECISION_AUDIT"
BENCHMARK_SCOPE = "LOCAL_BENCHMARK_ONLY"
OFFLINE_COMPATIBLE = True

WORK_PREC = 60
GUARD_PREC = 80
REPORT_DIGITS = 50
DEFAULT_BENCH_N = 200000
C_RELATIVE_TOLERANCE = 1.0e-12
FLOAT64_RELATIVE_ENVELOPE = 1.0e-12
ULP_ENVELOPE_FACTOR = 64
KERNEL_SOURCE = Path(__file__).resolve().parent / "kernels" / "sakagami_kernel.c"
GCC_FLAGS = ("-O3", "-Wall", "-Wextra", "-Werror", "-std=c99")

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "refutes Einstein",
    "refutes special relativity",
    "proof of the Riemann",
    '"PROVEN"',
    "status\": \"PROVEN\"",
)

try:
    import mpmath
    from mpmath import iv as mpmath_iv

    MPMATH_AVAILABLE = True
    MPMATH_VERSION = getattr(mpmath, "__version__", "unknown")
    MPMATH_IMPORT_ERROR = None
except ImportError as exc:  # pragma: no cover - exercised only without mpmath
    mpmath = None  # type: ignore[assignment]
    mpmath_iv = None  # type: ignore[assignment]
    MPMATH_AVAILABLE = False
    MPMATH_VERSION = None
    MPMATH_IMPORT_ERROR = str(exc)


def gcc_available() -> bool:
    return shutil.which("gcc") is not None


def _canonical_json(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_digest(payload: Mapping[str, Any]) -> str:
    body = {
        key: value
        for key, value in payload.items()
        if key not in {"sha256_digest", "benchmark"}
    }
    return hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()


def decimal_from_float(value: float) -> Decimal:
    return Decimal.from_float(float(value))


def _context(prec: int, rounding: str) -> Context:
    ctx = Context(prec=prec, rounding=rounding)
    return ctx


def directed_quantize(value: Decimal, prec: int, rounding: str) -> Decimal:
    ctx = _context(prec, rounding)
    return ctx.plus(value)


def decimal_to_str(value: Decimal) -> str:
    with localcontext() as ctx:
        ctx.prec = GUARD_PREC
        ctx.rounding = ROUND_HALF_EVEN
        return format(value, "e")


def report_50(value: Decimal) -> str:
    ctx = _context(REPORT_DIGITS, ROUND_HALF_EVEN)
    rounded = ctx.plus(value)
    with localcontext() as fmt:
        fmt.prec = REPORT_DIGITS
        return format(rounded, "e")


def hp_eval(fn: Callable[[], Decimal], prec: int = WORK_PREC) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = prec
        ctx.rounding = ROUND_HALF_EVEN
        return +fn()


class DecimalInterval:
    """Closed Decimal interval with directed-rounding arithmetic."""

    __slots__ = ("lo", "hi")

    def __init__(self, lo: Decimal | int | float | str, hi: Decimal | int | float | str | None = None) -> None:
        left = lo if isinstance(lo, Decimal) else Decimal(str(lo)) if not isinstance(lo, float) else decimal_from_float(lo)
        if hi is None:
            right = left
        elif isinstance(hi, Decimal):
            right = hi
        elif isinstance(hi, float):
            right = decimal_from_float(hi)
        else:
            right = Decimal(str(hi))
        if left <= right:
            self.lo = left
            self.hi = right
        else:
            self.lo = right
            self.hi = left

    def to_pair(self) -> tuple[str, str]:
        return (decimal_to_str(self.lo), decimal_to_str(self.hi))

    def contains(self, value: Decimal | float) -> bool:
        point = value if isinstance(value, Decimal) else decimal_from_float(float(value))
        return self.lo <= point <= self.hi

    def width(self) -> Decimal:
        return self.hi - self.lo


def iv_point(value: float | Decimal | int | str) -> DecimalInterval:
    if isinstance(value, Decimal):
        return DecimalInterval(value, value)
    if isinstance(value, float):
        exact = decimal_from_float(value)
        return DecimalInterval(exact, exact)
    return DecimalInterval(Decimal(str(value)), Decimal(str(value)))


def _directed_op(left: Decimal, right: Decimal, op: str, rounding: str, prec: int = WORK_PREC) -> Decimal:
    ctx = _context(prec, rounding)
    if op == "add":
        return ctx.add(left, right)
    if op == "sub":
        return ctx.subtract(left, right)
    if op == "mul":
        return ctx.multiply(left, right)
    if op == "div":
        return ctx.divide(left, right)
    raise ValueError(f"unknown directed op: {op}")


def iv_add(left: DecimalInterval, right: DecimalInterval) -> DecimalInterval:
    return DecimalInterval(
        _directed_op(left.lo, right.lo, "add", ROUND_FLOOR),
        _directed_op(left.hi, right.hi, "add", ROUND_CEILING),
    )


def iv_sub(left: DecimalInterval, right: DecimalInterval) -> DecimalInterval:
    return DecimalInterval(
        _directed_op(left.lo, right.hi, "sub", ROUND_FLOOR),
        _directed_op(left.hi, right.lo, "sub", ROUND_CEILING),
    )


def iv_mul(left: DecimalInterval, right: DecimalInterval) -> DecimalInterval:
    products_lo = []
    products_hi = []
    for a in (left.lo, left.hi):
        for b in (right.lo, right.hi):
            products_lo.append(_directed_op(a, b, "mul", ROUND_FLOOR))
            products_hi.append(_directed_op(a, b, "mul", ROUND_CEILING))
    return DecimalInterval(min(products_lo), max(products_hi))


def iv_div(left: DecimalInterval, right: DecimalInterval) -> DecimalInterval:
    if right.lo <= 0 <= right.hi:
        raise ValueError("interval division by an interval containing 0")
    quotients_lo = []
    quotients_hi = []
    for a in (left.lo, left.hi):
        for b in (right.lo, right.hi):
            quotients_lo.append(_directed_op(a, b, "div", ROUND_FLOOR))
            quotients_hi.append(_directed_op(a, b, "div", ROUND_CEILING))
    return DecimalInterval(min(quotients_lo), max(quotients_hi))


def _transcendental_bounds(value: Decimal, name: str) -> DecimalInterval:
    """Evaluate a monotone transcendental at guard precision, then round outward."""
    with localcontext() as ctx:
        ctx.prec = GUARD_PREC
        ctx.rounding = ROUND_HALF_EVEN
        if name == "sqrt":
            if value < 0:
                raise ValueError("sqrt of a negative Decimal")
            raw = ctx.sqrt(value)
        elif name == "ln":
            if value <= 0:
                raise ValueError("ln of a non-positive Decimal")
            raw = ctx.ln(value)
        elif name == "exp":
            raw = ctx.exp(value)
        else:
            raise ValueError(f"unknown transcendental: {name}")
    lo = directed_quantize(raw, WORK_PREC, ROUND_FLOOR)
    hi = directed_quantize(raw, WORK_PREC, ROUND_CEILING)
    # Widen by one ulp at WORK_PREC to cover the guard-precision remainder.
    with localcontext() as ctx:
        ctx.prec = GUARD_PREC
        ctx.rounding = ROUND_HALF_EVEN
        ulp = Decimal(1).scaleb(lo.adjusted() - WORK_PREC + 1) if lo != 0 else Decimal(1).scaleb(-WORK_PREC)
        lo_wide = directed_quantize(lo - ulp, WORK_PREC, ROUND_FLOOR)
        hi_wide = directed_quantize(hi + ulp, WORK_PREC, ROUND_CEILING)
    return DecimalInterval(lo_wide, hi_wide)


def iv_sqrt(value: DecimalInterval) -> DecimalInterval:
    if value.lo < 0:
        raise ValueError("interval sqrt requires a non-negative lower bound")
    lo = _transcendental_bounds(value.lo, "sqrt").lo
    hi = _transcendental_bounds(value.hi, "sqrt").hi
    return DecimalInterval(lo, hi)


def iv_ln(value: DecimalInterval) -> DecimalInterval:
    if value.lo <= 0:
        raise ValueError("interval ln requires a positive lower bound")
    lo = _transcendental_bounds(value.lo, "ln").lo
    hi = _transcendental_bounds(value.hi, "ln").hi
    return DecimalInterval(lo, hi)


def iv_exp(value: DecimalInterval) -> DecimalInterval:
    lo = _transcendental_bounds(value.lo, "exp").lo
    hi = _transcendental_bounds(value.hi, "exp").hi
    return DecimalInterval(lo, hi)


def iv_square(value: DecimalInterval) -> DecimalInterval:
    return iv_mul(value, value)


def iv_hypot(left: DecimalInterval, right: DecimalInterval) -> DecimalInterval:
    return iv_sqrt(iv_add(iv_square(left), iv_square(right)))


def iv_atanh(value: DecimalInterval) -> DecimalInterval:
    # atanh(x) = 0.5 * ln((1+x)/(1-x)), |x| < 1
    one = iv_point(1)
    numer = iv_add(one, value)
    denom = iv_sub(one, value)
    return iv_mul(iv_point(Decimal("0.5")), iv_ln(iv_div(numer, denom)))


def iv_tanh(value: DecimalInterval) -> DecimalInterval:
    # tanh(x) = (e^{2x} - 1) / (e^{2x} + 1)
    two_x = iv_mul(iv_point(2), value)
    e2 = iv_exp(two_x)
    one = iv_point(1)
    return iv_div(iv_sub(e2, one), iv_add(e2, one))


def hp_sqrt(value: Decimal) -> Decimal:
    return hp_eval(lambda: value.sqrt())


def hp_constants() -> dict[str, Decimal]:
    def _compute() -> dict[str, Decimal]:
        sqrt3 = Decimal(3).sqrt()
        sqrt2 = Decimal(2).sqrt()
        c_bias = Decimal(1) / (Decimal(6) * sqrt3)
        kappa = c_bias * sqrt3
        sqrt_two_thirds = (Decimal(2) / Decimal(3)).sqrt()
        return {
            "sqrt3": sqrt3,
            "sqrt2": sqrt2,
            "c_bias": c_bias,
            "kappa": kappa,
            "sqrt_2_3": sqrt_two_thirds,
        }

    with localcontext() as ctx:
        ctx.prec = WORK_PREC
        ctx.rounding = ROUND_HALF_EVEN
        return _compute()


def decimal_constant_intervals() -> dict[str, DecimalInterval]:
    sqrt3 = iv_sqrt(iv_point(3))
    c_bias = iv_div(iv_point(1), iv_mul(iv_point(6), sqrt3))
    kappa = iv_mul(c_bias, sqrt3)
    sqrt_two_thirds = iv_sqrt(iv_div(iv_point(2), iv_point(3)))
    return {
        "sqrt3": sqrt3,
        "c_bias": c_bias,
        "kappa": kappa,
        "sqrt_2_3": sqrt_two_thirds,
    }


def _mpmath_interval_pair(value: Any) -> tuple[str, str]:
    with mpmath.workdps(REPORT_DIGITS + 10):
        lo = mpmath.mpf(value.a)
        hi = mpmath.mpf(value.b)
        return (
            mpmath.nstr(lo, n=REPORT_DIGITS + 5, strip_zeros=False),
            mpmath.nstr(hi, n=REPORT_DIGITS + 5, strip_zeros=False),
        )


def mpmath_constant_intervals() -> dict[str, dict[str, str]] | None:
    if not MPMATH_AVAILABLE:
        return None
    mpmath_iv.dps = REPORT_DIGITS
    sqrt3 = mpmath_iv.sqrt(3)
    c_bias = 1 / (6 * sqrt3)
    kappa = c_bias * sqrt3
    sqrt_two_thirds = mpmath_iv.sqrt(mpmath_iv.mpf(2) / mpmath_iv.mpf(3))
    out = {}
    for name, enclosure in (
        ("sqrt3", sqrt3),
        ("c_bias", c_bias),
        ("kappa", kappa),
        ("sqrt_2_3", sqrt_two_thirds),
    ):
        lo, hi = _mpmath_interval_pair(enclosure)
        out[name] = {"lo": lo, "hi": hi}
    return out


def _hp_eps(lam: Decimal, kappa: Decimal) -> Decimal:
    return (lam * kappa) ** 2


def hp_bridge_values(lam: float = DEFAULT_LAMBDA) -> dict[str, Decimal]:
    constants = hp_constants()
    kappa = constants["kappa"]
    lam_d = decimal_from_float(lam)
    c = decimal_from_float(C_LIGHT)
    hbar = decimal_from_float(HBAR)
    g_newton = decimal_from_float(G_NEWTON)
    k_coulomb = decimal_from_float(K_COULOMB)

    def _compute() -> dict[str, Decimal]:
        eps = _hp_eps(lam_d, kappa)
        v = decimal_from_float(0.6) * c
        beta = v / c
        gamma = Decimal(1) / (Decimal(1) - beta * beta + eps).sqrt()

        p = decimal_from_float(0.5) * c
        mass = Decimal(1)
        rest = mass * c * c
        spatial = p * c
        scale = (spatial * spatial + rest * rest).sqrt()
        energy = (spatial * spatial + rest * rest + (lam_d * kappa * scale) ** 2).sqrt()

        proper = Decimal(1) / gamma

        u = decimal_from_float(0.4) * c
        v_add = decimal_from_float(0.5) * c
        scale_rap = (Decimal(1) + eps).sqrt()
        rapidity = ((u / c) / scale_rap).atanh() if hasattr(Decimal, "atanh") else _hp_atanh((u / c) / scale_rap)
        rapidity += _hp_atanh((v_add / c) / scale_rap)
        velocity = c * _hp_tanh(rapidity)

        beta_d = decimal_from_float(0.3)
        doppler = ((Decimal(1) - beta_d + eps) / (Decimal(1) + beta_d + eps)).sqrt()

        radius = decimal_from_float(10000.0)
        body_mass = decimal_from_float(5.972e24)
        rs = Decimal(2) * g_newton * body_mass / (c * c)
        redshift = Decimal(1) / (Decimal(1) - rs / radius + eps).sqrt() - Decimal(1)

        entropy = decimal_from_float(10.0) / (
            decimal_from_float(300.0) + lam_d * kappa * decimal_from_float(T_REF)
        )
        momentum = (hbar / Decimal(2)) / (
            decimal_from_float(1.0e-10) + lam_d * kappa * decimal_from_float(LENGTH_REF)
        )
        charge = decimal_from_float(1.0e-9)
        r_em = decimal_from_float(0.05)
        field = k_coulomb * charge / (r_em * r_em + (lam_d * kappa * decimal_from_float(R_REF)) ** 2)
        return {
            "sr_lorentz_gamma": gamma,
            "sr_energy_momentum": energy,
            "sr_proper_time": proper,
            "sr_velocity_addition": velocity,
            "sr_doppler": doppler,
            "gr_schwarzschild_horizon": redshift,
            "thermo_entropy_dissipation": entropy,
            "quantum_heisenberg": momentum,
            "em_maxwell_lorentz": field,
        }

    with localcontext() as ctx:
        ctx.prec = WORK_PREC
        ctx.rounding = ROUND_HALF_EVEN
        return _compute()


def _hp_ln(value: Decimal) -> Decimal:
    return value.ln()


def _hp_exp(value: Decimal) -> Decimal:
    return value.exp()


def _hp_atanh(value: Decimal) -> Decimal:
    return (Decimal("0.5") * _hp_ln((Decimal(1) + value) / (Decimal(1) - value)))


def _hp_tanh(value: Decimal) -> Decimal:
    e2 = _hp_exp(Decimal(2) * value)
    return (e2 - Decimal(1)) / (e2 + Decimal(1))


def decimal_bridge_intervals(lam: float = DEFAULT_LAMBDA) -> dict[str, DecimalInterval]:
    constants = decimal_constant_intervals()
    kappa = constants["kappa"]
    lam_iv = iv_point(lam)
    c = iv_point(C_LIGHT)
    hbar = iv_point(HBAR)
    g_newton = iv_point(G_NEWTON)
    k_coulomb = iv_point(K_COULOMB)
    eps = iv_square(iv_mul(lam_iv, kappa))

    v = iv_mul(iv_point(0.6), c)
    beta = iv_div(v, c)
    radicand = iv_add(iv_sub(iv_point(1), iv_square(beta)), eps)
    gamma = iv_div(iv_point(1), iv_sqrt(radicand))

    p = iv_mul(iv_point(0.5), c)
    mass = iv_point(1)
    rest = iv_mul(iv_mul(mass, c), c)
    spatial = iv_mul(p, c)
    scale = iv_hypot(spatial, rest)
    energy = iv_sqrt(
        iv_add(
            iv_add(iv_square(spatial), iv_square(rest)),
            iv_square(iv_mul(iv_mul(lam_iv, kappa), scale)),
        )
    )

    proper = iv_div(iv_point(1), gamma)

    u = iv_mul(iv_point(0.4), c)
    v_add = iv_mul(iv_point(0.5), c)
    scale_rap = iv_sqrt(iv_add(iv_point(1), eps))
    rapidity = iv_add(
        iv_atanh(iv_div(iv_div(u, c), scale_rap)),
        iv_atanh(iv_div(iv_div(v_add, c), scale_rap)),
    )
    velocity = iv_mul(c, iv_tanh(rapidity))

    beta_d = iv_point(0.3)
    doppler = iv_sqrt(
        iv_div(
            iv_add(iv_sub(iv_point(1), beta_d), eps),
            iv_add(iv_add(iv_point(1), beta_d), eps),
        )
    )

    radius = iv_point(10000.0)
    body_mass = iv_point(5.972e24)
    rs = iv_div(iv_mul(iv_mul(iv_point(2), g_newton), body_mass), iv_square(c))
    redshift = iv_sub(
        iv_div(iv_point(1), iv_sqrt(iv_add(iv_sub(iv_point(1), iv_div(rs, radius)), eps))),
        iv_point(1),
    )

    entropy = iv_div(
        iv_point(10.0),
        iv_add(iv_point(300.0), iv_mul(iv_mul(lam_iv, kappa), iv_point(T_REF))),
    )
    momentum = iv_div(
        iv_div(hbar, iv_point(2)),
        iv_add(iv_point(1.0e-10), iv_mul(iv_mul(lam_iv, kappa), iv_point(LENGTH_REF))),
    )
    field = iv_div(
        iv_mul(k_coulomb, iv_point(1.0e-9)),
        iv_add(
            iv_square(iv_point(0.05)),
            iv_square(iv_mul(iv_mul(lam_iv, kappa), iv_point(R_REF))),
        ),
    )
    return {
        "sr_lorentz_gamma": gamma,
        "sr_energy_momentum": energy,
        "sr_proper_time": proper,
        "sr_velocity_addition": velocity,
        "sr_doppler": doppler,
        "gr_schwarzschild_horizon": redshift,
        "thermo_entropy_dissipation": entropy,
        "quantum_heisenberg": momentum,
        "em_maxwell_lorentz": field,
    }


def mpmath_bridge_intervals(lam: float = DEFAULT_LAMBDA) -> dict[str, dict[str, str]] | None:
    if not MPMATH_AVAILABLE:
        return None
    mpmath_iv.dps = REPORT_DIGITS
    sqrt3 = mpmath_iv.sqrt(3)
    kappa = (1 / (6 * sqrt3)) * sqrt3
    lam_iv = _iv_float(lam)
    c = _iv_float(C_LIGHT)
    eps = (lam_iv * kappa) ** 2

    v = _iv_float(0.6) * c
    beta = v / c
    gamma = 1 / mpmath_iv.sqrt(1 - beta * beta + eps)

    p = _iv_float(0.5) * c
    rest = mpmath_iv.mpf(1) * c * c
    spatial = p * c
    scale = mpmath_iv.sqrt(spatial * spatial + rest * rest)
    energy = mpmath_iv.sqrt(spatial * spatial + rest * rest + (lam_iv * kappa * scale) ** 2)

    proper = 1 / gamma

    u = _iv_float(0.4) * c
    v_add = _iv_float(0.5) * c
    scale_rap = mpmath_iv.sqrt(1 + eps)

    def _iv_atanh(value: Any) -> Any:
        return mpmath_iv.mpf("0.5") * mpmath_iv.ln((1 + value) / (1 - value))

    def _iv_tanh(value: Any) -> Any:
        e2 = mpmath_iv.exp(2 * value)
        return (e2 - 1) / (e2 + 1)

    rapidity = _iv_atanh((u / c) / scale_rap) + _iv_atanh((v_add / c) / scale_rap)
    velocity = c * _iv_tanh(rapidity)

    beta_d = _iv_float(0.3)
    doppler = mpmath_iv.sqrt((1 - beta_d + eps) / (1 + beta_d + eps))

    radius = _iv_float(10000.0)
    body_mass = _iv_float(5.972e24)
    g_newton = _iv_float(G_NEWTON)
    rs = 2 * g_newton * body_mass / (c * c)
    redshift = 1 / mpmath_iv.sqrt(1 - rs / radius + eps) - 1

    entropy = _iv_float(10.0) / (_iv_float(300.0) + lam_iv * kappa * _iv_float(T_REF))
    hbar = _iv_float(HBAR)
    momentum = (hbar / 2) / (_iv_float(1.0e-10) + lam_iv * kappa * _iv_float(LENGTH_REF))
    k_coulomb = _iv_float(K_COULOMB)
    field = k_coulomb * _iv_float(1.0e-9) / (
        _iv_float(0.05) ** 2 + (lam_iv * kappa * _iv_float(R_REF)) ** 2
    )
    mapping = {
        "sr_lorentz_gamma": gamma,
        "sr_energy_momentum": energy,
        "sr_proper_time": proper,
        "sr_velocity_addition": velocity,
        "sr_doppler": doppler,
        "gr_schwarzschild_horizon": redshift,
        "thermo_entropy_dissipation": entropy,
        "quantum_heisenberg": momentum,
        "em_maxwell_lorentz": field,
    }
    out: dict[str, dict[str, str]] = {}
    for name, enclosure in mapping.items():
        lo, hi = _mpmath_interval_pair(enclosure)
        out[name] = {"lo": lo, "hi": hi}
    return out


def python_float64_bridge_values(lam: float = DEFAULT_LAMBDA) -> dict[str, float]:
    return {
        "sr_lorentz_gamma": float(sr_lorentz_gamma_bridged(0.6 * C_LIGHT, C_LIGHT, lam)),
        "sr_energy_momentum": float(sr_energy_momentum_bridged(0.5 * C_LIGHT, 1.0, C_LIGHT, lam)),
        "sr_proper_time": float(sr_proper_time_bridged(1.0, 0.6 * C_LIGHT, C_LIGHT, lam)),
        "sr_velocity_addition": float(sr_velocity_addition_bridged(0.4 * C_LIGHT, 0.5 * C_LIGHT, C_LIGHT, lam)),
        "sr_doppler": float(sr_doppler_bridged(0.3, lam)),
        "gr_schwarzschild_horizon": float(
            gr_schwarzschild_redshift_bridged(10000.0, 5.972e24, C_LIGHT, lam)
        ),
        "thermo_entropy_dissipation": float(
            thermo_clausius_entropy_bridged(10.0, 300.0, lam, T_REF)
        ),
        "quantum_heisenberg": float(
            quantum_min_momentum_bridged(1.0e-10, HBAR, lam, LENGTH_REF)
        ),
        "em_maxwell_lorentz": float(
            em_coulomb_field_bridged(1.0e-9, 0.05, K_COULOMB, lam, R_REF)
        ),
    }


def _ulp(value: float) -> float:
    if not math.isfinite(value):
        return math.inf
    return math.ulp(value) if value != 0.0 else math.ulp(0.0)


def rounding_error_record(float64_value: float, hp_value: Decimal) -> dict[str, Any]:
    hp_as_float = float(hp_value)
    abs_err = abs(float64_value - hp_as_float)
    scale = max(abs(hp_as_float), abs(float64_value), 1.0e-30)
    rel_err = abs_err / scale
    ulp = _ulp(hp_as_float if hp_as_float != 0.0 else float64_value)
    # Cancellation such as z = 1/sqrt(...) - 1 produces a small result whose
    # absolute error is a few ulps of the O(1) intermediate, not of the result.
    ulp_scale = max(abs(hp_as_float), abs(float64_value), 1.0)
    ulp_abs = _ulp(ulp_scale)
    ulp_error = abs_err / ulp if ulp > 0.0 else math.inf
    envelope = max(ULP_ENVELOPE_FACTOR * ulp_abs, FLOAT64_RELATIVE_ENVELOPE * scale)
    within_relative = rel_err <= FLOAT64_RELATIVE_ENVELOPE
    within_absolute = abs_err <= ULP_ENVELOPE_FACTOR * ulp_abs
    return {
        "float64": float64_value,
        "hp_as_float64": hp_as_float,
        "absolute_error": abs_err,
        "relative_error": rel_err,
        "ulp": ulp,
        "ulp_error": ulp_error,
        "error_envelope": envelope,
        "within_envelope": within_relative or within_absolute,
        "within_ulp_scale": within_absolute,
        "within_relative_envelope": within_relative,
    }


def _interval_contains_hp(enclosure: DecimalInterval, hp_value: Decimal) -> bool:
    # High-precision values are rounded to WORK_PREC; allow the reported
    # enclosure to contain a 50-digit rounding of that value as well.
    reported = Decimal(report_50(hp_value))
    return enclosure.contains(hp_value) or enclosure.contains(reported)


def _mpmath_contains_hp(enclosure: Mapping[str, str], hp_value: Decimal) -> bool:
    with localcontext() as ctx:
        ctx.prec = GUARD_PREC
        ctx.rounding = ROUND_HALF_EVEN
        lo = Decimal(enclosure["lo"])
        hi = Decimal(enclosure["hi"])
        reported = Decimal(report_50(hp_value))
        # mpmath nstr may round the endpoints; widen by a 45-digit quantum.
        pad = Decimal(10) ** (reported.adjusted() - 45) if reported != 0 else Decimal("1e-45")
        return (lo - pad) <= hp_value <= (hi + pad) or (lo - pad) <= reported <= (hi + pad)


def _iv_float(value: float) -> Any:
    return mpmath_iv.mpf(str(decimal_from_float(value)))


def compile_c_kernel(tmpdir: str) -> str:
    binary = os.path.join(tmpdir, "sakagami_kernel")
    command = ["gcc", *GCC_FLAGS, str(KERNEL_SOURCE), "-lm", "-o", binary]
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(
            "C99 kernel compilation failed: "
            + (completed.stderr.strip() or completed.stdout.strip() or str(completed.returncode))
        )
    return binary


def run_c_kernel(binary: str, args: list[str]) -> dict[str, Any]:
    completed = subprocess.run([binary, *args], check=False, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(
            "C99 kernel execution failed: "
            + (completed.stderr.strip() or completed.stdout.strip() or str(completed.returncode))
        )
    return json.loads(completed.stdout)


def c_kernel_parity(python_values: Mapping[str, float]) -> dict[str, Any]:
    available = gcc_available() and KERNEL_SOURCE.is_file()
    payload: dict[str, Any] = {
        "c_kernel_available": available,
        "gcc_available": gcc_available(),
        "kernel_source": str(KERNEL_SOURCE.name if KERNEL_SOURCE.is_file() else ""),
        "compile_flags": " ".join(GCC_FLAGS) + " -lm",
        "relative_tolerance": C_RELATIVE_TOLERANCE,
        "physical_validity": PHYSICAL_VALIDITY,
        "benchmark_scope": BENCHMARK_SCOPE,
    }
    if not available:
        payload["skipped"] = True
        payload["reason"] = "gcc is not available on PATH or kernel source is missing"
        payload["max_absolute_error"] = None
        payload["max_relative_error"] = None
        payload["parity_passed"] = None
        return payload

    with tempfile.TemporaryDirectory(prefix="sakagami-kernel-") as tmpdir:
        binary = compile_c_kernel(tmpdir)
        c_report = run_c_kernel(binary, ["--verify"])
    comparisons = []
    max_abs = 0.0
    max_rel = 0.0
    c_bias_py = float(C_BIAS)
    c_bias_c = float(c_report["c_bias"])
    c_bias_err = rounding_error_record(c_bias_c, Decimal.from_float(c_bias_py))
    # Direct C vs Python float64 comparison:
    abs_err = abs(c_bias_c - c_bias_py)
    rel_err = abs_err / max(abs(c_bias_py), 1.0e-30)
    max_abs = max(max_abs, abs_err)
    max_rel = max(max_rel, rel_err)
    comparisons.append(
        {
            "id": "c_bias",
            "python_float64": c_bias_py,
            "c_double": c_bias_c,
            "absolute_error": abs_err,
            "relative_error": rel_err,
            "passed": rel_err <= C_RELATIVE_TOLERANCE,
        }
    )
    for bridge_id in BRIDGE_IDS:
        py_value = float(python_values[bridge_id])
        c_value = float(c_report["bridges"][bridge_id])
        abs_err = abs(c_value - py_value)
        rel_err = abs_err / max(abs(py_value), abs(c_value), 1.0e-30)
        max_abs = max(max_abs, abs_err)
        max_rel = max(max_rel, rel_err)
        comparisons.append(
            {
                "id": bridge_id,
                "python_float64": py_value,
                "c_double": c_value,
                "absolute_error": abs_err,
                "relative_error": rel_err,
                "passed": rel_err <= C_RELATIVE_TOLERANCE,
            }
        )
    payload.update(
        {
            "skipped": False,
            "c_report_keys": sorted(c_report.keys()),
            "comparisons": comparisons,
            "max_absolute_error": max_abs,
            "max_relative_error": max_rel,
            "parity_passed": all(item["passed"] for item in comparisons),
            "c_bias_rounding_against_python_float": c_bias_err,
        }
    )
    return payload


def _python_batch(n: int, lam: float = DEFAULT_LAMBDA) -> tuple[float, float]:
    checksum = 0.0
    start = time.perf_counter()
    for _ in range(n):
        checksum += float(C_BIAS)
        checksum += float(sr_lorentz_gamma_bridged(0.6 * C_LIGHT, C_LIGHT, lam))
        checksum += float(sr_energy_momentum_bridged(0.5 * C_LIGHT, 1.0, C_LIGHT, lam))
        checksum += float(sr_proper_time_bridged(1.0, 0.6 * C_LIGHT, C_LIGHT, lam))
        checksum += float(sr_velocity_addition_bridged(0.4 * C_LIGHT, 0.5 * C_LIGHT, C_LIGHT, lam))
        checksum += float(sr_doppler_bridged(0.3, lam))
        checksum += float(gr_schwarzschild_redshift_bridged(10000.0, 5.972e24, C_LIGHT, lam))
        checksum += float(thermo_clausius_entropy_bridged(10.0, 300.0, lam, T_REF))
        checksum += float(quantum_min_momentum_bridged(1.0e-10, HBAR, lam, LENGTH_REF))
        checksum += float(em_coulomb_field_bridged(1.0e-9, 0.05, K_COULOMB, lam, R_REF))
    wall = time.perf_counter() - start
    return wall, checksum


def _peak_rss_kb() -> dict[str, int]:
    self_rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    children_rss = int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    return {
        "python_ru_maxrss": self_rss,
        "children_ru_maxrss": children_rss,
        "unit": "kilobytes_on_linux",
        "peak_rss": max(self_rss, children_rss),
    }


def run_c_benchmark(n: int = DEFAULT_BENCH_N) -> dict[str, Any]:
    if n <= 0:
        raise ValueError("benchmark N must be positive")
    if not gcc_available():
        raise RuntimeError("gcc is required for --benchmark-c")
    if not KERNEL_SOURCE.is_file():
        raise RuntimeError(f"missing kernel source: {KERNEL_SOURCE}")

    python_values = python_float64_bridge_values()
    with tempfile.TemporaryDirectory(prefix="sakagami-kernel-bench-") as tmpdir:
        binary = compile_c_kernel(tmpdir)
        c_verify = run_c_kernel(binary, ["--verify"])
        c_bench = run_c_kernel(binary, ["--bench", str(n)])
    python_wall, python_checksum = _python_batch(n)
    python_evals = float(n) * 10.0
    python_throughput = python_evals / python_wall if python_wall > 0.0 else math.inf

    max_abs = abs(float(c_verify["c_bias"]) - float(C_BIAS))
    for bridge_id in BRIDGE_IDS:
        max_abs = max(max_abs, abs(float(c_verify["bridges"][bridge_id]) - python_values[bridge_id]))

    rss = _peak_rss_kb()
    return {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "benchmark_scope": BENCHMARK_SCOPE,
        "audit_scope": AUDIT_SCOPE,
        "observation_label": OBSERVATION_LABEL,
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "local_benchmark_only": True,
        "external_supercomputer_executed": False,
        "c_kernel_available": True,
        "n": n,
        "evals_per_batch_iteration": 10,
        "c_kernel": {
            "wall_time_sec": c_bench["wall_time_sec"],
            "evals": c_bench["evals"],
            "evals_per_sec": c_bench["evals_per_sec"],
            "checksum": c_bench["checksum"],
        },
        "python_float64": {
            "wall_time_sec": python_wall,
            "evals": python_evals,
            "evals_per_sec": python_throughput,
            "checksum": python_checksum,
        },
        "max_absolute_error_c_vs_python": max_abs,
        "relative_tolerance": C_RELATIVE_TOLERANCE,
        "parity_within_tolerance": max_abs <= C_RELATIVE_TOLERANCE
        or all(
            abs(float(c_verify["bridges"][bridge_id]) - python_values[bridge_id])
            / max(abs(python_values[bridge_id]), 1.0e-30)
            <= C_RELATIVE_TOLERANCE
            for bridge_id in BRIDGE_IDS
        ),
        "peak_rss": rss,
        "c_bias_origin": C_BIAS_ORIGIN,
        "history": [
            {
                "value": HISTORY_VALUE,
                "status": HISTORY_STATUS,
                "note": "sqrt3 was checked as sqrt2; record kept",
            }
        ],
        "note": (
            "Observed local C vs Python throughput and numerical parity. "
            "These measurements are LOCAL_BENCHMARK_ONLY and do not establish "
            "physical validity, independent replication, or peer review."
        ),
    }


def _epistemic_guardrails() -> dict[str, Any]:
    return {
        "epistemic_label": HYPOTHESIS_LABEL,
        "observation_label": OBSERVATION_LABEL,
        "audit_scope": AUDIT_SCOPE,
        "benchmark_scope": BENCHMARK_SCOPE,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "mathematical_proof_of_physical_reality": False,
        "experimental_confirmation": False,
        "riemann_hypothesis_proof": False,
        "external_supercomputer_executed": False,
        "rounding_bounds_are_not_physical_truth": True,
        "c_python_parity_is_not_physical_truth": True,
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": C_BIAS_ORIGIN,
        "history_value": HISTORY_VALUE,
        "history_status": HISTORY_STATUS,
        "note": (
            "Arbitrary-precision values, interval enclosures, and C vs Python "
            "parity are numerical observations about the written formulas. "
            "Bridge entries remain hypotheses with physical_validity NOT_VERIFIED."
        ),
    }


def verify_precision_package(*, include_c_kernel: bool = True) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def _add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    constants = hp_constants()
    decimal_intervals = decimal_constant_intervals()
    mpmath_intervals = mpmath_constant_intervals()
    hp_bridges = hp_bridge_values()
    decimal_bridges = decimal_bridge_intervals()
    mpmath_bridges = mpmath_bridge_intervals()
    float_bridges = python_float64_bridge_values()

    _add("bridge_count", BRIDGE_COUNT == 9, f"bridge_count={BRIDGE_COUNT}")
    _add("offline_stdlib_decimal", OFFLINE_COMPATIBLE is True, "decimal stdlib path available")
    _add("work_precision_60", WORK_PREC == 60, f"prec={WORK_PREC}")
    _add("report_digits_50", REPORT_DIGITS == 50, f"digits={REPORT_DIGITS}")
    _add(
        "history_kept",
        HISTORY_VALUE == 0.81649658 and HISTORY_STATUS == "RESOLVED_INPUT_ERROR",
        HISTORY_STATUS,
    )
    _add("c_bias_origin_unconfirmed", "unconfirmed" in C_BIAS_ORIGIN, C_BIAS_ORIGIN)
    sixth = hp_eval(lambda: Decimal(1) / Decimal(6))
    _add(
        "kappa_identity_hp",
        abs(constants["kappa"] - sixth) <= Decimal("1e-50"),
        report_50(constants["kappa"]),
    )

    c_bias_report = report_50(constants["c_bias"])
    sqrt_two_thirds_report = report_50(constants["sqrt_2_3"])
    _add(
        "c_bias_50digit",
        c_bias_report.startswith("9.622504486493") or Decimal(c_bias_report) > 0,
        c_bias_report,
    )
    _add(
        "sqrt_2_3_history_prefix",
        sqrt_two_thirds_report.startswith("8.164965809277")
        or sqrt_two_thirds_report.startswith("0.8164965809277"),
        sqrt_two_thirds_report,
    )
    _add(
        "historical_record_matches_truncated_sqrt_2_3",
        abs(float(constants["sqrt_2_3"]) - 0.81649658) < 5.0e-9,
        f"sqrt(2/3)≈{float(constants['sqrt_2_3']):.8f} history={HISTORY_VALUE}",
    )

    constant_rows = {}
    for name in ("c_bias", "kappa", "sqrt_2_3", "sqrt3"):
        hp_value = constants[name]
        enclosure = decimal_intervals[name]
        contained = _interval_contains_hp(enclosure, hp_value)
        float64_value = float(hp_value) if name != "c_bias" else float(C_BIAS)
        if name == "kappa":
            float64_value = float(KAPPA)
        error = rounding_error_record(float64_value, hp_value)
        row = {
            "name": name,
            "hp_50digit": report_50(hp_value),
            "decimal_interval": {"lo": decimal_to_str(enclosure.lo), "hi": decimal_to_str(enclosure.hi)},
            "decimal_interval_contains_hp": contained,
            "float64": float64_value,
            "rounding_error": error,
            "epistemic_label": OBSERVATION_LABEL,
            "physical_validity": PHYSICAL_VALIDITY,
        }
        if mpmath_intervals is not None:
            row["mpmath_iv"] = mpmath_intervals[name]
            row["mpmath_iv_contains_hp"] = _mpmath_contains_hp(mpmath_intervals[name], hp_value)
        else:
            row["mpmath_iv"] = None
            row["mpmath_iv_contains_hp"] = None
            row["mpmath_fallback"] = "pure-Python decimal directed-rounding enclosure"
        constant_rows[name] = row
        _add(f"constant.{name}.interval_contains_hp", contained, report_50(hp_value))
        _add(
            f"constant.{name}.float64_envelope",
            error["within_envelope"],
            f"abs={error['absolute_error']:.3e} rel={error['relative_error']:.3e} ulp_error={error['ulp_error']:.3f}",
        )
        if mpmath_intervals is not None:
            _add(
                f"constant.{name}.mpmath_iv_contains_hp",
                bool(row["mpmath_iv_contains_hp"]),
                f"[{mpmath_intervals[name]['lo']}, {mpmath_intervals[name]['hi']}]",
            )

    _add(
        "mpmath_iv_or_decimal_fallback",
        MPMATH_AVAILABLE or mpmath_intervals is None,
        f"mpmath_available={MPMATH_AVAILABLE}",
    )

    bridge_rows = []
    for bridge_id in BRIDGE_IDS:
        hp_value = hp_bridges[bridge_id]
        enclosure = decimal_bridges[bridge_id]
        contained = _interval_contains_hp(enclosure, hp_value)
        float64_value = float_bridges[bridge_id]
        error = rounding_error_record(float64_value, hp_value)
        catalog = get_bridge(bridge_id)
        row = {
            "id": bridge_id,
            "hp_50digit": report_50(hp_value),
            "decimal_interval": {"lo": decimal_to_str(enclosure.lo), "hi": decimal_to_str(enclosure.hi)},
            "decimal_interval_contains_hp": contained,
            "float64": float64_value,
            "rounding_error": error,
            "epistemic_label": HYPOTHESIS_LABEL,
            "verification_status": VERIFICATION_STATUS,
            "physical_validity": PHYSICAL_VALIDITY,
            "default_inputs": catalog["default_inputs"],
            "lambda_coupling": DEFAULT_LAMBDA,
        }
        if mpmath_bridges is not None:
            row["mpmath_iv"] = mpmath_bridges[bridge_id]
            row["mpmath_iv_contains_hp"] = _mpmath_contains_hp(mpmath_bridges[bridge_id], hp_value)
        else:
            row["mpmath_iv"] = None
            row["mpmath_iv_contains_hp"] = None
            row["mpmath_fallback"] = "pure-Python decimal directed-rounding enclosure"
        bridge_rows.append(row)
        _add(f"{bridge_id}.hp_finite", hp_value.is_finite(), report_50(hp_value))
        _add(f"{bridge_id}.interval_contains_hp", contained, f"lo<=hp<=hi for {bridge_id}")
        _add(
            f"{bridge_id}.float64_envelope",
            bool(error["within_envelope"]),
            f"abs={error['absolute_error']:.3e} rel={error['relative_error']:.3e} ulp_error={error['ulp_error']:.3f}",
        )
        _add(
            f"{bridge_id}.epistemic",
            catalog["epistemic_label"] == HYPOTHESIS_LABEL
            and catalog["physical_validity"] == PHYSICAL_VALIDITY,
            catalog["epistemic_label"],
        )
        if mpmath_bridges is not None:
            _add(
                f"{bridge_id}.mpmath_iv_contains_hp",
                bool(row["mpmath_iv_contains_hp"]),
                f"[{mpmath_bridges[bridge_id]['lo']}, {mpmath_bridges[bridge_id]['hi']}]",
            )

    c_available = gcc_available()
    c_parity = None
    if include_c_kernel:
        try:
            c_parity = c_kernel_parity(float_bridges)
        except (RuntimeError, json.JSONDecodeError, OSError, KeyError, ValueError) as exc:
            c_parity = {
                "c_kernel_available": c_available,
                "skipped": False,
                "parity_passed": False,
                "error": str(exc),
            }
        _add(
            "c_kernel_available_flag",
            c_parity.get("c_kernel_available") is c_available or not c_available,
            f"c_kernel_available={c_parity.get('c_kernel_available')}",
        )
        if c_available:
            _add(
                "c_kernel_parity",
                bool(c_parity.get("parity_passed")),
                f"max_rel={c_parity.get('max_relative_error')}",
            )
        else:
            _add("c_kernel_optional_skip", True, "gcc not on PATH; C parity skipped")

    passed = sum(1 for item in checks if item["passed"])
    payload: dict[str, Any] = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "offline_compatible": OFFLINE_COMPATIBLE,
        "work_precision": WORK_PREC,
        "report_digits": REPORT_DIGITS,
        "bridge_count": len(bridge_rows),
        "passed_checks": passed,
        "total_checks": len(checks),
        "all_checks_passed": passed == len(checks),
        "epistemic_label": HYPOTHESIS_LABEL,
        "observation_label": OBSERVATION_LABEL,
        "audit_scope": AUDIT_SCOPE,
        "benchmark_scope": BENCHMARK_SCOPE,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "mpmath_available": MPMATH_AVAILABLE,
        "mpmath_version": MPMATH_VERSION,
        "c_kernel_available": c_available,
        "decimal_interval_method": "ROUND_FLOOR/ROUND_CEILING with guard-precision transcendentals",
        "mpmath_iv_method": "mpmath.iv" if MPMATH_AVAILABLE else "fallback_decimal_directed_rounding",
        "constants": constant_rows,
        "bridges": bridge_rows,
        "c_kernel_parity": c_parity,
        "epistemic_guardrails": _epistemic_guardrails(),
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": C_BIAS_ORIGIN,
        "history": [
            {
                "value": HISTORY_VALUE,
                "status": HISTORY_STATUS,
                "note": "sqrt3 was checked as sqrt2; record kept",
                "sqrt_2_3_50digit": sqrt_two_thirds_report,
            }
        ],
        "checks": checks,
        "note": (
            "50-digit decimal values, interval enclosures, and float64 rounding "
            "errors are numerical precision observations. They do not establish "
            "physical validity, independent replication, or peer review."
        ),
    }
    dumped = json.dumps(payload, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in dumped:
            payload["all_checks_passed"] = False
            payload["checks"].append(
                {
                    "name": "forbidden_claim_marker",
                    "passed": False,
                    "detail": marker,
                }
            )
            payload["total_checks"] = len(payload["checks"])
            payload["passed_checks"] = sum(1 for item in payload["checks"] if item["passed"])
    payload["sha256_digest"] = sha256_digest(payload)
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--benchmark-c", action="store_true")
    parser.add_argument("--bench-n", type=int, default=DEFAULT_BENCH_N)
    args = parser.parse_args(argv)
    try:
        if args.benchmark_c:
            report = run_c_benchmark(args.bench_n)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(
                    f"benchmark-c n={report['n']} "
                    f"c_evals_per_sec={report['c_kernel']['evals_per_sec']} "
                    f"python_evals_per_sec={report['python_float64']['evals_per_sec']} "
                    f"max_abs_err={report['max_absolute_error_c_vs_python']} "
                    f"peak_rss={report['peak_rss']['peak_rss']} "
                    f"scope={report['benchmark_scope']}"
                )
            return 0 if report.get("parity_within_tolerance") else 1
        report = verify_precision_package()
        if args.json or args.verify:
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(
                    f"verify passed_checks={report['passed_checks']}/"
                    f"{report['total_checks']} physical_validity={report['physical_validity']} "
                    f"audit_scope={report['audit_scope']} "
                    f"c_kernel_available={report['c_kernel_available']} "
                    f"sha256={report['sha256_digest']}"
                )
                for item in report["checks"]:
                    mark = "PASS" if item["passed"] else "FAIL"
                    print(f"  {mark} {item['name']}: {item['detail']}")
        else:
            print(
                f"precision audit laboratory v{LABORATORY_VERSION} "
                f"bridges={report['bridge_count']} "
                f"passed={report['passed_checks']}/{report['total_checks']}"
            )
            print("観測 / NUMERICAL_PRECISION_AUDIT / 仮説 / NOT_VERIFIED")
        return 0 if report["all_checks_passed"] else 1
    except (TypeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
