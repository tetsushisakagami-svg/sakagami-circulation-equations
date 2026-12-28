#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SymPy symbolic verification for the 1L Earth-Sphere special bridges.
Verification Laboratory v3.300

This module checks algebraic limit recovery, first-order Taylor terms in λ,
dimensional consistency, and numeric agreement with earth_1l_special_bridge.py.

Symbolic algebraic consistency of lim_{λ→0} f(x, λ) == f_std(x) is an
observation (`観測` / `SYMBOLIC_LIMIT_VERIFIED`) about the written formulas.
It is not a proof of physical validity. Every 1L bridge remains a hypothesis
(`仮説`, `physical_validity: NOT_VERIFIED`).

Scope:
    symbolic_scope = ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY

c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

Run:
    python3 symbolic_verification.py --verify --json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any, Callable, Mapping

LABORATORY_VERSION = "3.300"
PACKAGE_VERSION = "3.100"
PACKAGE_ID = "SYMBOLIC-VERIFICATION-3.100"
AUTHOR = "Tetsushi Sakagami"

HYPOTHESIS_LABEL = "仮説"
OBSERVATION_LABEL = "観測"
PHYSICAL_VALIDITY = "NOT_VERIFIED"
SYMBOLIC_SCOPE = "ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY"
SYMBOLIC_LIMIT_STATUS = "SYMBOLIC_LIMIT_VERIFIED"
HISTORY_VALUE = 0.81649658
HISTORY_STATUS = "RESOLVED_INPUT_ERROR"
C_BIAS_ORIGIN = "normalization so that eq8 = 1; geometric origin unconfirmed"

NUMERIC_RTOL = 1.0e-12
REPRESENTATIVE_LAMBDAS = (1.0e-3, 1.0e-2, 5.0e-2)

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "refutes Einstein",
    "refutes special relativity",
    "proof of the Riemann",
)

SYMPY_MISSING_MESSAGE = (
    "ERROR: sympy is required for symbolic_verification.py. "
    "Install it with: pip install sympy"
)

try:
    import sympy as sp

    SYMPY_AVAILABLE = True
    SYMPY_VERSION = getattr(sp, "__version__", "unknown")
    SYMPY_IMPORT_ERROR = None
except ImportError as exc:  # pragma: no cover - exercised only without sympy
    sp = None  # type: ignore[assignment]
    SYMPY_AVAILABLE = False
    SYMPY_VERSION = None
    SYMPY_IMPORT_ERROR = str(exc)


def require_sympy() -> None:
    if not SYMPY_AVAILABLE:
        raise RuntimeError(SYMPY_MISSING_MESSAGE)


def _almost_equal(left: float, right: float, *, rtol: float = NUMERIC_RTOL) -> bool:
    if not (math.isfinite(left) and math.isfinite(right)):
        return left == right
    scale = max(abs(left), abs(right), 1.0)
    return abs(left - right) <= rtol * scale


def _relative_error(left: float, right: float) -> float:
    scale = max(abs(left), abs(right), 1.0e-30)
    return abs(left - right) / scale


def _expr_text(expr: Any) -> str:
    return str(sp.simplify(expr))


def _expr_latex(expr: Any) -> str:
    return sp.latex(sp.simplify(expr))


def _algebraically_zero(expr: Any) -> bool:
    """Return True when a symbolic residual is identically zero."""
    candidates = [expr]
    try:
        candidates.append(sp.expand_trig(expr))
    except (TypeError, ValueError, AttributeError):
        pass
    try:
        candidates.append(expr.rewrite(sp.exp))
    except (TypeError, ValueError, AttributeError):
        pass
    for candidate in candidates:
        simplified = sp.simplify(candidate)
        if simplified == 0:
            return True
        if simplified.equals(0) is True:
            return True
        try:
            if sp.trigsimp(simplified) == 0:
                return True
        except (TypeError, ValueError, AttributeError):
            pass
    return False


def _limit_matches_standard(bridge_expr: Any, standard_expr: Any, lam: Any) -> tuple[bool, Any, Any]:
    limit_expr = sp.limit(bridge_expr, lam, 0)
    residual = sp.simplify(limit_expr - standard_expr)
    matched = _algebraically_zero(residual)
    if not matched:
        matched = _algebraically_zero(sp.expand_trig(limit_expr) - standard_expr)
        if matched:
            residual = sp.Integer(0)
            limit_expr = sp.simplify(sp.expand_trig(limit_expr))
    return matched, limit_expr, residual


