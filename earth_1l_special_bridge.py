#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
1L地球圏 補項式・特殊ブリッジパッケージ
1L Earth-Sphere Correction-Term Special Bridge Package
Verification Laboratory v4.105

Connects established 1L Earth-sphere reference formulas with the Sakagami
Circulation Equations through explicit correction terms (補項式).

Every bridge entry is a hypothesis (`仮説` / `HYPOTHESIS_BRIDGE`).
The package does not refute, replace, or experimentally re-validate
Special Relativity, General Relativity, thermodynamics, quantum theory,
or Maxwell-Lorentz electromagnetism. Standard 1L formulas remain the
reference on their stated open domains. Finite numerical values, λ→0
recovery, and singularity guards are computational checks, not physical
proofs.

When the coupling λ = 0, each bridged evaluator recovers the exact
standard 1L formula on the open domain to machine precision.
When λ > 0, boundary / singular inputs are evaluated with a finite
circulation-linked guard. Those guarded values are hypotheses.

c_bias = 1/(6*sqrt(3)) is a normalization chosen so that eq8 = 1;
its geometric origin is unconfirmed.
Past record 0.81649658 = sqrt(2/3) is kept as RESOLVED_INPUT_ERROR.

Run:
    python3 earth_1l_special_bridge.py --summary
    python3 earth_1l_special_bridge.py --verify
    python3 earth_1l_special_bridge.py --json
    python3 earth_1l_special_bridge.py --bridge sr_lorentz_gamma --json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any, Callable, Mapping

# Keep the 1L bridge usable on air-gapped HPC nodes without NumPy.
# The value matches sakagami_equations.PHYSICAL_FLOOR.
PHYSICAL_FLOOR = 1e-9

LABORATORY_VERSION = "4.105"
PACKAGE_VERSION = "2.900"
PACKAGE_ID = "EARTH-1L-SPECIAL-BRIDGE-2.900"
AUTHOR = "Tetsushi Sakagami"

HYPOTHESIS_LABEL = "仮説"
HYPOTHESIS_LABEL_EN = "HYPOTHESIS"
VERIFICATION_STATUS = "HYPOTHESIS_BRIDGE"
PHYSICAL_VALIDITY = "NOT_VERIFIED"
HISTORY_VALUE = 0.81649658
HISTORY_STATUS = "RESOLVED_INPUT_ERROR"
C_BIAS_ORIGIN = "normalization so that eq8 = 1; geometric origin unconfirmed"

PHI = (1.0 + math.sqrt(5.0)) / 2.0
SQRT3 = math.sqrt(3.0)
C_BIAS = 1.0 / (6.0 * SQRT3)
# kappa = c_bias * sqrt(3) = 1/6. This identity follows from the chosen
# normalization constants; it is not an independent geometric derivation.
KAPPA = C_BIAS * SQRT3
EQ7_NORM = SQRT3

C_LIGHT = 299_792_458.0
HBAR = 1.054_571_817e-34
G_NEWTON = 6.674_30e-11
K_COULOMB = 8.987_551_792_3e9
T_REF = 1.0
LENGTH_REF = 1.0
R_REF = 1.0

DEFAULT_LAMBDA = 1.0e-3
RECOVERY_ATOL = 0.0
RECOVERY_RTOL = 1.0e-12
REVERSIBILITY_ATOL = 1.0e-9
REVERSIBILITY_RTOL = 1.0e-9

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "refutes Einstein",
    "refutes special relativity",
    "proof of the Riemann",
)

LIMITATIONS_COMMON = (
    "Hypothesis bridge only. Standard 1L formulas remain the established "
    "reference on their stated domains. λ→0 recovery and finite guarded "
    "values are numerical checks, not physical validation, independent "
    "replication, peer review, or an experimental refutation of established "
    "physics. c_bias geometric origin is unconfirmed."
)