def _first_order_series(bridge_expr: Any, lam: Any) -> tuple[Any, Any]:
    series_expr = sp.series(bridge_expr, lam, 0, 2).removeO()
    constant = series_expr.subs(lam, 0)
    o_lambda = sp.simplify(series_expr - constant)
    return series_expr, o_lambda


# Dimension vectors: (M, L, T, Theta, I, N)
DIMLESS = (0, 0, 0, 0, 0, 0)
DIM_M = (1, 0, 0, 0, 0, 0)
DIM_L = (0, 1, 0, 0, 0, 0)
DIM_T = (0, 0, 1, 0, 0, 0)
DIM_THETA = (0, 0, 0, 1, 0, 0)
DIM_I = (0, 0, 0, 0, 1, 0)
DIM_N = (0, 0, 0, 0, 0, 1)
DIM_V = (0, 1, -1, 0, 0, 0)
DIM_E = (1, 2, -2, 0, 0, 0)
DIM_P = (1, 1, -1, 0, 0, 0)
DIM_PHI = (0, 2, -2, 0, 0, 0)
DIM_S = (1, 2, -2, -1, 0, 0)
DIM_G = (-1, 3, -2, 0, 0, 0)
DIM_HBAR = (1, 2, -1, 0, 0, 0)
DIM_KE = (1, 3, -4, 0, -2, 0)
DIM_Q = (0, 0, 1, 0, 1, 0)
DIM_EFIELD = (1, 1, -3, 0, -1, 0)