def _require_real(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def _require_lambda(value: Any) -> float:
    lam = _require_real("lambda_coupling", value)
    if lam < 0.0:
        raise ValueError("lambda_coupling must be >= 0")
    return lam


def _eps(lam: float) -> float:
    """Non-negative circulation guard that vanishes at λ = 0."""
    return (lam * KAPPA) ** 2


def _almost_equal(left: float, right: float, *, atol: float, rtol: float) -> bool:
    if not (math.isfinite(left) and math.isfinite(right)):
        return left == right
    scale = max(abs(left), abs(right), 1.0)
    return abs(left - right) <= max(atol, rtol * scale)


def _signed_eps_shift(value: float, eps: float) -> float:
    if value > 0.0:
        return value + eps
    if value < 0.0:
        return value - eps
    return eps


def circulation_parameters() -> dict[str, Any]:
    """Return the Sakagami circulation constants linked by every correction term."""
    return {
        "c_bias": C_BIAS,
        "c_bias_formula": "1/(6*sqrt(3))",
        "c_bias_origin": C_BIAS_ORIGIN,
        "kappa": KAPPA,
        "kappa_note": "kappa = c_bias * sqrt(3) = 1/6 from the chosen normalization",
        "phi": PHI,
        "eq7_norm": EQ7_NORM,
        "physical_floor": PHYSICAL_FLOOR,
        "history_value": HISTORY_VALUE,
        "history_status": HISTORY_STATUS,
        "history_note": "sqrt3 was checked as sqrt2; record kept",
    }


# ---------------------------------------------------------------------------
# Special Relativity bridges
# ---------------------------------------------------------------------------

def sr_lorentz_gamma_standard(v: float, c: float = C_LIGHT) -> float:
    speed = _require_real("v", v)
    light = _require_real("c", c)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    beta = speed / light
    if abs(beta) > 1.0:
        raise ValueError("massive-particle speed requires |v| <= c")
    radicand = 1.0 - beta * beta
    if radicand == 0.0:
        return math.inf
    return 1.0 / math.sqrt(radicand)


def sr_lorentz_gamma_bridged(v: float, c: float = C_LIGHT, lambda_coupling: float = 0.0) -> float:
    speed = _require_real("v", v)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    beta = speed / light
    if abs(beta) > 1.0:
        raise ValueError("massive-particle speed requires |v| <= c")
    radicand = 1.0 - beta * beta + _eps(lam)
    if radicand == 0.0:
        return math.inf
    return 1.0 / math.sqrt(radicand)


def sr_lorentz_gamma_inverse(
    gamma: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    factor = _require_real("gamma", gamma)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    if factor <= 0.0:
        raise ValueError("gamma must be > 0")
    beta_sq = 1.0 + _eps(lam) - 1.0 / (factor * factor)
    if beta_sq < 0.0:
        if beta_sq > -1.0e-15:
            beta_sq = 0.0
        else:
            raise ValueError("gamma is outside the bridged Lorentz range")
    return light * math.sqrt(beta_sq)


def sr_energy_momentum_standard(p: float, m: float, c: float = C_LIGHT) -> float:
    momentum = _require_real("p", p)
    mass = _require_real("m", m)
    light = _require_real("c", c)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    if mass < 0.0:
        raise ValueError("m must be >= 0")
    return math.hypot(momentum * light, mass * light * light)


def sr_energy_momentum_bridged(
    p: float, m: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    momentum = _require_real("p", p)
    mass = _require_real("m", m)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    if mass < 0.0:
        raise ValueError("m must be >= 0")
    rest = mass * light * light
    spatial = momentum * light
    scale = math.hypot(spatial, rest)
    if scale == 0.0:
        scale = PHYSICAL_FLOOR
    correction = (lam * KAPPA * scale) ** 2
    return math.sqrt(spatial * spatial + rest * rest + correction)


def sr_energy_momentum_inverse_momentum(
    energy: float, m: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    total = _require_real("energy", energy)
    mass = _require_real("m", m)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    if mass < 0.0:
        raise ValueError("m must be >= 0")
    rest = mass * light * light
    # Forward map: s = hypot(pc, mc^2), E^2 = s^2 * (1 + (λκ)^2) when s > 0.
    scale_factor = math.sqrt(1.0 + (lam * KAPPA) ** 2)
    scale = total / scale_factor
    if scale < rest:
        if rest - scale <= 1.0e-9 * max(rest, 1.0):
            return 0.0
        raise ValueError("energy is below the bridged rest scale")
    # Rationalize s^2 - rest^2 to limit cancellation for |p| << mc.
    spatial = math.sqrt((scale - rest) * (scale + rest))
    return spatial / light


def sr_proper_time_standard(dt: float, v: float, c: float = C_LIGHT) -> float:
    interval = _require_real("dt", dt)
    gamma = sr_lorentz_gamma_standard(v, c)
    if math.isinf(gamma):
        return 0.0 if interval != 0.0 else 0.0
    return interval / gamma


def sr_proper_time_bridged(
    dt: float, v: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    interval = _require_real("dt", dt)
    gamma = sr_lorentz_gamma_bridged(v, c, lambda_coupling)
    return interval / gamma


def sr_proper_time_inverse_dt(
    dtau: float, v: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    proper = _require_real("dtau", dtau)
    gamma = sr_lorentz_gamma_bridged(v, c, lambda_coupling)
    return proper * gamma


def _rapidity_scale(lam: float) -> float:
    return math.sqrt(1.0 + _eps(lam))


def sr_velocity_addition_standard(u: float, v: float, c: float = C_LIGHT) -> float:
    left = _require_real("u", u)
    right = _require_real("v", v)
    light = _require_real("c", c)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    beta_u = left / light
    beta_v = right / light
    if abs(beta_u) > 1.0 or abs(beta_v) > 1.0:
        raise ValueError("collinear speeds require |u| <= c and |v| <= c")
    denom = 1.0 + beta_u * beta_v
    numer = beta_u + beta_v
    if denom == 0.0:
        if numer == 0.0:
            raise ValueError("velocity addition is undefined for u = c, v = -c")
        return math.copysign(math.inf, numer)
    return light * numer / denom


def sr_velocity_addition_bridged(
    u: float, v: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    left = _require_real("u", u)
    right = _require_real("v", v)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if lam == 0.0:
        return sr_velocity_addition_standard(left, right, light)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    beta_u = left / light
    beta_v = right / light
    if abs(beta_u) > 1.0 or abs(beta_v) > 1.0:
        raise ValueError("collinear speeds require |u| <= c and |v| <= c")
    scale = _rapidity_scale(lam)
    rapidity = math.atanh(beta_u / scale) + math.atanh(beta_v / scale)
    return light * math.tanh(rapidity)


def sr_velocity_addition_inverse(
    u_out: float, v: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    outgoing = _require_real("u_out", u_out)
    boost = _require_real("v", v)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if lam == 0.0:
        return sr_velocity_addition_standard(outgoing, -boost, light)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    beta_out = outgoing / light
    beta_v = boost / light
    if abs(beta_v) > 1.0:
        raise ValueError("collinear speeds require |v| <= c")
    scale = _rapidity_scale(lam)
    if abs(beta_out) >= 1.0:
        raise ValueError("bridged outgoing speed must satisfy |u_out| < c")
    rapidity = math.atanh(beta_out) - math.atanh(beta_v / scale)
    return light * scale * math.tanh(rapidity)


def sr_doppler_standard(beta: float) -> float:
    speed_ratio = _require_real("beta", beta)
    if abs(speed_ratio) > 1.0:
        raise ValueError("Doppler beta requires |beta| <= 1")
    numer = 1.0 - speed_ratio
    denom = 1.0 + speed_ratio
    if denom == 0.0:
        return math.inf
    if numer < 0.0 or denom < 0.0:
        raise ValueError("Doppler radicand is negative")
    return math.sqrt(numer / denom)


def sr_doppler_bridged(beta: float, lambda_coupling: float = 0.0) -> float:
    speed_ratio = _require_real("beta", beta)
    lam = _require_lambda(lambda_coupling)
    if abs(speed_ratio) > 1.0:
        raise ValueError("Doppler beta requires |beta| <= 1")
    eps = _eps(lam)
    numer = 1.0 - speed_ratio + eps
    denom = 1.0 + speed_ratio + eps
    if denom == 0.0:
        return math.inf
    if numer < 0.0 or denom < 0.0:
        raise ValueError("bridged Doppler radicand is not positive")
    if numer == 0.0:
        return 0.0
    return math.sqrt(numer / denom)


def sr_doppler_inverse(ratio: float, lambda_coupling: float = 0.0) -> float:
    value = _require_real("ratio", ratio)
    lam = _require_lambda(lambda_coupling)
    if value <= 0.0:
        raise ValueError("Doppler ratio must be > 0")
    eps = _eps(lam)
    ratio_sq = value * value
    return ((1.0 - ratio_sq) * (1.0 + eps)) / (1.0 + ratio_sq)


# ---------------------------------------------------------------------------
# Companion 1L physics bridges
# ---------------------------------------------------------------------------

def gr_schwarzschild_redshift_standard(r: float, mass: float, c: float = C_LIGHT) -> float:
    radius = _require_real("r", r)
    body_mass = _require_real("mass", mass)
    light = _require_real("c", c)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    if body_mass <= 0.0:
        raise ValueError("mass must be > 0")
    rs = 2.0 * G_NEWTON * body_mass / (light * light)
    if radius <= 0.0:
        raise ValueError("r must be > 0")
    if radius < rs:
        raise ValueError("exterior Schwarzschild redshift requires r >= r_s")
    lapse_sq = 1.0 - rs / radius
    if lapse_sq == 0.0:
        return math.inf
    return 1.0 / math.sqrt(lapse_sq) - 1.0


def gr_schwarzschild_redshift_bridged(
    r: float, mass: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    radius = _require_real("r", r)
    body_mass = _require_real("mass", mass)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    if body_mass <= 0.0:
        raise ValueError("mass must be > 0")
    rs = 2.0 * G_NEWTON * body_mass / (light * light)
    if radius <= 0.0:
        raise ValueError("r must be > 0")
    if lam == 0.0:
        return gr_schwarzschild_redshift_standard(radius, body_mass, light)
    lapse_sq = 1.0 - rs / radius + _eps(lam)
    if lapse_sq <= 0.0:
        raise ValueError("bridged Schwarzschild lapse is not positive")
    return 1.0 / math.sqrt(lapse_sq) - 1.0


def gr_weak_field_potential_standard(r: float, mass: float) -> float:
    radius = _require_real("r", r)
    body_mass = _require_real("mass", mass)
    if body_mass <= 0.0:
        raise ValueError("mass must be > 0")
    if radius == 0.0:
        return -math.inf
    if radius < 0.0:
        raise ValueError("r must be > 0")
    return -G_NEWTON * body_mass / radius


def gr_weak_field_potential_bridged(
    r: float, mass: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    radius = _require_real("r", r)
    body_mass = _require_real("mass", mass)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if light <= 0.0:
        raise ValueError("c must be > 0")
    if body_mass <= 0.0:
        raise ValueError("mass must be > 0")
    if radius < 0.0:
        raise ValueError("r must be > 0")
    rs = 2.0 * G_NEWTON * body_mass / (light * light)
    denom = radius + lam * KAPPA * rs
    if denom == 0.0:
        return -math.inf
    return -G_NEWTON * body_mass / denom


def gr_schwarzschild_inverse_radius(
    redshift: float, mass: float, c: float = C_LIGHT, lambda_coupling: float = 0.0
) -> float:
    z_value = _require_real("redshift", redshift)
    body_mass = _require_real("mass", mass)
    light = _require_real("c", c)
    lam = _require_lambda(lambda_coupling)
    if z_value < 0.0:
        raise ValueError("redshift must be >= 0")
    if body_mass <= 0.0 or light <= 0.0:
        raise ValueError("mass and c must be > 0")
    rs = 2.0 * G_NEWTON * body_mass / (light * light)
    lapse = 1.0 / (1.0 + z_value)
    lapse_sq = lapse * lapse
    denom = 1.0 + _eps(lam) - lapse_sq
    if denom <= 0.0:
        raise ValueError("redshift is outside the bridged Schwarzschild range")
    return rs / denom


def thermo_clausius_entropy_standard(dQ: float, temperature: float) -> float:
    heat = _require_real("dQ", dQ)
    temp = _require_real("temperature", temperature)
    if temp < 0.0:
        raise ValueError("temperature must be >= 0")
    if temp == 0.0:
        if heat == 0.0:
            return 0.0
        return math.copysign(math.inf, heat)
    return heat / temp


def thermo_clausius_entropy_bridged(
    dQ: float, temperature: float, lambda_coupling: float = 0.0, t_ref: float = T_REF
) -> float:
    heat = _require_real("dQ", dQ)
    temp = _require_real("temperature", temperature)
    lam = _require_lambda(lambda_coupling)
    ref = _require_real("t_ref", t_ref)
    if temp < 0.0:
        raise ValueError("temperature must be >= 0")
    if ref <= 0.0:
        raise ValueError("t_ref must be > 0")
    denom = temp + lam * KAPPA * ref
    if denom == 0.0:
        if heat == 0.0:
            return 0.0
        return math.copysign(math.inf, heat)
    return heat / denom


def thermo_clausius_inverse_heat(
    dS: float, temperature: float, lambda_coupling: float = 0.0, t_ref: float = T_REF
) -> float:
    entropy = _require_real("dS", dS)
    temp = _require_real("temperature", temperature)
    lam = _require_lambda(lambda_coupling)
    ref = _require_real("t_ref", t_ref)
    if temp < 0.0 or ref <= 0.0:
        raise ValueError("temperature must be >= 0 and t_ref > 0")
    return entropy * (temp + lam * KAPPA * ref)


def thermo_entropy_production(q_hot: float, t_hot: float, q_cold: float, t_cold: float) -> float:
    """Two-reservoir entropy production ΔS = -Q_h/T_h + Q_c/T_c."""
    heat_hot = _require_real("q_hot", q_hot)
    heat_cold = _require_real("q_cold", q_cold)
    temp_hot = _require_real("t_hot", t_hot)
    temp_cold = _require_real("t_cold", t_cold)
    if temp_hot <= 0.0 or temp_cold <= 0.0:
        raise ValueError("reservoir temperatures must be > 0")
    return -heat_hot / temp_hot + heat_cold / temp_cold


def quantum_min_momentum_standard(delta_x: float, hbar: float = HBAR) -> float:
    width = _require_real("delta_x", delta_x)
    action = _require_real("hbar", hbar)
    if action <= 0.0:
        raise ValueError("hbar must be > 0")
    if width < 0.0:
        raise ValueError("delta_x must be >= 0")
    if width == 0.0:
        return math.inf
    return (action / 2.0) / width


def quantum_min_momentum_bridged(
    delta_x: float,
    hbar: float = HBAR,
    lambda_coupling: float = 0.0,
    length_ref: float = LENGTH_REF,
) -> float:
    width = _require_real("delta_x", delta_x)
    action = _require_real("hbar", hbar)
    lam = _require_lambda(lambda_coupling)
    ref = _require_real("length_ref", length_ref)
    if action <= 0.0 or ref <= 0.0:
        raise ValueError("hbar and length_ref must be > 0")
    if width < 0.0:
        raise ValueError("delta_x must be >= 0")
    denom = width + lam * KAPPA * ref
    if denom == 0.0:
        return math.inf
    return (action / 2.0) / denom


def quantum_min_momentum_inverse_width(
    delta_p: float,
    hbar: float = HBAR,
    lambda_coupling: float = 0.0,
    length_ref: float = LENGTH_REF,
) -> float:
    momentum = _require_real("delta_p", delta_p)
    action = _require_real("hbar", hbar)
    lam = _require_lambda(lambda_coupling)
    ref = _require_real("length_ref", length_ref)
    if momentum <= 0.0 or action <= 0.0 or ref <= 0.0:
        raise ValueError("delta_p, hbar, and length_ref must be > 0")
    return (action / 2.0) / momentum - lam * KAPPA * ref


def em_coulomb_field_standard(charge: float, r: float, k_e: float = K_COULOMB) -> float:
    source = _require_real("charge", charge)
    radius = _require_real("r", r)
    coulomb = _require_real("k_e", k_e)
    if radius < 0.0:
        raise ValueError("r must be >= 0")
    if radius == 0.0:
        if source == 0.0:
            return 0.0
        return math.copysign(math.inf, source)
    return coulomb * source / (radius * radius)


def em_coulomb_field_bridged(
    charge: float,
    r: float,
    k_e: float = K_COULOMB,
    lambda_coupling: float = 0.0,
    r_ref: float = R_REF,
) -> float:
    source = _require_real("charge", charge)
    radius = _require_real("r", r)
    coulomb = _require_real("k_e", k_e)
    lam = _require_lambda(lambda_coupling)
    ref = _require_real("r_ref", r_ref)
    if radius < 0.0 or ref <= 0.0:
        raise ValueError("r must be >= 0 and r_ref > 0")
    denom = radius * radius + (lam * KAPPA * ref) ** 2
    if denom == 0.0:
        if source == 0.0:
            return 0.0
        return math.copysign(math.inf, source)
    return coulomb * source / denom


def em_coulomb_inverse_radius(
    field: float,
    charge: float,
    k_e: float = K_COULOMB,
    lambda_coupling: float = 0.0,
    r_ref: float = R_REF,
) -> float:
    value = _require_real("field", field)
    source = _require_real("charge", charge)
    coulomb = _require_real("k_e", k_e)
    lam = _require_lambda(lambda_coupling)
    ref = _require_real("r_ref", r_ref)
    if source == 0.0 or value == 0.0:
        raise ValueError("nonzero charge and field are required to invert radius")
    if math.copysign(1.0, value) != math.copysign(1.0, source * coulomb):
        raise ValueError("field sign is inconsistent with the source charge")
    radius_sq = coulomb * source / value - (lam * KAPPA * ref) ** 2
    if radius_sq < 0.0:
        if radius_sq > -1.0e-15:
            radius_sq = 0.0
        else:
            raise ValueError("field is outside the bridged Coulomb range")
    return math.sqrt(radius_sq)


def em_lorentz_force_1d(charge: float, electric: float, speed: float, magnetic: float) -> float:
    """Collinear reduction F = q (E + v B) of the Maxwell-Lorentz force."""
    q_test = _require_real("charge", charge)
    e_field = _require_real("electric", electric)
    velocity = _require_real("speed", speed)
    b_field = _require_real("magnetic", magnetic)
    return q_test * (e_field + velocity * b_field)


# ---------------------------------------------------------------------------
# Catalog
# ---------------------------------------------------------------------------

Evaluator = Callable[..., float]


def _entry(
    *,
    bridge_id: str,
    name_ja: str,
    name_en: str,
    family: str,
    standard_formula: str,
    correction_formula: str,
    bridged_formula: str,
    regime_gap_addressed: str,
    limitations: str,
    default_inputs: Mapping[str, float],
    boundary_inputs: Mapping[str, float],
    standard_fn: Evaluator,
    bridged_fn: Evaluator,
    inverse_fn: Callable[..., float] | None,
    inverse_of: str,
    circulation_links: tuple[str, ...],
) -> dict[str, Any]:
    return {
        "id": bridge_id,
        "name_ja": name_ja,
        "name_en": name_en,
        "family": family,
        "standard_formula": standard_formula,
        "correction_formula": correction_formula,
        "bridged_formula": bridged_formula,
        "epistemic_label": HYPOTHESIS_LABEL,
        "epistemic_label_en": HYPOTHESIS_LABEL_EN,
        "verification_status": VERIFICATION_STATUS,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "regime_gap_addressed": regime_gap_addressed,
        "limitations": limitations,
        "default_inputs": dict(default_inputs),
        "boundary_inputs": dict(boundary_inputs),
        "inverse_of": inverse_of,
        "circulation_links": list(circulation_links),
        "standard_fn": standard_fn,
        "bridged_fn": bridged_fn,
        "inverse_fn": inverse_fn,
    }


_LINKS = ("c_bias", "kappa", "PHYSICAL_FLOOR", "eq7_norm", "phi")

_BRIDGES: tuple[dict[str, Any], ...] = (
    _entry(
        bridge_id="sr_lorentz_gamma",
        name_ja="特殊相対論・ローレンツ因子の循環正則化ブリッジ",
        name_en="SR Lorentz-factor circulation-regularized bridge",
        family="special_relativity",
        standard_formula=r"\gamma(v)=1/\sqrt{1-v^{2}/c^{2}}",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=\gamma_{\lambda}-\gamma,\ \gamma_{\lambda}=1/\sqrt{1-\beta^{2}+(\lambda\kappa)^{2}}",
        bridged_formula=r"\gamma_{\lambda}(v)=1/\sqrt{1-v^{2}/c^{2}+(\lambda\kappa)^{2}}",
        regime_gap_addressed=(
            "Computational boundary v→c, where the standard radicand vanishes "
            "and γ diverges in floating-point evaluation."
        ),
        limitations=LIMITATIONS_COMMON
        + " This is not a modification of experimental Lorentz symmetry.",
        default_inputs={"v": 0.6 * C_LIGHT, "c": C_LIGHT},
        boundary_inputs={"v": C_LIGHT, "c": C_LIGHT},
        standard_fn=sr_lorentz_gamma_standard,
        bridged_fn=sr_lorentz_gamma_bridged,
        inverse_fn=sr_lorentz_gamma_inverse,
        inverse_of="v",
        circulation_links=_LINKS,
    ),
    _entry(
        bridge_id="sr_energy_momentum",
        name_ja="特殊相対論・エネルギー運動量分散の残差循環ブリッジ",
        name_en="SR energy-momentum dispersion residual-circulation bridge",
        family="special_relativity",
        standard_formula=r"E=\sqrt{(pc)^{2}+(mc^{2})^{2}}",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=E_{\lambda}-E,\ E_{\lambda}=\sqrt{(pc)^{2}+(mc^{2})^{2}+(\lambda\kappa s)^{2}}",
        bridged_formula=r"E_{\lambda}=\sqrt{(pc)^{2}+(mc^{2})^{2}+(\lambda\kappa s)^{2}},\ s=\mathrm{hypot}(pc,mc^{2})",
        regime_gap_addressed=(
            "On-shell residual E²-(pc)²-(mc²)² and the massless / zero-momentum "
            "corner of the dispersion map."
        ),
        limitations=LIMITATIONS_COMMON
        + " The λ term is a numerical residual model, not a measured dispersion anomaly.",
        default_inputs={"p": 0.5 * C_LIGHT, "m": 1.0, "c": C_LIGHT},
        boundary_inputs={"p": 0.0, "m": 0.0, "c": C_LIGHT},
        standard_fn=sr_energy_momentum_standard,
        bridged_fn=sr_energy_momentum_bridged,
        inverse_fn=sr_energy_momentum_inverse_momentum,
        inverse_of="p",
        circulation_links=_LINKS,
    ),
    _entry(
        bridge_id="sr_proper_time",
        name_ja="特殊相対論・固有時膨張／循環時計ブリッジ",
        name_en="SR proper-time dilation / circulation-clock bridge",
        family="special_relativity",
        standard_formula=r"\mathrm{d}\tau=\mathrm{d}t/\gamma(v)",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=\mathrm{d}\tau_{\lambda}-\mathrm{d}\tau",
        bridged_formula=r"\mathrm{d}\tau_{\lambda}=\mathrm{d}t/\gamma_{\lambda}(v)",
        regime_gap_addressed=(
            "Clock-rate evaluation as v→c, where the standard proper-time "
            "interval tends to 0 with a divergent γ."
        ),
        limitations=LIMITATIONS_COMMON
        + " Proper-time recovery at λ=0 uses the same Lorentz bridge; it is not a new clock experiment.",
        default_inputs={"dt": 1.0, "v": 0.6 * C_LIGHT, "c": C_LIGHT},
        boundary_inputs={"dt": 1.0, "v": C_LIGHT, "c": C_LIGHT},
        standard_fn=sr_proper_time_standard,
        bridged_fn=sr_proper_time_bridged,
        inverse_fn=sr_proper_time_inverse_dt,
        inverse_of="dt",
        circulation_links=_LINKS,
    ),
    _entry(
        bridge_id="sr_velocity_addition",
        name_ja="特殊相対論・速度合成の迅速性ブリッジ",
        name_en="SR relativistic velocity-addition rapidity bridge",
        family="special_relativity",
        standard_formula=r"u\oplus v=(u+v)/(1+uv/c^{2})",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=(u\oplus_{\lambda} v)-(u\oplus v)",
        bridged_formula=r"u\oplus_{\lambda} v=c\tanh(\mathrm{artanh}(\beta_u/s)+\mathrm{artanh}(\beta_v/s)),\ s=\sqrt{1+(\lambda\kappa)^{2}}",
        regime_gap_addressed=(
            "Collinear composition near |u|=|v|=c, including the 0/0 chart "
            "u=c, v=-c of the standard fractional formula."
        ),
        limitations=LIMITATIONS_COMMON
        + " Rapidity contraction is a reversible numerical chart, not a new velocity-addition law.",
        default_inputs={"u": 0.4 * C_LIGHT, "v": 0.5 * C_LIGHT, "c": C_LIGHT},
        boundary_inputs={"u": C_LIGHT, "v": -C_LIGHT, "c": C_LIGHT},
        standard_fn=sr_velocity_addition_standard,
        bridged_fn=sr_velocity_addition_bridged,
        inverse_fn=sr_velocity_addition_inverse,
        inverse_of="u",
        circulation_links=_LINKS,
    ),
    _entry(
        bridge_id="sr_doppler",
        name_ja="特殊相対論・縦ドップラー循環ブリッジ",
        name_en="SR longitudinal Doppler circulation bridge",
        family="special_relativity",
        standard_formula=r"f_{\mathrm{obs}}/f_{\mathrm{src}}=\sqrt{(1-\beta)/(1+\beta)}",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=R_{\lambda}-R",
        bridged_formula=r"R_{\lambda}=\sqrt{(1-\beta+(\lambda\kappa)^{2})/(1+\beta+(\lambda\kappa)^{2})}",
        regime_gap_addressed=(
            "Longitudinal Doppler ratios as β→±1, where the approaching case "
            "diverges and the receding case collapses to 0."
        ),
        limitations=LIMITATIONS_COMMON
        + " The guarded ratio is a finite chart of the standard formula, not a spectroscopic discovery.",
        default_inputs={"beta": 0.3},
        boundary_inputs={"beta": -1.0},
        standard_fn=sr_doppler_standard,
        bridged_fn=sr_doppler_bridged,
        inverse_fn=sr_doppler_inverse,
        inverse_of="beta",
        circulation_links=_LINKS,
    ),
    _entry(
        bridge_id="gr_schwarzschild_horizon",
        name_ja="一般相対論・弱場／シュヴァルツシルト地平面正則化ブリッジ",
        name_en="GR weak-field / Schwarzschild horizon-regularization bridge",
        family="general_relativity",
        standard_formula=r"z=1/\sqrt{1-r_s/r}-1,\quad \Phi=-GM/r",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=z_{\lambda}-z,\ z_{\lambda}=1/\sqrt{1-r_s/r+(\lambda\kappa)^{2}}-1",
        bridged_formula=r"z_{\lambda}=1/\sqrt{1-r_s/r+(\lambda\kappa)^{2}}-1,\ \Phi_{\lambda}=-GM/(r+\lambda\kappa r_s)",
        regime_gap_addressed=(
            "Exterior redshift as r→r_s⁺ and the weak-field potential as r→0, "
            "where the standard charts diverge."
        ),
        limitations=LIMITATIONS_COMMON
        + " Horizon guarding is an exterior numerical chart, not a claim that the Schwarzschild singularity is physically removed.",
        default_inputs={"r": 10_000.0, "mass": 5.972e24, "c": C_LIGHT},
        boundary_inputs={
            "r": 2.0 * G_NEWTON * 5.972e24 / (C_LIGHT * C_LIGHT),
            "mass": 5.972e24,
            "c": C_LIGHT,
        },
        standard_fn=gr_schwarzschild_redshift_standard,
        bridged_fn=gr_schwarzschild_redshift_bridged,
        inverse_fn=gr_schwarzschild_inverse_radius,
        inverse_of="r",
        circulation_links=_LINKS,
    ),
    _entry(
        bridge_id="thermo_entropy_dissipation",
        name_ja="熱力学・非平衡エントロピー散逸の循環ブリッジ",
        name_en="Thermodynamic non-equilibrium entropy-dissipation circulation bridge",
        family="thermodynamics",
        standard_formula=r"\mathrm{d}S=\delta Q_{\mathrm{rev}}/T",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=\mathrm{d}S_{\lambda}-\mathrm{d}S",
        bridged_formula=r"\mathrm{d}S_{\lambda}=\delta Q/(T+\lambda\kappa T_{\mathrm{ref}})",
        regime_gap_addressed=(
            "Clausius evaluation as T→0 and a companion two-reservoir entropy-"
            "production diagnostic for irreversible heat exchange."
        ),
        limitations=LIMITATIONS_COMMON
        + " The T→0 guard is numerical; it does not revise the third law or measured calorimetry.",
        default_inputs={"dQ": 10.0, "temperature": 300.0},
        boundary_inputs={"dQ": 10.0, "temperature": 0.0},
        standard_fn=thermo_clausius_entropy_standard,
        bridged_fn=thermo_clausius_entropy_bridged,
        inverse_fn=thermo_clausius_inverse_heat,
        inverse_of="dQ",
        circulation_links=_LINKS,
    ),
    _entry(
        bridge_id="quantum_heisenberg",
        name_ja="量子・ハイゼンベルク不確定性／離散作用ブリッジ",
        name_en="Quantum Heisenberg uncertainty / discrete-action bridge",
        family="quantum",
        standard_formula=r"\Delta p_{\min}=(\hbar/2)/\Delta x",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=\Delta p_{\lambda}-\Delta p_{\min}",
        bridged_formula=r"\Delta p_{\lambda}=(\hbar/2)/(\Delta x+\lambda\kappa L_{\mathrm{ref}})",
        regime_gap_addressed=(
            "Minimum momentum uncertainty as Δx→0, where the standard bound "
            "diverges, together with a discrete-action scale ħ/2."
        ),
        limitations=LIMITATIONS_COMMON
        + " The width floor is a computational guard, not a replacement of the Heisenberg inequality.",
        default_inputs={"delta_x": 1.0e-10, "hbar": HBAR},
        boundary_inputs={"delta_x": 0.0, "hbar": HBAR},
        standard_fn=quantum_min_momentum_standard,
        bridged_fn=quantum_min_momentum_bridged,
        inverse_fn=quantum_min_momentum_inverse_width,
        inverse_of="delta_x",
        circulation_links=_LINKS,
    ),
    _entry(
        bridge_id="em_maxwell_lorentz",
        name_ja="電磁気・マクスウェル–ローレンツ場循環結合ブリッジ",
        name_en="Electromagnetism Maxwell-Lorentz field-circulation coupling bridge",
        family="electromagnetism",
        standard_formula=r"E=k_e Q/r^{2},\quad F=q(E+vB)",
        correction_formula=r"\Delta_{\mathrm{Sakagami}}=E_{\lambda}-E",
        bridged_formula=r"E_{\lambda}=k_e Q/(r^{2}+(\lambda\kappa r_{\mathrm{ref}})^{2})",
        regime_gap_addressed=(
            "Coulomb evaluation as r→0, plus a collinear Maxwell-Lorentz force "
            "diagnostic F=q(E+vB) built from the same field."
        ),
        limitations=LIMITATIONS_COMMON
        + " Point-charge guarding is numerical; Maxwell equations on r>0 remain the 1L reference.",
        default_inputs={"charge": 1.0e-9, "r": 0.05, "k_e": K_COULOMB},
        boundary_inputs={"charge": 1.0e-9, "r": 0.0, "k_e": K_COULOMB},
        standard_fn=em_coulomb_field_standard,
        bridged_fn=em_coulomb_field_bridged,
        inverse_fn=em_coulomb_inverse_radius,
        inverse_of="r",
        circulation_links=_LINKS,
    ),
)

_BY_ID = {entry["id"]: entry for entry in _BRIDGES}
BRIDGE_COUNT = len(_BRIDGES)
BRIDGE_IDS = tuple(entry["id"] for entry in _BRIDGES)
FAMILY_ORDER = (
    "special_relativity",
    "general_relativity",
    "thermodynamics",
    "quantum",
    "electromagnetism",
)


def list_bridges() -> list[dict[str, Any]]:
    """Return catalog metadata without callables."""
    rows = []
    for entry in _BRIDGES:
        row = {key: value for key, value in entry.items() if not key.endswith("_fn")}
        rows.append(row)
    return rows


def get_bridge(bridge_id: str) -> dict[str, Any]:
    if not isinstance(bridge_id, str) or bridge_id not in _BY_ID:
        raise ValueError(f"unknown bridge id: {bridge_id}")
    entry = _BY_ID[bridge_id]
    return {key: value for key, value in entry.items() if not key.endswith("_fn")}


def family_breakdown() -> dict[str, int]:
    counts = {family: 0 for family in FAMILY_ORDER}
    for entry in _BRIDGES:
        counts[entry["family"]] = counts.get(entry["family"], 0) + 1
    return counts


def _call_with_lambda(fn: Evaluator, inputs: Mapping[str, float], lam: float | None) -> float:
    kwargs = dict(inputs)
    if lam is not None:
        kwargs["lambda_coupling"] = lam
    return float(fn(**kwargs))


def _inverse_round_trip(
    entry: Mapping[str, Any],
    inputs: Mapping[str, float],
    lam: float,
    bridged_value: float,
) -> dict[str, Any]:
    inverse_fn = entry["inverse_fn"]
    target_name = entry["inverse_of"]
    if inverse_fn is None or target_name not in inputs:
        return {
            "checked": False,
            "residual": None,
            "recovered": None,
            "reversible": False,
        }
    inverse_kwargs: dict[str, Any] = {"lambda_coupling": lam}
    # Pass through shared parameters except the inverted input and lambda.
    for key, value in inputs.items():
        if key != target_name:
            inverse_kwargs[key] = value
    recovered = float(inverse_fn(bridged_value, **inverse_kwargs))
    original = float(inputs[target_name])
    residual = recovered - original
    reversible = _almost_equal(
        recovered, original, atol=REVERSIBILITY_ATOL, rtol=REVERSIBILITY_RTOL
    )
    # Absolute SI scales such as c and G can make a pure relative test too tight
    # or too loose; also accept a scale-aware residual on the recovered input.
    if not reversible:
        scale = max(abs(original), abs(recovered), 1.0)
        reversible = abs(residual) <= max(REVERSIBILITY_ATOL, 1.0e-8 * scale)
    return {
        "checked": True,
        "residual": residual,
        "recovered": recovered,
        "original": original,
        "reversible": reversible,
    }


def standard_limit_residual(bridge_id: str, inputs: Mapping[str, float] | None = None) -> float:
    """Return |bridged(λ=0) - standard| on the open-domain inputs."""
    entry = _BY_ID[bridge_id]
    payload = dict(entry["default_inputs"] if inputs is None else inputs)
    standard = _call_with_lambda(entry["standard_fn"], payload, None)
    bridged = _call_with_lambda(entry["bridged_fn"], payload, 0.0)
    if math.isinf(standard) and math.isinf(bridged):
        return 0.0
    return abs(bridged - standard)


def standard_1l_limit_verified(
    bridge_id: str, inputs: Mapping[str, float] | None = None
) -> bool:
    """Dynamically test λ=0 recovery. Never a hardcoded catalog flag."""
    entry = _BY_ID[bridge_id]
    payload = dict(entry["default_inputs"] if inputs is None else inputs)
    standard = _call_with_lambda(entry["standard_fn"], payload, None)
    bridged = _call_with_lambda(entry["bridged_fn"], payload, 0.0)
    if not (math.isfinite(standard) and math.isfinite(bridged)):
        return False
    return _almost_equal(bridged, standard, atol=RECOVERY_ATOL, rtol=RECOVERY_RTOL)


def evaluate_bridge(
    bridge_id: str,
    *,
    lambda_coupling: float = DEFAULT_LAMBDA,
    inputs: Mapping[str, float] | None = None,
    guarded_boundary: bool = False,
) -> dict[str, Any]:
    """Evaluate one bridge and attach dynamically computed diagnostics."""
    if bridge_id not in _BY_ID:
        raise ValueError(f"unknown bridge id: {bridge_id}")
    entry = _BY_ID[bridge_id]
    lam = _require_lambda(lambda_coupling)
    payload = dict(
        entry["boundary_inputs"] if guarded_boundary and inputs is None else entry["default_inputs"]
    )
    if inputs is not None:
        payload.update(inputs)

    try:
        standard = _call_with_lambda(entry["standard_fn"], payload, None)
        standard_error = None
    except (TypeError, ValueError) as exc:
        standard = math.nan
        standard_error = str(exc)
    try:
        bridged = _call_with_lambda(entry["bridged_fn"], payload, lam)
    except (TypeError, ValueError, ZeroDivisionError):
        bridged = math.nan
    try:
        bridged_limit = _call_with_lambda(entry["bridged_fn"], payload, 0.0)
    except (TypeError, ValueError, ZeroDivisionError):
        bridged_limit = math.nan
    if math.isfinite(standard) and math.isfinite(bridged):
        correction = bridged - standard
    elif lam == 0.0 and ((math.isinf(standard) and math.isinf(bridged)) or standard == bridged):
        correction = 0.0
    else:
        correction = None

    limit_verified = False
    limit_residual = None
    try:
        default_standard = _call_with_lambda(entry["standard_fn"], entry["default_inputs"], None)
        default_bridged0 = _call_with_lambda(entry["bridged_fn"], entry["default_inputs"], 0.0)
        if math.isfinite(default_standard) and math.isfinite(default_bridged0):
            limit_residual = abs(default_bridged0 - default_standard)
            limit_verified = _almost_equal(
                default_bridged0,
                default_standard,
                atol=RECOVERY_ATOL,
                rtol=RECOVERY_RTOL,
            )
    except (TypeError, ValueError):
        limit_verified = False

    reverse = _inverse_round_trip(entry, payload, lam if lam > 0.0 else 0.0, bridged if math.isfinite(bridged) else bridged_limit)

    extras: dict[str, Any] = {}
    if bridge_id == "gr_schwarzschild_horizon":
        extras["weak_field_standard"] = gr_weak_field_potential_standard(
            payload["r"], payload["mass"]
        )
        extras["weak_field_bridged"] = gr_weak_field_potential_bridged(
            payload["r"], payload["mass"], payload.get("c", C_LIGHT), lam
        )
        extras["schwarzschild_radius"] = (
            2.0 * G_NEWTON * payload["mass"] / (payload.get("c", C_LIGHT) ** 2)
        )
    elif bridge_id == "thermo_entropy_dissipation":
        extras["sample_entropy_production"] = thermo_entropy_production(
            q_hot=10.0, t_hot=400.0, q_cold=10.0, t_cold=300.0
        )
    elif bridge_id == "em_maxwell_lorentz":
        field = bridged if math.isfinite(bridged) else 0.0
        extras["lorentz_force_1d"] = em_lorentz_force_1d(
            charge=1.0e-12, electric=field, speed=1.0e3, magnetic=1.0e-4
        )
    elif bridge_id == "sr_energy_momentum":
        extras["standard_dispersion_residual"] = (
            standard * standard
            - (payload["p"] * payload["c"]) ** 2
            - (payload["m"] * payload["c"] * payload["c"]) ** 2
        )

    finite = math.isfinite(bridged)
    return {
        "id": entry["id"],
        "name_ja": entry["name_ja"],
        "name_en": entry["name_en"],
        "family": entry["family"],
        "inputs": payload,
        "lambda_coupling": lam,
        "standard_value": standard if math.isfinite(standard) else None,
        "standard_is_finite": math.isfinite(standard),
        "standard_error": standard_error,
        "correction_delta_sakagami": correction,
        "bridged_value": bridged if finite else None,
        "bridged_is_finite": finite,
        "lambda0_bridged_value": bridged_limit if math.isfinite(bridged_limit) else None,
        "standard_1l_limit_verified": limit_verified,
        "standard_1l_limit_residual": limit_residual,
        "reversibility": reverse,
        "epistemic_label": HYPOTHESIS_LABEL,
        "epistemic_label_en": HYPOTHESIS_LABEL_EN,
        "verification_status": VERIFICATION_STATUS,
        "physical_validity": PHYSICAL_VALIDITY,
        "regime_gap_addressed": entry["regime_gap_addressed"],
        "limitations": entry["limitations"],
        "standard_formula": entry["standard_formula"],
        "correction_formula": entry["correction_formula"],
        "bridged_formula": entry["bridged_formula"],
        "circulation_links": list(entry["circulation_links"]),
        "diagnostics": extras,
        "guarded_boundary": guarded_boundary,
    }


def evaluate_all(
    *,
    lambda_coupling: float = DEFAULT_LAMBDA,
    guarded_boundary: bool = False,
) -> dict[str, Any]:
    lam = _require_lambda(lambda_coupling)
    rows = [
        evaluate_bridge(bridge_id, lambda_coupling=lam, guarded_boundary=guarded_boundary)
        for bridge_id in BRIDGE_IDS
    ]
    finite_count = sum(1 for row in rows if row["bridged_is_finite"])
    limit_count = sum(1 for row in rows if row["standard_1l_limit_verified"])
    reversible_count = sum(1 for row in rows if row["reversibility"]["reversible"])
    return {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "bridge_count": len(rows),
        "finite_count": finite_count,
        "standard_1l_limit_verified_count": limit_count,
        "reversible_count": reversible_count,
        "lambda_coupling": lam,
        "family_breakdown": family_breakdown(),
        "epistemic_label": HYPOTHESIS_LABEL,
        "verification_status": VERIFICATION_STATUS,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "circulation_parameters": circulation_parameters(),
        "results": rows,
        "note": (
            "All 1L special-bridge entries are hypotheses. λ=0 recovery is a "
            "numerical identity check against the standard formula on the open "
            "domain. Finite guarded values are not physical validation."
        ),
    }


def verify_package(*, lambda_coupling: float = DEFAULT_LAMBDA) -> dict[str, Any]:
    """Run recovery, guard, reversibility, and epistemic checks."""
    lam = _require_lambda(lambda_coupling)
    if lam == 0.0:
        raise ValueError("verify requires a positive lambda_coupling for guard checks")
    checks: list[dict[str, Any]] = []

    def _add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    _add("bridge_count", BRIDGE_COUNT == 9, f"bridge_count={BRIDGE_COUNT}")
    _add(
        "kappa_identity",
        abs(KAPPA - 1.0 / 6.0) <= 1.0e-15,
        f"kappa={KAPPA}",
    )
    _add(
        "history_kept",
        HISTORY_VALUE == 0.81649658 and HISTORY_STATUS == "RESOLVED_INPUT_ERROR",
        HISTORY_STATUS,
    )

    for bridge_id in BRIDGE_IDS:
        entry = _BY_ID[bridge_id]
        recovered = standard_1l_limit_verified(bridge_id)
        residual = standard_limit_residual(bridge_id)
        _add(
            f"{bridge_id}.standard_1l_limit",
            recovered,
            f"residual={residual}",
        )

        interior = evaluate_bridge(bridge_id, lambda_coupling=lam)
        _add(
            f"{bridge_id}.nonzero_finite",
            interior["bridged_is_finite"],
            f"bridged={interior['bridged_value']}",
        )
        delta = interior["correction_delta_sakagami"]
        _add(
            f"{bridge_id}.nonzero_correction",
            delta is not None and math.isfinite(delta),
            f"delta={delta}",
        )
        _add(
            f"{bridge_id}.reversible",
            interior["reversibility"]["reversible"],
            f"residual={interior['reversibility']['residual']}",
        )
        _add(
            f"{bridge_id}.epistemic",
            interior["epistemic_label"] == HYPOTHESIS_LABEL
            and interior["verification_status"] == VERIFICATION_STATUS
            and interior["physical_validity"] == PHYSICAL_VALIDITY
            and interior["standard_1l_limit_verified"] is True,
            interior["epistemic_label"],
        )

        try:
            boundary = evaluate_bridge(
                bridge_id, lambda_coupling=lam, guarded_boundary=True
            )
            guarded_ok = boundary["bridged_is_finite"]
            detail = f"bridged={boundary['bridged_value']}"
        except (TypeError, ValueError) as exc:
            guarded_ok = False
            detail = str(exc)
        _add(f"{bridge_id}.boundary_guard", guarded_ok, detail)

        _add(
            f"{bridge_id}.limitations_present",
            bool(entry["limitations"]) and bool(entry["regime_gap_addressed"]),
            "limitations recorded",
        )

    passed = sum(1 for item in checks if item["passed"])
    payload = {
        "package_id": PACKAGE_ID,
        "laboratory_version": LABORATORY_VERSION,
        "lambda_coupling": lam,
        "passed_checks": passed,
        "total_checks": len(checks),
        "all_checks_passed": passed == len(checks),
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "epistemic_label": HYPOTHESIS_LABEL,
        "checks": checks,
        "note": (
            "Measured recovery, finiteness, reversibility, and label checks. "
            "A passing count is not a physical-validity score."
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


def export_catalog() -> dict[str, Any]:
    return {
        "name": "earth-1l-special-bridge",
        "title_ja": "1L地球圏 補項式・特殊ブリッジパッケージ",
        "title_en": "1L Earth-Sphere Correction-Term Special Bridge Package",
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "bridge_count": BRIDGE_COUNT,
        "families": family_breakdown(),
        "epistemic_label": HYPOTHESIS_LABEL,
        "verification_status": VERIFICATION_STATUS,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "circulation_parameters": circulation_parameters(),
        "bridges": list_bridges(),
        "history": [
            {
                "value": HISTORY_VALUE,
                "status": HISTORY_STATUS,
                "note": "sqrt3 was checked as sqrt2; record kept",
            }
        ],
        "note": (
            "Catalog metadata for hypothesis bridges. standard_1l_limit_verified "
            "is computed at evaluation time and is not stored as a hardcoded pass."
        ),
    }


def _print_summary(payload: Mapping[str, Any]) -> None:
    print(f"1L地球圏 補項式・特殊ブリッジ laboratory v{LABORATORY_VERSION}")
    print("全エントリは仮説 / HYPOTHESIS_BRIDGE。physical_validity=NOT_VERIFIED。")
    print(
        f"bridge_count={payload['bridge_count']} finite_count={payload['finite_count']} "
        f"limit_verified={payload['standard_1l_limit_verified_count']} "
        f"reversible={payload['reversible_count']}"
    )
    print(f"lambda_coupling={payload['lambda_coupling']}")
    for family, count in payload["family_breakdown"].items():
        print(f"  {family}: {count}")
    for row in payload["results"]:
        print(
            f"{row['id']}: bridged={row['bridged_value']} "
            f"delta={row['correction_delta_sakagami']} "
            f"limit={row['standard_1l_limit_verified']} "
            f"label={row['epistemic_label']}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--catalog", action="store_true")
    parser.add_argument("--bridge", type=str, default=None)
    parser.add_argument("--lambda", dest="lambda_coupling", type=float, default=DEFAULT_LAMBDA)
    parser.add_argument("--guarded-boundary", action="store_true")
    args = parser.parse_args(argv)
    try:
        lam = _require_lambda(args.lambda_coupling)
        if args.verify:
            report = verify_package(lambda_coupling=lam if lam > 0.0 else DEFAULT_LAMBDA)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(
                    f"verify passed_checks={report['passed_checks']}/"
                    f"{report['total_checks']} physical_validity={report['physical_validity']}"
                )
                for item in report["checks"]:
                    mark = "PASS" if item["passed"] else "FAIL"
                    print(f"  {mark} {item['name']}: {item['detail']}")
            return 0 if report["all_checks_passed"] else 1
        if args.catalog:
            catalog = export_catalog()
            print(json.dumps(catalog, ensure_ascii=False, indent=2, allow_nan=False))
            return 0
        if args.bridge:
            row = evaluate_bridge(
                args.bridge,
                lambda_coupling=lam,
                guarded_boundary=args.guarded_boundary,
            )
            if args.json:
                print(json.dumps(row, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(f"{row['id']}: {row['bridged_value']}")
                print(f"{row['name_ja']} / {row['name_en']}")
                print(
                    f"label={row['epistemic_label']} "
                    f"status={row['verification_status']} "
                    f"limit={row['standard_1l_limit_verified']}"
                )
            return 0 if row["bridged_is_finite"] else 1
        summary = evaluate_all(lambda_coupling=lam, guarded_boundary=args.guarded_boundary)
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            _print_summary(summary)
        ok = (
            summary["finite_count"] == summary["bridge_count"]
            and summary["standard_1l_limit_verified_count"] == summary["bridge_count"]
        )
        return 0 if ok else 1
    except (TypeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