def _dim_add(left: tuple[int, ...], right: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(a + b for a, b in zip(left, right))


def _dim_scale(dim: tuple[int, ...], factor: int) -> tuple[int, ...]:
    return tuple(factor * value for value in dim)


def _is_dimensionless(dim: tuple[int, ...]) -> bool:
    return dim == DIMLESS


def _dimension_of(expr: Any, symbol_dims: Mapping[Any, tuple[int, ...]]) -> tuple[int, ...]:
    if expr in symbol_dims:
        return symbol_dims[expr]
    if getattr(expr, "is_Number", False) or expr in (sp.pi, sp.E, sp.I):
        return DIMLESS
    if expr.is_Symbol:
        raise ValueError(f"missing dimension for symbol {expr}")
    if expr.is_Add:
        dims = [_dimension_of(arg, symbol_dims) for arg in expr.args]
        first = dims[0]
        if any(item != first for item in dims[1:]):
            raise ValueError(f"inconsistent additive dimensions in {expr}")
        return first
    if expr.is_Mul:
        total = DIMLESS
        for arg in expr.args:
            total = _dim_add(total, _dimension_of(arg, symbol_dims))
        return total
    if expr.is_Pow:
        base_dim = _dimension_of(expr.base, symbol_dims)
        exponent = expr.exp
        if not _is_dimensionless(_dimension_of(exponent, symbol_dims)):
            raise ValueError(f"non-dimensionless exponent in {expr}")
        if exponent.is_Integer:
            return _dim_scale(base_dim, int(exponent))
        if exponent == sp.Rational(1, 2) or exponent == sp.Rational(-1, 2):
            if any(value % 2 != 0 for value in base_dim):
                # Allow half-integer dimensions such as sqrt(energy^2) after simplification.
                scaled = []
                for value in base_dim:
                    if value % 2 != 0:
                        raise ValueError(f"non-even dimension under square root in {expr}")
                    scaled.append(value // 2 if exponent == sp.Rational(1, 2) else -(value // 2))
                return tuple(scaled)
            factor = 1 if exponent == sp.Rational(1, 2) else -1
            return tuple(factor * (value // 2) for value in base_dim)
        if _is_dimensionless(base_dim):
            return DIMLESS
        raise ValueError(f"unsupported power {expr}")
    if expr.func in (sp.sqrt,):
        base_dim = _dimension_of(expr.args[0], symbol_dims)
        scaled = []
        for value in base_dim:
            if value % 2 != 0:
                raise ValueError(f"non-even dimension under sqrt in {expr}")
            scaled.append(value // 2)
        return tuple(scaled)
    if expr.func in (sp.tanh, sp.atanh, sp.exp, sp.log, sp.sin, sp.cos, sp.Abs):
        arg_dim = _dimension_of(expr.args[0], symbol_dims)
        if not _is_dimensionless(arg_dim) and expr.func is not sp.Abs:
            raise ValueError(f"{expr.func} requires a dimensionless argument: {expr}")
        return DIMLESS if expr.func is not sp.Abs else arg_dim
    if expr.func is sp.hypot:
        dims = [_dimension_of(arg, symbol_dims) for arg in expr.args]
        if any(item != dims[0] for item in dims[1:]):
            raise ValueError(f"hypot arguments have mixed dimensions: {expr}")
        return dims[0]
    raise ValueError(f"unsupported expression for dimensional analysis: {expr}")


def _build_symbols() -> dict[str, Any]:
    lam = sp.symbols("lam", real=True, nonnegative=True)
    kappa = sp.symbols("kappa", real=True, positive=True)
    v, u = sp.symbols("v u", real=True)
    c = sp.symbols("c", real=True, positive=True)
    beta = sp.symbols("beta", real=True)
    p, mass = sp.symbols("p m", real=True, nonnegative=True)
    dt = sp.symbols("dt", real=True)
    r, r_s, mass_g, G = sp.symbols("r r_s M G", real=True, positive=True)
    dQ = sp.symbols("dQ", real=True)
    temperature, t_ref = sp.symbols("T T_ref", real=True, positive=True)
    delta_x, hbar, length_ref = sp.symbols("delta_x hbar L_ref", real=True, positive=True)
    charge, k_e = sp.symbols("Q k_e", real=True)
    radius, r_ref = sp.symbols("r_em r_ref", real=True, positive=True)
    return {
        "lam": lam,
        "kappa": kappa,
        "v": v,
        "u": u,
        "c": c,
        "beta": beta,
        "p": p,
        "m": mass,
        "dt": dt,
        "r": r,
        "r_s": r_s,
        "M": mass_g,
        "G": G,
        "dQ": dQ,
        "T": temperature,
        "T_ref": t_ref,
        "delta_x": delta_x,
        "hbar": hbar,
        "L_ref": length_ref,
        "Q": charge,
        "r_em": radius,
        "k_e": k_e,
        "r_ref": r_ref,
    }


def symbolic_bridge_catalog() -> list[dict[str, Any]]:
    """Return the 9 symbolic 1L bridges with exact matching formulas."""
    require_sympy()
    s = _build_symbols()
    lam = s["lam"]
    kappa = s["kappa"]
    eps = (lam * kappa) ** 2
    beta = s["v"] / s["c"]
    energy_scale = sp.sqrt((s["p"] * s["c"]) ** 2 + (s["m"] * s["c"] ** 2) ** 2)
    rapidity_scale = sp.sqrt(1 + eps)
    gamma_std = 1 / sp.sqrt(1 - beta ** 2)
    gamma_br = 1 / sp.sqrt(1 - beta ** 2 + eps)

    catalog = [
        {
            "id": "sr_lorentz_gamma",
            "standard_expr": gamma_std,
            "bridged_expr": gamma_br,
            "standard_formula": r"\gamma(v)=1/\sqrt{1-v^{2}/c^{2}}",
            "bridged_formula": r"\gamma_{\lambda}(v)=1/\sqrt{1-v^{2}/c^{2}+(\lambda\kappa)^{2}}",
            "dimensionless_ratios": ("beta = v/c", "lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["v"]: DIM_V,
                s["c"]: DIM_V,
            },
            "numeric_args": ("v", "c", "lam"),
            "lambdify_symbols": (s["v"], s["c"], lam, kappa),
        },
        {
            "id": "sr_energy_momentum",
            "standard_expr": energy_scale,
            "bridged_expr": sp.sqrt(
                (s["p"] * s["c"]) ** 2 + (s["m"] * s["c"] ** 2) ** 2 + (lam * kappa * energy_scale) ** 2
            ),
            "standard_formula": r"E=\sqrt{(pc)^{2}+(mc^{2})^{2}}",
            "bridged_formula": r"E_{\lambda}=\sqrt{(pc)^{2}+(mc^{2})^{2}+(\lambda\kappa s)^{2}},\ s=\mathrm{hypot}(pc,mc^{2})",
            "dimensionless_ratios": ("lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["p"]: DIM_P,
                s["m"]: DIM_M,
                s["c"]: DIM_V,
            },
            "numeric_args": ("p", "m", "c", "lam"),
            "lambdify_symbols": (s["p"], s["m"], s["c"], lam, kappa),
        },
        {
            "id": "sr_proper_time",
            "standard_expr": s["dt"] / gamma_std,
            "bridged_expr": s["dt"] / gamma_br,
            "standard_formula": r"\mathrm{d}\tau=\mathrm{d}t/\gamma(v)",
            "bridged_formula": r"\mathrm{d}\tau_{\lambda}=\mathrm{d}t/\gamma_{\lambda}(v)",
            "dimensionless_ratios": ("beta = v/c", "lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["v"]: DIM_V,
                s["c"]: DIM_V,
                s["dt"]: DIM_T,
            },
            "numeric_args": ("dt", "v", "c", "lam"),
            "lambdify_symbols": (s["dt"], s["v"], s["c"], lam, kappa),
        },
        {
            "id": "sr_velocity_addition",
            "standard_expr": (s["u"] + s["v"]) / (1 + s["u"] * s["v"] / s["c"] ** 2),
            "bridged_expr": s["c"]
            * sp.tanh(
                sp.atanh((s["u"] / s["c"]) / rapidity_scale)
                + sp.atanh((s["v"] / s["c"]) / rapidity_scale)
            ),
            "standard_formula": r"u\oplus v=(u+v)/(1+uv/c^{2})",
            "bridged_formula": r"u\oplus_{\lambda} v=c\tanh(\mathrm{artanh}(\beta_u/s)+\mathrm{artanh}(\beta_v/s)),\ s=\sqrt{1+(\lambda\kappa)^{2}}",
            "dimensionless_ratios": ("beta_u = u/c", "beta_v = v/c", "lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["u"]: DIM_V,
                s["v"]: DIM_V,
                s["c"]: DIM_V,
            },
            "numeric_args": ("u", "v", "c", "lam"),
            "lambdify_symbols": (s["u"], s["v"], s["c"], lam, kappa),
        },
        {
            "id": "sr_doppler",
            "standard_expr": sp.sqrt((1 - s["beta"]) / (1 + s["beta"])),
            "bridged_expr": sp.sqrt((1 - s["beta"] + eps) / (1 + s["beta"] + eps)),
            "standard_formula": r"f_{\mathrm{obs}}/f_{\mathrm{src}}=\sqrt{(1-\beta)/(1+\beta)}",
            "bridged_formula": r"R_{\lambda}=\sqrt{(1-\beta+(\lambda\kappa)^{2})/(1+\beta+(\lambda\kappa)^{2})}",
            "dimensionless_ratios": ("beta", "lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["beta"]: DIMLESS,
            },
            "numeric_args": ("beta", "lam"),
            "lambdify_symbols": (s["beta"], lam, kappa),
        },
        {
            "id": "gr_schwarzschild_horizon",
            "standard_expr": 1 / sp.sqrt(1 - s["r_s"] / s["r"]) - 1,
            "bridged_expr": 1 / sp.sqrt(1 - s["r_s"] / s["r"] + eps) - 1,
            "standard_formula": r"z=1/\sqrt{1-r_s/r}-1,\quad \Phi=-GM/r",
            "bridged_formula": r"z_{\lambda}=1/\sqrt{1-r_s/r+(\lambda\kappa)^{2}}-1,\ \Phi_{\lambda}=-GM/(r+\lambda\kappa r_s)",
            "dimensionless_ratios": ("r_s/r", "lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["r"]: DIM_L,
                s["r_s"]: DIM_L,
            },
            "numeric_args": ("r", "mass", "c", "lam"),
            "lambdify_symbols": (s["r"], s["r_s"], lam, kappa),
            "companions": [
                {
                    "id": "gr_weak_field_potential",
                    "standard_expr": -s["G"] * s["M"] / s["r"],
                    "bridged_expr": -s["G"] * s["M"] / (s["r"] + lam * kappa * s["r_s"]),
                    "standard_formula": r"\Phi=-GM/r",
                    "bridged_formula": r"\Phi_{\lambda}=-GM/(r+\lambda\kappa r_s)",
                    "dimensionless_ratios": ("lambda", "kappa"),
                    "symbol_dims": {
                        s["lam"]: DIMLESS,
                        s["kappa"]: DIMLESS,
                        s["G"]: DIM_G,
                        s["M"]: DIM_M,
                        s["r"]: DIM_L,
                        s["r_s"]: DIM_L,
                    },
                    "numeric_args": ("r", "mass", "c", "lam"),
                    "lambdify_symbols": (s["r"], s["M"], s["G"], s["r_s"], lam, kappa),
                }
            ],
        },
        {
            "id": "thermo_entropy_dissipation",
            "standard_expr": s["dQ"] / s["T"],
            "bridged_expr": s["dQ"] / (s["T"] + lam * kappa * s["T_ref"]),
            "standard_formula": r"\mathrm{d}S=\delta Q_{\mathrm{rev}}/T",
            "bridged_formula": r"\mathrm{d}S_{\lambda}=\delta Q/(T+\lambda\kappa T_{\mathrm{ref}})",
            "dimensionless_ratios": ("T/T_ref", "lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["dQ"]: DIM_E,
                s["T"]: DIM_THETA,
                s["T_ref"]: DIM_THETA,
            },
            "numeric_args": ("dQ", "temperature", "lam"),
            "lambdify_symbols": (s["dQ"], s["T"], s["T_ref"], lam, kappa),
        },
        {
            "id": "quantum_heisenberg",
            "standard_expr": (s["hbar"] / 2) / s["delta_x"],
            "bridged_expr": (s["hbar"] / 2) / (s["delta_x"] + lam * kappa * s["L_ref"]),
            "standard_formula": r"\Delta p_{\min}=(\hbar/2)/\Delta x",
            "bridged_formula": r"\Delta p_{\lambda}=(\hbar/2)/(\Delta x+\lambda\kappa L_{\mathrm{ref}})",
            "dimensionless_ratios": ("delta_x/L_ref", "lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["hbar"]: DIM_HBAR,
                s["delta_x"]: DIM_L,
                s["L_ref"]: DIM_L,
            },
            "numeric_args": ("delta_x", "hbar", "lam"),
            "lambdify_symbols": (s["delta_x"], s["hbar"], s["L_ref"], lam, kappa),
        },
        {
            "id": "em_maxwell_lorentz",
            "standard_expr": s["k_e"] * s["Q"] / s["r_em"] ** 2,
            "bridged_expr": s["k_e"] * s["Q"] / (s["r_em"] ** 2 + (lam * kappa * s["r_ref"]) ** 2),
            "standard_formula": r"E=k_e Q/r^{2},\quad F=q(E+vB)",
            "bridged_formula": r"E_{\lambda}=k_e Q/(r^{2}+(\lambda\kappa r_{\mathrm{ref}})^{2})",
            "dimensionless_ratios": ("r/r_ref", "lambda", "kappa"),
            "symbol_dims": {
                s["lam"]: DIMLESS,
                s["kappa"]: DIMLESS,
                s["k_e"]: DIM_KE,
                s["Q"]: DIM_Q,
                s["r_em"]: DIM_L,
                s["r_ref"]: DIM_L,
            },
            "numeric_args": ("charge", "r", "k_e", "lam"),
            "lambdify_symbols": (s["Q"], s["r_em"], s["k_e"], s["r_ref"], lam, kappa),
        },
    ]
    return catalog


def _numeric_callable(entry: Mapping[str, Any]) -> Callable[..., float]:
    fn = sp.lambdify(entry["lambdify_symbols"], entry["bridged_expr"], modules="math")
    return fn


def _numeric_inputs_for(bridge_id: str, lam: float) -> dict[str, float]:
    import earth_1l_special_bridge as bridge

    record = bridge.get_bridge(bridge_id)
    payload = dict(record["default_inputs"])
    if bridge_id == "sr_lorentz_gamma":
        return {
            "args": (payload["v"], payload["c"], lam, bridge.KAPPA),
            "numeric": float(
                bridge.sr_lorentz_gamma_bridged(payload["v"], payload["c"], lam)
            ),
        }
    if bridge_id == "sr_energy_momentum":
        return {
            "args": (payload["p"], payload["m"], payload["c"], lam, bridge.KAPPA),
            "numeric": float(
                bridge.sr_energy_momentum_bridged(
                    payload["p"], payload["m"], payload["c"], lam
                )
            ),
        }
    if bridge_id == "sr_proper_time":
        return {
            "args": (payload["dt"], payload["v"], payload["c"], lam, bridge.KAPPA),
            "numeric": float(
                bridge.sr_proper_time_bridged(
                    payload["dt"], payload["v"], payload["c"], lam
                )
            ),
        }
    if bridge_id == "sr_velocity_addition":
        return {
            "args": (payload["u"], payload["v"], payload["c"], lam, bridge.KAPPA),
            "numeric": float(
                bridge.sr_velocity_addition_bridged(
                    payload["u"], payload["v"], payload["c"], lam
                )
            ),
        }
    if bridge_id == "sr_doppler":
        return {
            "args": (payload["beta"], lam, bridge.KAPPA),
            "numeric": float(bridge.sr_doppler_bridged(payload["beta"], lam)),
        }
    if bridge_id == "gr_schwarzschild_horizon":
        light = payload.get("c", bridge.C_LIGHT)
        rs = 2.0 * bridge.G_NEWTON * payload["mass"] / (light ** 2)
        # Default catalog radius makes z tiny, so 1/sqrt-1 cancellation inflates
        # relative error. Use an exterior radius where z is order-one.
        radius = 10.0 * rs
        return {
            "args": (radius, rs, lam, bridge.KAPPA),
            "numeric": float(
                bridge.gr_schwarzschild_redshift_bridged(
                    radius, payload["mass"], light, lam
                )
            ),
            "companion": {
                "args": (radius, payload["mass"], bridge.G_NEWTON, rs, lam, bridge.KAPPA),
                "numeric": float(
                    bridge.gr_weak_field_potential_bridged(
                        radius, payload["mass"], light, lam
                    )
                ),
            },
        }
    if bridge_id == "thermo_entropy_dissipation":
        return {
            "args": (payload["dQ"], payload["temperature"], bridge.T_REF, lam, bridge.KAPPA),
            "numeric": float(
                bridge.thermo_clausius_entropy_bridged(
                    payload["dQ"], payload["temperature"], lam, bridge.T_REF
                )
            ),
        }
    if bridge_id == "quantum_heisenberg":
        hbar = payload.get("hbar", bridge.HBAR)
        return {
            "args": (payload["delta_x"], hbar, bridge.LENGTH_REF, lam, bridge.KAPPA),
            "numeric": float(
                bridge.quantum_min_momentum_bridged(
                    payload["delta_x"], hbar, lam, bridge.LENGTH_REF
                )
            ),
        }
    if bridge_id == "em_maxwell_lorentz":
        k_e = payload.get("k_e", bridge.K_COULOMB)
        return {
            "args": (
                payload["charge"],
                payload["r"],
                k_e,
                bridge.R_REF,
                lam,
                bridge.KAPPA,
            ),
            "numeric": float(
                bridge.em_coulomb_field_bridged(
                    payload["charge"], payload["r"], k_e, lam, bridge.R_REF
                )
            ),
        }
    raise ValueError(f"unknown bridge id: {bridge_id}")


def _symbol_by_name(symbol_dims: Mapping[Any, tuple[int, ...]], name: str) -> Any | None:
    for symbol in symbol_dims:
        if getattr(symbol, "name", None) == name:
            return symbol
    return None


def _check_dimensions(entry: Mapping[str, Any]) -> dict[str, Any]:
    symbol_dims = entry["symbol_dims"]
    lam = _symbol_by_name(symbol_dims, "lam")
    kappa = _symbol_by_name(symbol_dims, "kappa")
    lambda_dimensionless = lam is not None and _is_dimensionless(symbol_dims[lam])
    kappa_dimensionless = kappa is not None and _is_dimensionless(symbol_dims[kappa])
    standard_dim = _dimension_of(entry["standard_expr"], symbol_dims)
    bridged_dim = _dimension_of(entry["bridged_expr"], symbol_dims)
    matched = (
        lambda_dimensionless
        and kappa_dimensionless
        and standard_dim == bridged_dim
    )
    return {
        "lambda_dimensionless": lambda_dimensionless,
        "kappa_dimensionless": kappa_dimensionless,
        "dimensionless_ratios": list(entry["dimensionless_ratios"]),
        "standard_dimension": list(standard_dim),
        "bridged_dimension": list(bridged_dim),
        "dimensionally_identical": standard_dim == bridged_dim,
        "passed": matched,
    }


def _numeric_cross_check(entry: Mapping[str, Any]) -> dict[str, Any]:
    fn = _numeric_callable(entry)
    rows = []
    passed = True
    for lam in REPRESENTATIVE_LAMBDAS:
        packed = _numeric_inputs_for(entry["id"], lam)
        symbolic_value = float(fn(*packed["args"]))
        numeric_value = float(packed["numeric"])
        rel = _relative_error(symbolic_value, numeric_value)
        row_ok = _almost_equal(symbolic_value, numeric_value) and rel < NUMERIC_RTOL
        passed = passed and row_ok
        rows.append(
            {
                "lambda_coupling": lam,
                "symbolic_value": symbolic_value,
                "numeric_value": numeric_value,
                "relative_error": rel,
                "passed": row_ok,
            }
        )
        companion_entry = None
        if entry.get("companions"):
            companion_entry = entry["companions"][0]
        if companion_entry is not None and "companion" in packed:
            companion_fn = _numeric_callable(companion_entry)
            companion_symbolic = float(companion_fn(*packed["companion"]["args"]))
            companion_numeric = float(packed["companion"]["numeric"])
            companion_rel = _relative_error(companion_symbolic, companion_numeric)
            companion_ok = (
                _almost_equal(companion_symbolic, companion_numeric)
                and companion_rel < NUMERIC_RTOL
            )
            passed = passed and companion_ok
            rows.append(
                {
                    "lambda_coupling": lam,
                    "companion_id": companion_entry["id"],
                    "symbolic_value": companion_symbolic,
                    "numeric_value": companion_numeric,
                    "relative_error": companion_rel,
                    "passed": companion_ok,
                }
            )
    return {"passed": passed, "samples": rows, "rtol": NUMERIC_RTOL}


def _lambda_symbol(entry: Mapping[str, Any]) -> Any:
    for symbol in entry["bridged_expr"].free_symbols:
        if symbol.name == "lam":
            return symbol
    return _build_symbols()["lam"]


def analyze_formula(entry: Mapping[str, Any]) -> dict[str, Any]:
    require_sympy()
    lam = _lambda_symbol(entry)
    matched, limit_expr, residual = _limit_matches_standard(
        entry["bridged_expr"], entry["standard_expr"], lam
    )
    series_expr, o_lambda = _first_order_series(entry["bridged_expr"], lam)
    dimensions = _check_dimensions(entry)
    return {
        "id": entry["id"],
        "standard_formula": entry["standard_formula"],
        "bridged_formula": entry["bridged_formula"],
        "standard_expr": _expr_text(entry["standard_expr"]),
        "bridged_expr": _expr_text(entry["bridged_expr"]),
        "symbolic_limit": _expr_text(limit_expr),
        "limit_residual": _expr_text(residual) if not matched else "0",
        "symbolic_limit_verified": matched,
        "symbolic_limit_status": SYMBOLIC_LIMIT_STATUS if matched else "SYMBOLIC_LIMIT_FAILED",
        "algebraic_consistency_label": OBSERVATION_LABEL if matched else HYPOTHESIS_LABEL,
        "first_order_series": _expr_text(series_expr),
        "o_lambda_term": _expr_text(o_lambda),
        "o_lambda_term_latex": _expr_latex(o_lambda),
        "dimensional_consistency": dimensions,
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "symbolic_scope": SYMBOLIC_SCOPE,
    }


def analyze_bridge(entry: Mapping[str, Any]) -> dict[str, Any]:
    report = analyze_formula(entry)
    report["numeric_cross_check"] = _numeric_cross_check(entry)
    companions = []
    for companion in entry.get("companions", []):
        companion_report = analyze_formula(companion)
        companions.append(companion_report)
    if companions:
        report["companions"] = companions
    return report


def verify_symbolic_package() -> dict[str, Any]:
    require_sympy()
    from earth_1l_special_bridge import BRIDGE_COUNT, BRIDGE_IDS, KAPPA

    catalog = symbolic_bridge_catalog()
    checks: list[dict[str, Any]] = []

    def _add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    _add("sympy_available", SYMPY_AVAILABLE, f"sympy={SYMPY_VERSION}")
    _add("bridge_count", len(catalog) == 9 == BRIDGE_COUNT, f"bridge_count={len(catalog)}")
    _add(
        "bridge_ids_match_numeric_package",
        tuple(entry["id"] for entry in catalog) == BRIDGE_IDS,
        ",".join(BRIDGE_IDS),
    )
    _add("kappa_identity", abs(KAPPA - 1.0 / 6.0) <= 1.0e-15, f"kappa={KAPPA}")
    _add(
        "history_kept",
        HISTORY_VALUE == 0.81649658 and HISTORY_STATUS == "RESOLVED_INPUT_ERROR",
        HISTORY_STATUS,
    )
    _add("c_bias_origin_unconfirmed", "unconfirmed" in C_BIAS_ORIGIN, C_BIAS_ORIGIN)

    bridges = []
    for entry in catalog:
        report = analyze_bridge(entry)
        bridges.append(report)
        _add(
            f"{entry['id']}.symbolic_limit",
            report["symbolic_limit_verified"],
            report["limit_residual"],
        )
        _add(
            f"{entry['id']}.first_order_series",
            bool(report["first_order_series"]) and "o_lambda_term" in report,
            report["o_lambda_term"],
        )
        _add(
            f"{entry['id']}.dimensional_consistency",
            report["dimensional_consistency"]["passed"],
            json.dumps(report["dimensional_consistency"]["dimensionless_ratios"]),
        )
        _add(
            f"{entry['id']}.numeric_cross_check",
            report["numeric_cross_check"]["passed"],
            f"samples={len(report['numeric_cross_check']['samples'])}",
        )
        _add(
            f"{entry['id']}.epistemic",
            report["epistemic_label"] == HYPOTHESIS_LABEL
            and report["physical_validity"] == PHYSICAL_VALIDITY
            and report["symbolic_scope"] == SYMBOLIC_SCOPE,
            report["epistemic_label"],
        )
        for companion in report.get("companions", []):
            _add(
                f"{companion['id']}.symbolic_limit",
                companion["symbolic_limit_verified"],
                companion["limit_residual"],
            )
            _add(
                f"{companion['id']}.first_order_series",
                bool(companion["first_order_series"]),
                companion["o_lambda_term"],
            )
            _add(
                f"{companion['id']}.dimensional_consistency",
                companion["dimensional_consistency"]["passed"],
                json.dumps(companion["dimensional_consistency"]["dimensionless_ratios"]),
            )

    passed = sum(1 for item in checks if item["passed"])
    payload = {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "sympy_available": SYMPY_AVAILABLE,
        "sympy_version": SYMPY_VERSION,
        "bridge_count": len(bridges),
        "passed_checks": passed,
        "total_checks": len(checks),
        "all_checks_passed": passed == len(checks),
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "symbolic_scope": SYMBOLIC_SCOPE,
        "symbolic_limit_status": SYMBOLIC_LIMIT_STATUS
        if all(row["symbolic_limit_verified"] for row in bridges)
        else "SYMBOLIC_LIMIT_FAILED",
        "algebraic_consistency_label": OBSERVATION_LABEL,
        "algebraic_consistency_note": (
            "lim_{lambda->0} f(x, lambda) == f_std(x) is an algebraic identity check "
            "on the written formulas. It is not a proof of physical validity, "
            "independent replication, or peer review."
        ),
        "c_bias": "1/(6*sqrt(3))",
        "c_bias_origin": C_BIAS_ORIGIN,
        "history": [
            {
                "value": HISTORY_VALUE,
                "status": HISTORY_STATUS,
                "note": "sqrt3 was checked as sqrt2; record kept",
            }
        ],
        "bridges": bridges,
        "checks": checks,
        "note": (
            "Symbolic limits, O(lambda) series, dimensional consistency, and "
            "numeric cross-checks cover algebraic structure only. Bridge entries "
            "remain hypotheses with physical_validity NOT_VERIFIED."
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
    return payload


def missing_sympy_payload() -> dict[str, Any]:
    return {
        "package_id": PACKAGE_ID,
        "laboratory_version": LABORATORY_VERSION,
        "sympy_available": False,
        "all_checks_passed": False,
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "symbolic_scope": SYMBOLIC_SCOPE,
        "error": SYMPY_MISSING_MESSAGE,
        "import_error": SYMPY_IMPORT_ERROR,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    if not SYMPY_AVAILABLE:
        payload = missing_sympy_payload()
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print(SYMPY_MISSING_MESSAGE, file=sys.stderr)
        return 2
    try:
        report = verify_symbolic_package()
        if args.json or args.verify:
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(
                    f"verify passed_checks={report['passed_checks']}/"
                    f"{report['total_checks']} physical_validity={report['physical_validity']} "
                    f"symbolic_scope={report['symbolic_scope']}"
                )
                for item in report["checks"]:
                    mark = "PASS" if item["passed"] else "FAIL"
                    print(f"  {mark} {item['name']}: {item['detail']}")
        else:
            print(
                f"symbolic verification laboratory v{LABORATORY_VERSION} "
                f"bridges={report['bridge_count']} "
                f"passed={report['passed_checks']}/{report['total_checks']}"
            )
            print("仮説 / NOT_VERIFIED / ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY")
        return 0 if report["all_checks_passed"] else 1
    except (TypeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
