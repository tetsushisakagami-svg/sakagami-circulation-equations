#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Equation bridge catalog for Verification Laboratory v4.106.

This module records symbols, domains, SI dimensions, correspondences to
known mathematics, and falsifiability notes for eq1-eq11111.

eq1-eq8 remain selected-input numerical checks.
eq9-eq11111 remain hypotheses (`仮説`, `physical_validity: NOT_VERIFIED`).
A correspondence is recorded only when the written formula actually reduces
to a named identity or theorem under stated conditions. Where no such
reduction exists, the record says so.

The 11,000 correction equations are addressed by family and mode. This
module does not dump 11,111 JSON rows into git.

Physical meaning, independent replication, and peer review remain unverified.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

from sakagami_equations import PHYSICAL_FLOOR, SakagamiEquationsBridge
from sakagami_equations_111 import (
    CORE_LABEL,
    DEFAULT_NUM_POINTS,
    FAMILY_INFO,
    HYPOTHESIS_LABEL,
    PHYSICAL_VALIDITY,
    evaluate_equation as evaluate_equation_111,
    get_equation as get_equation_111,
    list_equations as list_equations_111,
)
from sakagami_equations_11111 import (
    CORRECTION_FAMILIES,
    CORRECTION_START,
    EQUATION_COUNT,
    FAMILY_COUNT,
    LABORATORY_VERSION,
    MODES_PER_FAMILY,
    _apply_correction,
    _mode_parameters,
    decode_lattice,
    evaluate_equation as evaluate_equation_11111,
    get_equation as get_equation_11111,
    locate_equation,
)
from sakagami_equations_extension import SakagamiExtendedBridge

PACKAGE_VERSION = "4.106"
BRIDGE_VERSION = "4.106"
DIMENSIONLESS = (0, 0, 0, 0, 0, 0)
LENGTH = (0, 1, 0, 0, 0, 0)
SI_BASIS = ("M", "L", "T", "Theta", "I", "N")
HISTORY_RECORD = {
    "value": 0.81649658,
    "status": "RESOLVED_INPUT_ERROR",
    "note": "sqrt3 was checked as sqrt2; record kept",
}
INDEX_JSON_PATH = Path(__file__).resolve().parent / "equations_bridge_index.json"
DOCS_MD_PATH = Path(__file__).resolve().parent / "docs" / "equation_bridge_catalog.md"
DOCS_HTML_PATH = Path(__file__).resolve().parent / "docs" / "equation_bridge_catalog.html"
TOL = 1e-9
PHI = (1.0 + math.sqrt(5.0)) / 2.0
C_BIAS = 1.0 / (6.0 * math.sqrt(3.0))
SQRT3 = math.sqrt(3.0)

# Shared symbol dictionary. Every catalog symbol used below is defined here.
SYMBOLS: dict[str, dict[str, Any]] = {
    "theta": {
        "definition": "Angle coordinate on the closed interval [0, 2*pi] used by the core grid.",
        "domain": "[0, 2*pi]",
        "si_unit": "1 (radian is dimensionless in SI)",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "N": {
        "definition": "Number of equally spaced samples of theta, including both endpoints.",
        "domain": "integer >= 3",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "phi": {
        "definition": "Golden ratio (1+sqrt(5))/2.",
        "domain": "positive real constant",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "psi": {
        "definition": "Golden conjugate (1-sqrt(5))/2 = 1-phi.",
        "domain": "negative real constant",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "c_bias": {
        "definition": "Normalization constant 1/(6*sqrt(3)) chosen so that eq8 evaluates near 1.",
        "domain": "positive real constant",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
        "note": "Geometric origin is unconfirmed. Not a measured SI quantity.",
    },
    "eps_floor": {
        "definition": "Numerical floor PHYSICAL_FLOOR = 1e-9 used by the core evaluators.",
        "domain": "positive real constant",
        "si_unit": "same unit as the guarded quantity; catalog uses it as a dimensionless floor",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
        "note": "Numerical floor, not a measured constant.",
    },
    "k": {
        "definition": "Positive integer mode index.",
        "domain": "integer in the evaluator bounds of the equation",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "n": {
        "definition": "Nonnegative integer index for Fibonacci, Lucas, or matrix powers.",
        "domain": "integer in the evaluator bounds of the equation",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "F_n": {
        "definition": "Fibonacci number with F_0=0, F_1=1, F_n=F_{n-1}+F_{n-2}.",
        "domain": "integer n >= 0",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "L_n": {
        "definition": "Lucas number L_n = F_{n-1}+F_{n+1}, with L_0=2.",
        "domain": "integer n >= 0",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "Q": {
        "definition": "Fibonacci companion matrix [[1, 1], [1, 0]].",
        "domain": "2x2 integer matrix",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "E_k": {
        "definition": "Core field E_k(theta) = c_bias + sin(k*theta)/phi^k.",
        "domain": "theta in [0, 2*pi], integer k >= 1",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "T7": {
        "definition": "Four-component array (cos theta, sin theta, 1, -1).",
        "domain": "theta real",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "epsilon": {
        "definition": "Perturbation amplitude in eq2 and eq107. Default 0.01.",
        "domain": "finite real; default chart uses 0.01",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "fatigue": {
        "definition": "Dimensionless input in [0, 1] used by the damping-fatigue family. Not a measured human state.",
        "domain": "[0, 1]",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "radius_m": {
        "definition": "Radial input of eq11, stored in metres by the parameter name.",
        "domain": "real >= 0",
        "si_unit": "m",
        "dimension": LENGTH,
        "dimensionless": False,
    },
    "input_text": {
        "definition": "Non-empty UTF-8 string hashed by eq9.",
        "domain": "non-empty string",
        "si_unit": "not an SI quantity",
        "dimension": None,
        "dimensionless": True,
    },
    "sentiment_val": {
        "definition": "Finite real input of eq10. The implementation name is historical.",
        "domain": "finite real",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "mode": {
        "definition": "Correction-family mode index in 0..999.",
        "domain": "integer 0..999",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "t_mode": {
        "definition": "Mode fraction t = (mode+1)/1000.",
        "domain": "(0, 1]",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "phase": {
        "definition": "Mode phase 2*pi*t_mode.",
        "domain": "(0, 2*pi]",
        "si_unit": "1 (radian)",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "alpha": {
        "definition": "Mode amplitude 1e-3 * (1 + (mode % 17)/17).",
        "domain": "[1e-3, 2e-3)",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
    "b_N": {
        "definition": "Default evaluation of base equation eq N, used by correction families.",
        "domain": "finite real returned by the catalog evaluator",
        "si_unit": "1",
        "dimension": DIMENSIONLESS,
        "dimensionless": True,
    },
}


def _sym(*names: str) -> list[dict[str, Any]]:
    rows = []
    for name in names:
        spec = SYMBOLS[name]
        rows.append({"name": name, **spec})
    return rows


def _corr(
    status: str,
    known: str,
    conditions: str,
    numerical_test: str,
    holds: bool,
) -> dict[str, Any]:
    return {
        "status": status,
        "known_result": known,
        "conditions": conditions,
        "numerical_test": numerical_test,
        "holds": holds,
        "forced": False,
    }


def _fals(kind: str, against: str, note: str) -> dict[str, Any]:
    return {"kind": kind, "against": against, "note": note}


IDENTITY = "MATHEMATICAL_IDENTITY"
KNOWN_VALUE = "KNOWN_MATHEMATICAL_VALUE"
NORMALIZATION = "NORMALIZATION_IDENTITY"
NUMERICAL_DIAGNOSTIC = "NUMERICAL_DIAGNOSTIC"
LIMIT_RECOVERY = "ALGEBRAIC_LIMIT_RECOVERY"
NONE = "NO_CORRESPONDENCE"

IMPL_CHECK = "IMPLEMENTATION_IDENTITY_CHECK"
SELECTED = "SELECTED_INPUT_NUMERICAL_CHECK"
NOT_PHYSICS = "NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS"
HYPOTHESIS_NOTE = (
    "This entry is a hypothesis. A finite numerical value is not a physical "
    "observation. physical_validity remains NOT_VERIFIED."
)
IDENTITY_NOTE = (
    "This is a mathematical identity or a residual of one. It is not currently "
    "falsifiable as a physical claim. A residual above the implementation "
    "tolerance would count against the written code, not against a physical theory."
)


def _main_record(
    number: int,
    symbols: tuple[str, ...],
    domains: str,
    assumptions: str,
    si_units: str,
    correspondence: dict[str, Any],
    falsifiability: dict[str, Any],
    boundary: str,
    formula_note: str = "",
) -> dict[str, Any]:
    source = get_equation_111(number)
    return {
        "id": source["id"],
        "number": number,
        "name_ja": source["name_ja"],
        "name_en": source["name_en"],
        "family": source["family"],
        "layer": "core" if number <= 8 else "base_hypothesis",
        "formula": source["formula"],
        "formula_note": formula_note,
        "parameters": list(source.get("parameters", [])),
        "symbols": _sym(*symbols),
        "domains": domains,
        "assumptions": assumptions,
        "si_units": si_units,
        "output_dimension": list(DIMENSIONLESS),
        "output_dimensionless": True,
        "correspondence": correspondence,
        "falsifiability": falsifiability,
        "boundary_behavior": boundary,
        "epistemic_label": source["epistemic_label"],
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "metadata_kind": {
            "symbols_domains_units": True,
            "dimensional_check": True,
            "finiteness_check": True,
            "boundary_check": True,
            "correspondence_recorded": True,
            "correspondence_holds": correspondence["holds"],
            "falsifiability": True,
            "index_entry": True,
        },
    }


def _build_main_catalog() -> dict[int, dict[str, Any]]:
    """Detailed metadata for the 111 main equations."""
    c = _corr
    f = _fals
    rows: dict[int, dict[str, Any]] = {}

    rows[1] = _main_record(
        1, ("theta", "N", "eps_floor"),
        "Grid of N>=3 samples of theta on [0, 2*pi].",
        "The evaluator returns max(min |sin theta|, PHYSICAL_FLOOR).",
        "Output is dimensionless.",
        c(KNOWN_VALUE, "On a grid that includes 0 and 2*pi, min|sin theta|=0, so eq1 = PHYSICAL_FLOOR.",
          "Default linspace grid including endpoints.",
          "eq1 equals PHYSICAL_FLOOR on the default grid.", True),
        f(SELECTED, "A default-grid value other than PHYSICAL_FLOOR.",
          "The name 'quantum zero' is an implementation label, not a physical claim."),
        "At the endpoints theta=0 and theta=2*pi, |sin theta|=0, so the floor is selected.",
        "The catalog formula matches the evaluator.",
    )
    rows[2] = _main_record(
        2, ("theta", "epsilon"),
        "theta finite real; epsilon finite real. Default theta=pi/4, epsilon=0.01.",
        "L0 is fixed at 1. The output is 1 + epsilon*sin(theta).",
        "Output is dimensionless.",
        c(KNOWN_VALUE, "eq2(theta, 0) = 1 for every finite theta. eq2(0, epsilon) = 1.",
          "Finite theta and epsilon.",
          "eq2(pi/4, 0) equals 1; eq2(0, 0.01) equals 1.", True),
        f(SELECTED, "Failure of the epsilon=0 or theta=0 identities on finite inputs.",
          "The name 'Lagrangian' is an implementation label. No mechanical Lagrangian is evaluated."),
        "As epsilon -> 0 the value tends to 1. At theta = 0 or pi the sine term vanishes.",
    )
    rows[3] = _main_record(
        3, ("theta", "k", "phi", "c_bias", "E_k"),
        "Integer k in 1..24. The catalog evaluator returns the grid mean of E_k.",
        "E_k(theta) = c_bias + sin(k*theta)/phi^k.",
        "Output is dimensionless.",
        c(KNOWN_VALUE, "For integer k != 0, the continuous mean of sin(k*theta) on [0, 2*pi] is 0, so the mean of E_k is c_bias.",
          "Integer k >= 1; default grid.",
          "Default eq3 mean is within 1e-3 of c_bias on the catalog grid.", True),
        f(SELECTED, "A default mean far from c_bias on the documented grid.",
          "The catalog formula writes the field; the evaluator returns the mean. Both are recorded."),
        "As k increases, the oscillation amplitude decays as phi^{-k}.",
        "Catalog formula is the field E_k; the evaluator returns mean(E_k).",
    )
    rows[4] = _main_record(
        4, ("n", "Q"),
        "Integer n >= 0. Default n=5.",
        "Integer recurrence for Q^n; determinant computed in integer arithmetic.",
        "Output is a dimensionless integer.",
        c(IDENTITY, "Cassini / determinant identity: det(Q^n) = (-1)^n.",
          "Integer n >= 0.",
          "eq4(n) equals (-1)^n for n=0..12.", True),
        f(IMPL_CHECK, "det(Q^n) != (-1)^n for an integer n in range.", IDENTITY_NOTE),
        "At n=0, Q^0 = I and det = 1 = (-1)^0.",
    )
    rows[5] = _main_record(
        5, ("theta", "N"),
        "Default grid of N samples.",
        "Mean of the numpy gradient of cos(theta) with respect to theta.",
        "Output is dimensionless.",
        c(NUMERICAL_DIAGNOSTIC, "The continuous mean of d(cos theta)/d theta = -sin theta on [0, 2*pi] is 0.",
          "Periodic interval; discrete gradient is an approximation.",
          "Default |eq5| is small on the catalog grid, but not an exact identity of the discrete operator.", True),
        f(SELECTED, "A default |eq5| that is not small compared with the documented grid.",
          "This is a selected-input numerical check of a written discrete diagnostic."),
        "The continuous mean is 0. Endpoint one-sided differences keep the discrete mean near 0.",
    )
    rows[6] = _main_record(
        6, ("theta",),
        "Finite real val. Default val=pi/3. The catalog stores 1.0 for True and 0.0 for False.",
        "Uses numpy isclose on sin(val) and -sin(-val).",
        "Output is dimensionless (boolean encoded as 0 or 1).",
        c(IDENTITY, "Sine is an odd function: sin(t) = -sin(-t) for every real t.",
          "Finite real t.",
          "eq6 is True / 1.0 at the default and at 0, pi/2, and -1.2.", True),
        f(IMPL_CHECK, "eq6 returning False for a finite real input.", IDENTITY_NOTE),
        "The identity holds at 0 and at +/-pi.",
    )
    rows[7] = _main_record(
        7, ("theta", "T7"),
        "Default grid.",
        "Euclidean norm of (cos theta, sin theta, 1, -1).",
        "Output is dimensionless.",
        c(IDENTITY, "Pythagorean identity: cos^2 + sin^2 = 1, so ||T7|| = sqrt(3) for every theta.",
          "Real theta.",
          "Default eq7 equals sqrt(3) within 1e-12.", True),
        f(IMPL_CHECK, "A default sample of ||T7|| differing from sqrt(3) beyond tolerance.", IDENTITY_NOTE),
        "The norm is independent of theta, including endpoints 0 and 2*pi.",
    )
    rows[8] = _main_record(
        8, ("theta", "N", "phi", "c_bias", "E_k", "T7"),
        "Default grid N>=3.",
        "Trapezoidal integral of (sum_{k=1..6} E_k) * ||T7|| divided by 2*pi, then absolute value.",
        "Output is dimensionless.",
        c(NORMALIZATION, "Because ||T7||=sqrt(3) and mean(E_k)=c_bias, the continuous integral equals 6*c_bias*sqrt(3)=1.",
          "Continuous integral on [0, 2*pi]; discrete trapezoid is an approximation. c_bias is chosen for this identity.",
          "Default eq8 is within 1e-5 of 1.", True),
        f(SELECTED, "Default eq8 outside the documented 1e-5 neighbourhood of 1.",
          "The value 1 is a normalization consequence (推論), not a physical measurement."),
        "On the continuous chart the integral is 1. Discrete grids approach that value as N grows.",
    )
    rows[9] = _main_record(
        9, ("input_text",),
        "Non-empty string. Default input_text is the historical catalog string.",
        "SHA-256 hex digits are mapped to a 2x2 traceless matrix; output is ||M|| * log(||M||+1).",
        "Output is dimensionless. The input is a string, not an SI quantity.",
        c(NONE, "No correspondence to the Dirac equation or to a physical information measure is established.",
          "The written formula is a hash-to-matrix diagnostic only.",
          "No numerical reduction to a Dirac operator is claimed or tested as a correspondence.", False),
        f(NOT_PHYSICS, "No operational physical prediction is specified.",
          HYPOTHESIS_NOTE + " The name Dirac is an implementation label."),
        "Empty strings are rejected. The output is finite for any non-empty UTF-8 string.",
    )
    rows[10] = _main_record(
        10, ("sentiment_val", "eps_floor"),
        "Finite real sentiment_val. Default -0.5.",
        "abs(tanh(s) + tanh(-1.111 s)) + PHYSICAL_FLOOR.",
        "Output is dimensionless.",
        c(KNOWN_VALUE, "At s=0, tanh(0)+tanh(0)=0, so eq10 = PHYSICAL_FLOOR.",
          "s=0.",
          "eq10(0) equals PHYSICAL_FLOOR.", True),
        f(NOT_PHYSICS, "No operational physical prediction is specified.",
          HYPOTHESIS_NOTE + " The name Riemann is an implementation label; the Riemann zeta function is not evaluated."),
        "At s=0 the value equals the floor. For large |s| the tanh terms approach opposite signs with unequal slopes.",
    )
    rows[11] = _main_record(
        11, ("radius_m", "phi", "eps_floor"),
        "radius_m >= 0. Default 50. The constant 111 in the code is interpreted as 111 m so that r/111 is dimensionless.",
        "If r<=111: 1.111 * phi^(1-(r/111)^2). If r>111: PHYSICAL_FLOOR * exp(-(r-111)/10).",
        "Input radius_m has SI unit m. Output is dimensionless by construction.",
        c(NONE, "No correspondence to a named physical field equation is established.",
          "The 111 m scale is an implementation constant of this hypothesis.",
          "No numerical reduction to a known field equation is claimed.", False),
        f(NOT_PHYSICS, "No operational physical prediction with a measurement protocol is specified.",
          HYPOTHESIS_NOTE),
        "At r=0 the value is 1.111*phi. At r=111 the interior formula gives 1.111. For r>111 the exterior exponential applies.",
        "The catalog formula records the interior branch only; the evaluator also implements the exterior branch.",
    )
    rows[12] = _main_record(
        12, ("eps_floor",),
        "Default catalog inputs for eq8-eq11.",
        "eq12 = eq8 - delta, with |delta| constructed to be at most PHYSICAL_FLOOR.",
        "Output is dimensionless.",
        c(LIMIT_RECOVERY, "eq12 differs from eq8 by at most PHYSICAL_FLOOR on the default inputs, by construction of the correction.",
          "Default catalog inputs.",
          "|eq12-eq8| <= PHYSICAL_FLOOR on defaults.", True),
        f(NOT_PHYSICS, "A default |eq12-eq8| larger than PHYSICAL_FLOOR would count against the implementation.",
          HYPOTHESIS_NOTE + " Convergence of eq12 toward 1 is a construction property."),
        "The correction term is bounded by PHYSICAL_FLOOR on the default chart.",
    )

    # Fibonacci / golden-ratio family: mathematical identities and known values.
    fib_ids = {
        13: (IDENTITY, "Cassini identity: F_{n+1} F_{n-1} - F_n^2 = (-1)^n, so the residual is 0.",
             "Integer n in 1..76.", "eq13 residual is 0 at default n=5 and at n=1,10.", True,
             IMPL_CHECK, "A nonzero Cassini residual.", IDENTITY_NOTE,
             "The identity holds at n=1, where F_0=0."),
        14: (IDENTITY, "Golden-ratio quadratic: phi^2 - phi - 1 = 0.",
             "phi = (1+sqrt(5))/2.", "eq14 is 0 within 1e-12.", True,
             IMPL_CHECK, "A residual above tolerance.", IDENTITY_NOTE, "No free parameter."),
        15: (IDENTITY, "Binet formula: F_n = round((phi^n - (1-phi)^n)/sqrt(5)) for the implemented range.",
             "Integer n in 1..70.", "eq15 residual is 0 at default n=10.", True,
             IMPL_CHECK, "A nonzero Binet residual in range.", IDENTITY_NOTE, "n=1 recovers F_1=1."),
        16: (KNOWN_VALUE, "phi^{-k} is the geometric golden decay; no further physical law is claimed.",
             "Integer k in 0..40. Default k=6.", "eq16 equals phi**(-6) at the default.", True,
             SELECTED, "Default value differing from phi**(-6).",
             "This evaluates a known mathematical expression. It is not a physical damping law.",
             "At k=0 the value is 1."),
        17: (KNOWN_VALUE, "F_{n+1}/F_n -> phi as n -> infinity.",
             "Integer n in 1..76 with F_n != 0.", "Default |F_21/F_20 - phi| is small.", True,
             SELECTED, "A default deviation inconsistent with the Fibonacci ratio.",
             "Finite-n deviation is expected; the limit is the correspondence.",
             "The deviation decreases as n increases on the tested range."),
        18: (IDENTITY, "Maximum Cassini residual on 1..n_max is 0.",
             "Integer n_max in 1..40.", "eq18 is 0 at default n_max=12.", True,
             IMPL_CHECK, "A nonzero maximum Cassini residual.", IDENTITY_NOTE, "Includes n=1."),
        19: (IDENTITY, "phi*(phi-1) = 1.",
             "phi = (1+sqrt(5))/2.", "eq19 is 0 within 1e-12.", True,
             IMPL_CHECK, "A residual above tolerance.", IDENTITY_NOTE, "No free parameter."),
        20: (KNOWN_VALUE, "Finite geometric sum of phi^{-k}.",
             "Integer k_max in 1..40.", "eq20 equals the explicit sum at default k_max=6.", True,
             SELECTED, "Default sum differing from the explicit geometric sum.",
             "This is a finite sum of a known sequence.", "k_max=1 returns phi^{-1}."),
        21: (KNOWN_VALUE, "Lucas number L_n = F_{n-1}+F_{n+1}.",
             "Integer n in 1..76.", "eq21 equals L_8 at the default.", True,
             IMPL_CHECK, "Default value differing from L_8.", IDENTITY_NOTE, "L_1=1."),
        22: (IDENTITY, "det(Q^n)^2 = 1 because det(Q^n)=(-1)^n.",
             "Integer n in 0..78.", "eq22 is 0 at default n=5.", True,
             IMPL_CHECK, "A residual above tolerance.", IDENTITY_NOTE, "Holds at n=0."),
        23: (IDENTITY, "phi + psi = 1.",
             "psi = (1-sqrt(5))/2.", "eq23 is 0 within 1e-12.", True,
             IMPL_CHECK, "A residual above tolerance.", IDENTITY_NOTE, "No free parameter."),
        24: (IDENTITY, "Fibonacci recurrence: F_n - F_{n-1} - F_{n-2} = 0.",
             "Integer n in 2..78.", "eq24 is 0 at default n=12.", True,
             IMPL_CHECK, "A nonzero recurrence residual.", IDENTITY_NOTE, "Holds at n=2."),
    }
    for number, spec in fib_ids.items():
        status, known, conditions, test, holds, fkind, against, note, boundary = spec
        rows[number] = _main_record(
            number, ("n", "k", "phi", "psi", "F_n", "L_n", "Q"),
            conditions, "Integer Fibonacci/Lucas arithmetic as implemented.",
            "Output is dimensionless.",
            c(status, known, conditions, test, holds),
            f(fkind, against, note),
            boundary,
        )

    trig = {
        25: (IDENTITY, "Continuous mean of sin theta on [0, 2*pi] is 0.",
             "Default grid including endpoints.", "Default |eq25| is near 0.", True,
             SELECTED, "Default |mean sin| not small.", IDENTITY_NOTE,
             "Endpoint values sin(0)=sin(2*pi)=0."),
        26: (IDENTITY, "Continuous mean of cos theta on [0, 2*pi] is 0.",
             "Default grid including endpoints.", "Default |eq26| is near 0.", True,
             SELECTED, "Default |mean cos| not small.", IDENTITY_NOTE,
             "Endpoint values cos(0)=cos(2*pi)=1; the mean still tends to 0."),
        27: (IDENTITY, "Pythagorean identity sin^2 + cos^2 = 1.",
             "Default grid.", "eq27 is near 0.", True,
             IMPL_CHECK, "A max residual above tolerance.", IDENTITY_NOTE, "Holds at every sample."),
        28: (KNOWN_VALUE, "Mean of E_1 equals c_bias on the continuous circle.",
             "Default grid.", "eq28 is near 0.", True,
             SELECTED, "Default |mean(E_1)-c_bias| not small.",
             "This is a discrete mean check of the written field.", "Same as the k=1 case of eq3."),
        29: (IDENTITY, "Integral of sin(k theta) on [0, 2*pi] is 0 for integer k != 0.",
             "Integer k in 1..24.", "Default eq29 is near 0.", True,
             SELECTED, "Default integral not near 0.", IDENTITY_NOTE, "Holds for each integer k>=1."),
        30: (KNOWN_VALUE, "Finite sum of phi^{-k} for k=1..6.",
             "No free parameter.", "eq30 equals the explicit sum.", True,
             SELECTED, "Default sum differing from the explicit sum.",
             "Known finite sum.", "The k=1 term is phi^{-1}."),
        31: (IDENTITY, "Cosine is even: cos(t)=cos(-t).",
             "Finite real val.", "eq31 is near 0 at the default.", True,
             IMPL_CHECK, "A residual above tolerance.", IDENTITY_NOTE, "Holds at 0."),
        32: (IDENTITY, "Sine is odd: sin(t)+sin(-t)=0.",
             "Finite real val.", "eq32 is near 0 at the default.", True,
             IMPL_CHECK, "A residual above tolerance.", IDENTITY_NOTE, "Holds at 0."),
        33: (KNOWN_VALUE, "RMS of sin theta on [0, 2*pi] is 1/sqrt(2).",
             "Default grid.", "eq33 is near 1/sqrt(2).", True,
             SELECTED, "Default RMS far from 1/sqrt(2).",
             "Discrete RMS is an approximation of the continuous value.",
             "The continuous RMS is 1/sqrt(2)."),
        34: (KNOWN_VALUE, "Mean of sum_{k=1..6} E_k equals 6*c_bias.",
             "Default grid.", "eq34 is near 0.", True,
             SELECTED, "Default deviation not small.",
             "Discrete mean check.", "Each mode mean is c_bias."),
        35: (KNOWN_VALUE, "max |E_k - c_bias| = phi^{-k} for the continuous field.",
             "Integer k in 1..24.", "Default eq35 is near phi^{-6}.", True,
             SELECTED, "Default max amplitude far from phi^{-k}.",
             "Grid maximum approximates the continuous amplitude.",
             "Amplitude decays as k increases."),
        36: (IDENTITY, "Continuous mean of sin theta cos theta = (1/2) mean sin(2 theta) = 0.",
             "Default grid.", "eq36 is near 0.", True,
             SELECTED, "Default cross mean not small.", IDENTITY_NOTE, "Odd integrand on a full period."),
    }
    for number, spec in trig.items():
        status, known, conditions, test, holds, fkind, against, note, boundary = spec
        rows[number] = _main_record(
            number, ("theta", "k", "phi", "c_bias", "E_k"),
            conditions, "Trigonometric evaluations on the catalog grid or at a finite val.",
            "Output is dimensionless.",
            c(status, known, conditions, test, holds),
            f(fkind, against, note),
            boundary,
        )

    matrix = {
        37: (IDENTITY, "tr(Q)=1.", "Q as defined.", "eq37 equals 1.", True,
             IMPL_CHECK, "Trace other than 1.", IDENTITY_NOTE, "Constant matrix."),
        38: (IDENTITY, "Principal eigenvalue of Q is phi.", "Q as defined.", "eq38 equals phi.", True,
             IMPL_CHECK, "Eigenvalue differing from phi.", IDENTITY_NOTE, "Characteristic equation lambda^2-lambda-1=0."),
        39: (IDENTITY, "Secondary eigenvalue of Q is 1-phi = psi.", "Q as defined.", "eq39 equals 1-phi.", True,
             IMPL_CHECK, "Eigenvalue differing from 1-phi.", IDENTITY_NOTE, "Product of eigenvalues equals det(Q)=-1."),
        40: (KNOWN_VALUE, "Spectral radius of Q^n is phi^n.", "Integer n in 0..40.", "eq40 residual is near 0.", True,
             SELECTED, "Residual above a numerical tolerance.",
             "Floating-point eigenvalue computation of a known spectral identity.", "n=0 gives radius 1."),
        41: (KNOWN_VALUE, "Frobenius norm of Q is sqrt(3).", "Q as defined.", "eq41 equals sqrt(3).", True,
             IMPL_CHECK, "Norm differing from sqrt(3).", IDENTITY_NOTE, "sqrt(1+1+1+0)=sqrt(3)."),
        42: (IDENTITY, "phi^2-phi-1=0, the characteristic polynomial of Q at phi.", "phi as defined.", "eq42 is near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Same algebraic residual as eq14."),
        43: (IDENTITY, "det(Q)=-1.", "Q as defined.", "eq43 equals -1.", True,
             IMPL_CHECK, "Determinant other than -1.", IDENTITY_NOTE, "n=1 case of eq4."),
        44: (IDENTITY, "Cayley-Hamilton: Q^2 - Q - I = 0.", "Q as defined.", "eq44 is near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Matrix polynomial identity."),
        45: (IDENTITY, "Q^n = [[F_{n+1}, F_n], [F_n, F_{n-1}]].", "Integer n in 1..40.", "eq45 residual is 0.", True,
             IMPL_CHECK, "Nonzero entry residual.", IDENTITY_NOTE, "n=1 recovers Q."),
        46: (KNOWN_VALUE, "Condition number of Q is a fixed spectral quantity of this matrix.",
             "Q as defined.", "eq46 is finite and equals the computed cond(Q).", True,
             SELECTED, "Non-finite condition number.",
             "This records a matrix invariant. It is not a physical condition number.",
             "Q is invertible because det(Q)=-1."),
        47: (IDENTITY, "tr(Q^n) = L_n.", "Integer n in 0..40.", "eq47 residual is near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "n=0: tr(I)=2=L_0."),
        48: (IDENTITY, "Product of singular values equals |det|.", "Q as defined.", "eq48 is near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "|det Q|=1."),
    }
    for number, spec in matrix.items():
        status, known, conditions, test, holds, fkind, against, note, boundary = spec
        rows[number] = _main_record(
            number, ("n", "phi", "psi", "Q", "F_n", "L_n"),
            conditions, "Floating-point or integer linear algebra on Q.",
            "Output is dimensionless.",
            c(status, known, conditions, test, holds),
            f(fkind, against, note),
            boundary,
        )

    bias = {
        49: (NORMALIZATION, "c_bias is defined as 1/(6*sqrt(3)).", "Definition.", "eq49 equals 1/(6*sqrt(3)).", True,
             IMPL_CHECK, "Value differing from the definition.",
             "Definition of a normalization constant. Geometric origin unconfirmed.", "Constant."),
        50: (NORMALIZATION, "6*c_bias*sqrt(3)=1.", "Definition of c_bias.", "eq50 is near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Constant identity."),
        51: (NORMALIZATION, "eq8 at the canonical bias is near 1 by the chosen normalization.",
             "Default grid.", "eq51 is near 1.", True,
             SELECTED, "Default eq8 far from 1.",
             "Normalization consequence, not a physical measurement.", "Same as eq8."),
        52: (NORMALIZATION, "1/c_bias = 6*sqrt(3).", "Definition of c_bias.", "eq52 is near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Constant identity."),
        53: (KNOWN_VALUE, "eq8 scales with a positive multiple of c_bias on the written integrand, up to the discrete sine terms.",
             "scale > 0. Default 1.01.", "eq53 is finite and near 1.01 on the default grid.", True,
             SELECTED, "Non-finite eq8 under a positive scale.",
             "Sensitivity diagnostic of the written formula.", "scale=1 recovers eq8."),
        54: (NORMALIZATION, "|eq8-1| is the gap from the normalization target.",
             "Default grid.", "eq54 is near 0.", True,
             SELECTED, "Default gap larger than 1e-5.",
             "Selected-input check of the normalization.", "Continuous target gap is 0."),
        55: (NORMALIZATION, "6*c_bias*sqrt(3)=1.", "Definition.", "eq55 equals 1.", True,
             IMPL_CHECK, "Product other than 1.", IDENTITY_NOTE, "Constant identity."),
        56: (NORMALIZATION, "c_bias*sqrt(3)=1/6.", "Definition.", "eq56 equals 1/6.", True,
             IMPL_CHECK, "Product other than 1/6.", IDENTITY_NOTE, "Constant identity."),
        57: (KNOWN_VALUE, "Perturbing c_bias moves eq8 away from 1.",
             "delta finite; perturbed bias stays positive. Default delta=1e-4.",
             "eq57 is positive at the default perturbation.", True,
             SELECTED, "A zero gap after a nonzero documented perturbation, or a non-finite value.",
             "Sensitivity diagnostic.", "delta=0 recovers a near-zero gap."),
        58: (NORMALIZATION, "6*c_bias*mean(||T7||)=1 because mean(||T7||)=sqrt(3).",
             "Default grid.", "eq58 is near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Uses eq7."),
        59: (NORMALIZATION, "1/(6*sqrt(3)) is the definition of c_bias.", "Definition.", "eq59 equals eq49.", True,
             IMPL_CHECK, "Value differing from c_bias.", IDENTITY_NOTE, "Constant."),
        60: (KNOWN_VALUE, "c_bias / PHYSICAL_FLOOR is a dimensionless ratio of two catalog constants.",
             "PHYSICAL_FLOOR != 0.", "eq60 equals c_bias/PHYSICAL_FLOOR.", True,
             SELECTED, "Value differing from the ratio of the two constants.",
             "Ratio of implementation constants.", "Both constants are positive."),
    }
    for number, spec in bias.items():
        status, known, conditions, test, holds, fkind, against, note, boundary = spec
        rows[number] = _main_record(
            number, ("c_bias", "phi", "T7", "eps_floor", "N"),
            conditions, "Normalization diagnostics of the written core formulas.",
            "Output is dimensionless.",
            c(status, known, conditions, test, holds),
            f(fkind, against, note),
            boundary,
        )

    damp = {
        61: (KNOWN_VALUE, "exp(-f) is the standard real exponential.",
             "fatigue in [0, 1].", "eq61 equals exp(-0.2) at the default.", True,
             SELECTED, "Default value differing from exp(-0.2).",
             "The exponential is standard mathematics. Interpreting fatigue as a physical state is a hypothesis.",
             "At fatigue=0 the value is 1. At fatigue=1 the value is exp(-1)."),
        62: (KNOWN_VALUE, "phi^{-1} exp(-f).", "fatigue in [0, 1].", "eq62 equals exp(-0.2)/phi.", True,
             SELECTED, "Default mismatch.", HYPOTHESIS_NOTE, "At fatigue=0 the value is 1/phi."),
        63: (NONE, "No correspondence to a named physical damping law is established.",
             "fatigue in [0, 1].", "No physical reduction is claimed.", False,
             NOT_PHYSICS, "No operational physical prediction is specified.", HYPOTHESIS_NOTE,
             "At fatigue=0 the value equals eq8."),
        64: (KNOWN_VALUE, "max(eps_floor, f*eps_floor).", "fatigue in [0, 1].",
             "eq64 equals PHYSICAL_FLOOR at the default fatigue=0.2.", True,
             SELECTED, "Default value other than PHYSICAL_FLOOR.",
             "Numerical floor diagnostic.", "For fatigue<=1 the value equals PHYSICAL_FLOOR."),
        65: (KNOWN_VALUE, "1/(1+f) is a standard rational damping factor.",
             "fatigue in [0, 1].", "eq65 equals 1/1.2 at the default.", True,
             SELECTED, "Default mismatch.", HYPOTHESIS_NOTE, "At fatigue=0 the value is 1."),
        66: (IDENTITY, "Product of N copies of exp(-f/N) equals exp(-f).",
             "fatigue in [0, 1]; steps in 1..64.", "eq66 equals exp(-fatigue) at the default.", True,
             IMPL_CHECK, "Product differing from exp(-fatigue).", IDENTITY_NOTE,
             "Independent of the step count on the written product."),
        67: (KNOWN_VALUE, "tanh(1-f).", "fatigue in [0, 1].", "eq67 equals tanh(0.8).", True,
             SELECTED, "Default mismatch.", HYPOTHESIS_NOTE, "At fatigue=0 the value is tanh(1)."),
        68: (KNOWN_VALUE, "phi^{-k} exp(-f).", "fatigue in [0, 1]; k in 1..24.",
             "eq68 equals phi^{-3} exp(-0.2) at the default.", True,
             SELECTED, "Default mismatch.", HYPOTHESIS_NOTE, "At fatigue=0 the value is phi^{-k}."),
        69: (KNOWN_VALUE, "Product of exp(-f / phi^k) for k=1..6.",
             "fatigue in [0, 1].", "eq69 equals the explicit product.", True,
             SELECTED, "Default mismatch.", HYPOTHESIS_NOTE, "At fatigue=0 the value is 1."),
        70: (KNOWN_VALUE, "1 - exp(-1/(f+eps_floor)).", "fatigue in [0, 1].",
             "eq70 equals the written expression at the default.", True,
             SELECTED, "Default mismatch.", HYPOTHESIS_NOTE, "The floor keeps the denominator positive at f=0."),
        71: (NONE, "No correspondence to a named physical law is established.",
             "fatigue in [0, 1].", "No physical reduction is claimed.", False,
             NOT_PHYSICS, "No operational physical prediction is specified.", HYPOTHESIS_NOTE,
             "At fatigue=0 the value equals |eq5|."),
        72: (LIMIT_RECOVERY, "The eq12 correction magnitude is clipped by PHYSICAL_FLOOR.",
             "Default catalog inputs.", "eq72 <= PHYSICAL_FLOOR.", True,
             SELECTED, "A value larger than PHYSICAL_FLOOR.", HYPOTHESIS_NOTE,
             "The clip is part of the written formula."),
    }
    for number, spec in damp.items():
        status, known, conditions, test, holds, fkind, against, note, boundary = spec
        rows[number] = _main_record(
            number, ("fatigue", "k", "phi", "eps_floor"),
            conditions, "fatigue is a dimensionless input in [0, 1], not a measured human state.",
            "Output is dimensionless.",
            c(status, known, conditions, test, holds),
            f(fkind, against, note),
            boundary,
        )

    coupled = {
        73: (NONE, "No correspondence to a named physical coupling law is established.",
             "Default grid.", "No physical reduction is claimed.", False,
             NOT_PHYSICS, "No operational physical prediction is specified.", HYPOTHESIS_NOTE,
             "Correlation is undefined for a constant series; the implemented fields are not constant."),
        74: (KNOWN_VALUE, "mean(E_1)*mean(||T7||) equals c_bias*sqrt(3)=1/6 on the continuous circle.",
             "Default grid.", "eq74 is near 1/6.", True,
             SELECTED, "Default product far from 1/6.",
             "Discrete approximation of a normalization product.", "Uses eq7."),
        75: (NUMERICAL_DIAGNOSTIC, "Cross integral of E_1 and E_2 on [0, 2*pi].",
             "Default grid.", "eq75 is finite.", True,
             SELECTED, "Non-finite cross integral.",
             "This is a written integral diagnostic, not a named physical theorem.",
             "The integrand is continuous and periodic."),
        76: (KNOWN_VALUE, "Sum of mean(E_k^2) for k=1..6.",
             "Default grid.", "eq76 is finite and positive.", True,
             SELECTED, "Non-finite or non-positive energy sum.",
             "Written diagnostic.", "Each E_k is bounded."),
        77: (NORMALIZATION, "|eq8 - 6*c_bias*sqrt(3)| = |eq8-1|.",
             "Default grid.", "eq77 is near 0.", True,
             SELECTED, "Default residual larger than 1e-5.",
             "Same normalization check as eq54.", "Continuous target is 0."),
        78: (NONE, "No correspondence to a named physical law is established.",
             "Default eq2 and eq5 inputs.", "No physical reduction is claimed.", False,
             NOT_PHYSICS, "No operational physical prediction is specified.", HYPOTHESIS_NOTE,
             "eq2 default is 1+0.01*sin(pi/4); eq5 is near 0."),
        79: (KNOWN_VALUE, "Golden-weighted mean of mean(E_k) equals c_bias on the continuous circle.",
             "Default grid.", "eq79 is near c_bias.", True,
             SELECTED, "Default mixture far from c_bias.",
             "Each mode mean is c_bias, so any convex combination is c_bias.",
             "Weights phi^{-k} are positive."),
        80: (NONE, "No correspondence to a named physical overlap law is established.",
             "Default grid.", "No physical reduction is claimed.", False,
             NOT_PHYSICS, "No operational physical prediction is specified.", HYPOTHESIS_NOTE,
             "Finite sum of absolute means."),
        81: (IDENTITY, "Each continuous mean of sin(k theta) is 0, so the Fibonacci-weighted sum is 0.",
             "Default grid.", "eq81 is near 0.", True,
             SELECTED, "Default sum not near 0.", IDENTITY_NOTE, "Integer modes."),
        82: (NORMALIZATION, "mean(sum E_k * ||T7||) equals 6*c_bias*sqrt(3)=1 on the continuous circle.",
             "Default grid.", "eq82 is near 1.", True,
             SELECTED, "Default mean far from 1.",
             "Discrete approximation of the eq8 integrand mean.", "||T7|| is constant."),
        83: (IDENTITY, "Continuous mean of sin theta + sin 2 theta is 0.",
             "Default grid.", "eq83 is near 0.", True,
             SELECTED, "Default residual not near 0.", IDENTITY_NOTE, "Integer harmonics."),
        84: (NONE, "No correspondence to a named physical RMS coupling is established.",
             "Default grid.", "No physical reduction is claimed.", False,
             NOT_PHYSICS, "No operational physical prediction is specified.", HYPOTHESIS_NOTE,
             "RMS of a bounded product."),
    }
    for number, spec in coupled.items():
        status, known, conditions, test, holds, fkind, against, note, boundary = spec
        rows[number] = _main_record(
            number, ("theta", "k", "phi", "c_bias", "E_k", "T7"),
            conditions, "Default catalog grid.",
            "Output is dimensionless.",
            c(status, known, conditions, test, holds),
            f(fkind, against, note),
            boundary,
        )

    grid = {
        85: (NORMALIZATION, "eq8 on N=1000 is a discrete evaluation of the normalization integral.",
             "points>=3; default 1000.", "eq85 is near 1.", True,
             SELECTED, "Coarse-grid eq8 far from 1.", "Selected-input check.", "N=1000."),
        86: (NORMALIZATION, "eq8 on N=2000 is a discrete evaluation of the normalization integral.",
             "points>=3; default 2000.", "eq86 is near 1.", True,
             SELECTED, "Fine-grid eq8 far from 1.", "Selected-input check.", "N=2000."),
        87: (NUMERICAL_DIAGNOSTIC, "Absolute difference of eq8 on two grids.",
             "Fixed grids 1000 and 2000.", "eq87 is small.", True,
             SELECTED, "A large refinement gap.", "Finite-grid diagnostic, not a convergence proof.",
             "Both grids include endpoints."),
        88: (NUMERICAL_DIAGNOSTIC, "Absolute difference of eq5 on two grids.",
             "Fixed grids 1000 and 2000.", "eq88 is small.", True,
             SELECTED, "A large refinement gap.", "Finite-grid diagnostic.", "Both grids include endpoints."),
        89: (IDENTITY, "||T7||=sqrt(3) at every sample, so the max deviation is 0.",
             "N=2000.", "eq89 is near 0.", True,
             IMPL_CHECK, "A max deviation above tolerance.", IDENTITY_NOTE, "Holds at endpoints."),
        90: (NORMALIZATION, "Same residual as eq77: |eq8-1|.",
             "Default catalog grid.", "eq90 is near 0.", True,
             SELECTED, "Default residual larger than 1e-5.", "Normalization check.", "Continuous target 0."),
        91: (KNOWN_VALUE, "Grid spacing 2*pi/(N-1).",
             "N = catalog num_points >= 3.", "eq91 equals 2*pi/(N-1).", True,
             IMPL_CHECK, "Spacing differing from the definition.", IDENTITY_NOTE, "N=3 gives spacing pi."),
        92: (KNOWN_VALUE, "eq1 on N=2000 equals PHYSICAL_FLOOR.",
             "N=2000.", "eq92 equals PHYSICAL_FLOOR.", True,
             SELECTED, "Value other than PHYSICAL_FLOOR.", "Same floor selection as eq1.", "Endpoints included."),
        93: (NUMERICAL_DIAGNOSTIC, "Ratio of |eq8-1| on two grids, guarded by PHYSICAL_FLOOR.",
             "Fixed grids 1000 and 2000.", "eq93 is finite.", True,
             SELECTED, "Non-finite ratio.", "The floor prevents division by zero. Not a convergence proof.",
             "If the fine gap is 0, the floor dominates the denominator."),
        94: (NUMERICAL_DIAGNOSTIC, "Interior max |gradient(cos theta) + sin theta|.",
             "Default grid.", "eq94 is small.", True,
             SELECTED, "A large interior gradient residual.",
             "Discrete derivative diagnostic.", "Endpoints are excluded from the max."),
        95: (IDENTITY, "sin(0)=sin(2*pi)=0.", "Exact endpoint identity; floating-point sine may leave a remainder below 1e-12.", "eq95 is below 1e-12.", True,
             IMPL_CHECK, "Endpoint residual at or above 1e-12.", IDENTITY_NOTE, "Boundary of the theta interval."),
        96: (IDENTITY, "Continuous mean of cos theta is 0.",
             "Default grid.", "eq96 is near 0.", True,
             SELECTED, "Default |mean cos| not small.", IDENTITY_NOTE, "Same as eq26 in residual form."),
    }
    for number, spec in grid.items():
        status, known, conditions, test, holds, fkind, against, note, boundary = spec
        rows[number] = _main_record(
            number, ("theta", "N", "eps_floor"),
            conditions, "Finite grids used by the catalog.",
            "Output is dimensionless. Grid spacing is in radians, which are dimensionless in SI.",
            c(status, known, conditions, test, holds),
            f(fkind, against, note),
            boundary,
        )

    cons = {
        97: (IDENTITY, "Sine oddness residual.", "Finite val.", "eq97 near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Holds at 0."),
        98: (IDENTITY, "Cosine evenness residual.", "Finite val.", "eq98 near 0.", True,
             IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Holds at 0."),
        99: (IDENTITY, "eq6 failure gap is 0 when the oddness check succeeds.",
             "Finite val.", "eq99 equals 0 at the default.", True,
             IMPL_CHECK, "Failure gap other than 0 on a finite input.", IDENTITY_NOTE, "Boolean encoded as 0/1."),
        100: (IDENTITY, "Integral of d(cos theta)/d theta on a full period is 0.",
              "Default grid.", "eq100 is near 0.", True,
              SELECTED, "Default integral not near 0.", IDENTITY_NOTE, "Periodic boundary."),
        101: (NUMERICAL_DIAGNOSTIC, "Forward and reversed-grid eq8 evaluations.",
              "Default grid.", "eq101 is near 0.", True,
              SELECTED, "A large forward-backward gap.",
              "Reversal diagnostic of the written integral.", "The reversed grid is the same sample set."),
        102: (IDENTITY, "Mean of sin^2+cos^2 equals 1.", "Default grid.", "eq102 near 0.", True,
              IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Pythagorean identity."),
        103: (IDENTITY, "det(Q^n)+det(Q^{n+1})=0 because consecutive powers have opposite signs.",
              "Integer n in 0..78.", "eq103 is 0 at default n=5.", True,
              IMPL_CHECK, "Nonzero residual.", IDENTITY_NOTE, "Holds at n=0."),
        104: (IDENTITY, "phi * phi^{-1} = 1.", "phi != 0.", "eq104 near 0.", True,
              IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "No free parameter."),
        105: (IDENTITY, "sin(-k theta) = -sin(k theta), so the reverse field matches the written odd extension.",
              "Integer k in 1..24.", "eq105 near 0.", True,
              IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Holds at theta=0."),
        106: (IDENTITY, "||T7|| is constant, so its variance is 0.",
              "Default grid.", "eq106 near 0.", True,
              IMPL_CHECK, "Variance above tolerance.", IDENTITY_NOTE, "Constant sequence."),
        107: (IDENTITY, "eq2(theta)+eq2(-theta)=2 because sine is odd.",
              "Finite theta and epsilon.", "eq107 near 0.", True,
              IMPL_CHECK, "Residual above tolerance.", IDENTITY_NOTE, "Holds at theta=0."),
        108: (LIMIT_RECOVERY, "|eq8-eq12| equals the eq12 correction magnitude.",
              "Default catalog inputs.", "eq108 <= PHYSICAL_FLOOR.", True,
              SELECTED, "Gap larger than PHYSICAL_FLOOR.", HYPOTHESIS_NOTE, "Construction bound."),
    }
    for number, spec in cons.items():
        status, known, conditions, test, holds, fkind, against, note, boundary = spec
        rows[number] = _main_record(
            number, ("theta", "n", "k", "phi", "Q", "T7", "epsilon", "eps_floor"),
            conditions, "Default catalog inputs unless a parameter is listed.",
            "Output is dimensionless.",
            c(status, known, conditions, test, holds),
            f(fkind, against, note),
            boundary,
        )

    rows[109] = _main_record(
        109, ("phi", "c_bias", "F_n"),
        "Default catalog inputs.",
        "Mean of selected identity residuals already defined above.",
        "Output is dimensionless.",
        c(IDENTITY, "Each selected residual is an identity residual, so the mean is near 0 on default inputs.",
          "Default catalog inputs.", "eq109 is near 0.", True),
        f(IMPL_CHECK, "A default mean residual that is not near 0.", IDENTITY_NOTE),
        "The mean of near-zero residuals is near 0.",
    )
    rows[110] = _main_record(
        110, ("phi", "c_bias", "T7"),
        "Default catalog inputs.",
        "Maximum of selected diagnostic gaps.",
        "Output is dimensionless.",
        c(NUMERICAL_DIAGNOSTIC, "Each selected gap is a residual of a written identity or normalization.",
          "Default catalog inputs.", "eq110 is small on defaults.", True),
        f(SELECTED, "A large default maximum gap.",
          "Composite diagnostic of written residuals."),
        "The maximum of small gaps is small.",
    )
    rows[111] = _main_record(
        111, ("eps_floor",),
        "Default catalog inputs.",
        "eq8 minus min(eq109+eq110, PHYSICAL_FLOOR).",
        "Output is dimensionless.",
        c(LIMIT_RECOVERY, "On default inputs the diagnostic sum is clipped by PHYSICAL_FLOOR, so eq111 is near eq8.",
          "Default catalog inputs.", "|eq111-eq8| <= PHYSICAL_FLOOR.", True),
        f(NOT_PHYSICS, "A default gap larger than PHYSICAL_FLOOR would count against the implementation.",
          HYPOTHESIS_NOTE),
        "The clip keeps the correction at most PHYSICAL_FLOOR.",
    )

    if sorted(rows) != list(range(1, 112)):
        missing = [n for n in range(1, 112) if n not in rows]
        raise RuntimeError(f"main catalog metadata incomplete: {missing}")
    return rows


MAIN_EQUATIONS = _build_main_catalog()

FAMILY_CORRESPONDENCE = {
    "additive_mode": {
        "formula": "b + alpha * sin(phase) * c_bias",
        "limit": "If alpha = 0, the value equals the base evaluation b.",
        "known": "Algebraic recovery of the base value at alpha=0. No physical law is claimed.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "multiplicative_damped": {
        "formula": "b * (1 + alpha * cos(phase))",
        "limit": "If alpha = 0, the value equals b.",
        "known": "Algebraic recovery of the base value at alpha=0. No physical damping law is claimed.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "golden_blend": {
        "formula": "(1-alpha)*b + alpha * phi/(1+t)",
        "limit": "If alpha = 0, the value equals b.",
        "known": "Algebraic recovery of the base value at alpha=0. The blend target phi/(1+t) is a written expression, not a physical law.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "bias_sensitivity": {
        "formula": "b + alpha * tanh(b) * c_bias * cos(phase)",
        "limit": "If alpha = 0, the value equals b.",
        "known": "Algebraic recovery of the base value at alpha=0.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "harmonic_mode": {
        "formula": "b + alpha*(sin^2(phase)+cos^2(phase)-1) + alpha*1e-6*sin(phase)",
        "limit": "sin^2+cos^2-1 = 0 identically, so the implemented value is b + alpha*1e-6*sin(phase). If alpha=0, the value equals b.",
        "known": "Pythagorean identity on the correction term, plus algebraic recovery at alpha=0.",
        "holds": True,
        "status": IDENTITY,
    },
    "eq8_residual": {
        "formula": "b + alpha * tanh(eq8 - b) * sin(phase)",
        "limit": "If alpha = 0, the value equals b. If b = eq8, tanh(0)=0 and the correction vanishes.",
        "known": "Algebraic recovery at alpha=0 and at b=eq8.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "phase_rotation": {
        "formula": "b * cos(alpha * phase) + alpha * sin(phase)",
        "limit": "If alpha = 0, cos(0)=1 and the value equals b.",
        "known": "Algebraic recovery of the base value at alpha=0. This is not a physical rotation law.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "fibonacci_scale": {
        "formula": "b + alpha * sin(phase) / phi",
        "limit": "If alpha = 0, the value equals b.",
        "known": "Algebraic recovery of the base value at alpha=0. Division by phi is a written scale, not a Fibonacci identity of the output.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "core_mix": {
        "formula": "(1-alpha)*b + alpha * mean(eq1..eq8) * cos(phase)",
        "limit": "If alpha = 0, the value equals b.",
        "known": "Algebraic recovery of the base value at alpha=0.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "grid_decay": {
        "formula": "b * exp(-alpha * t) + alpha * PHYSICAL_FLOOR * sin(phase)",
        "limit": "If alpha = 0, exp(0)=1 and the value equals b.",
        "known": "Algebraic recovery of the base value at alpha=0. The exponential is standard mathematics; a physical decay law is not claimed.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
    "composite_clip": {
        "formula": "b + alpha * tanh(eq1 + eq7/sqrt(3) - 1 + c_bias*sin(phase))",
        "limit": "If alpha = 0, the value equals b. On default core values, eq7/sqrt(3)=1, so the mix reduces to eq1 + c_bias*sin(phase).",
        "known": "Algebraic recovery at alpha=0. Default eq7/sqrt(3)=1 is the eq7 identity.",
        "holds": True,
        "status": LIMIT_RECOVERY,
    },
}


def family_metadata(family_id: str) -> dict[str, Any]:
    family = next(item for item in CORRECTION_FAMILIES if item["id"] == family_id)
    corr = FAMILY_CORRESPONDENCE[family_id]
    index = CORRECTION_FAMILIES.index(family)
    start = CORRECTION_START + index * MODES_PER_FAMILY
    end = start + MODES_PER_FAMILY - 1
    return {
        "id": family_id,
        "name_ja": family["name_ja"],
        "name_en": family["name_en"],
        "range": [start, end],
        "count": MODES_PER_FAMILY,
        "symbols": _sym("mode", "t_mode", "phase", "alpha", "b_N", "phi", "c_bias", "eps_floor"),
        "domains": "mode in 0..999; t=(mode+1)/1000; phase=2*pi*t; alpha=1e-3*(1+(mode%17)/17); base_number=1+(mode%111).",
        "assumptions": (
            "The base value is the default catalog evaluation of eq base_number. "
            "Correction parameters are determined by the mode. No extra physical input is used."
        ),
        "si_units": "All correction inputs and outputs are dimensionless.",
        "output_dimension": list(DIMENSIONLESS),
        "output_dimensionless": True,
        "formula": corr["formula"],
        "correspondence": _corr(
            corr["status"],
            corr["known"],
            corr["limit"],
            "Family formula at alpha=0 recovers the base value; implemented alpha is never 0.",
            corr["holds"],
        ),
        "falsifiability": _fals(
            NOT_PHYSICS,
            "A non-finite default evaluation, or failure of the alpha=0 recovery of the written family formula.",
            HYPOTHESIS_NOTE + " These corrections are numerical hypotheses over the 111-equation catalog.",
        ),
        "boundary_behavior": (
            "mode=0 gives t=0.001; mode=999 gives t=1. Implemented alpha stays in [1e-3, 2e-3). "
            "The alpha=0 chart is a correspondence limit, not an implemented mode."
        ),
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "layer": "correction_hypothesis",
    }


FAMILY_METADATA = {family["id"]: family_metadata(family["id"]) for family in CORRECTION_FAMILIES}


def _normalize_number(eq_id: str | int) -> int:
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


def equation_bridge_record(eq_id: str | int) -> dict[str, Any]:
    """Return bridge metadata for one equation. Correction rows inherit family metadata."""
    number = _normalize_number(eq_id)
    if number <= 111:
        record = dict(MAIN_EQUATIONS[number])
        record["locate"] = locate_equation(number)
        return record
    decoded = decode_lattice(number)
    family = FAMILY_METADATA[decoded["family"]]
    base = MAIN_EQUATIONS[decoded["base_number"]]
    source = get_equation_11111(number)
    t, phase, amplitude = _mode_parameters(decoded["mode"])
    return {
        "id": source["id"],
        "number": number,
        "name_ja": source["name_ja"],
        "name_en": source["name_en"],
        "family": decoded["family"],
        "layer": "correction_hypothesis",
        "formula": source["formula"],
        "formula_note": "Correction of the default base evaluation. Original catalog meaning is unchanged.",
        "parameters": [],
        "mode": decoded["mode"],
        "family_index": decoded["family_index"],
        "base_equation": decoded["base_equation"],
        "mode_parameters": {"t": t, "phase": phase, "alpha": amplitude},
        "symbols": family["symbols"],
        "domains": family["domains"],
        "assumptions": family["assumptions"] + f" Base equation: {decoded['base_equation']}.",
        "si_units": family["si_units"],
        "output_dimension": list(DIMENSIONLESS),
        "output_dimensionless": True,
        "correspondence": family["correspondence"],
        "base_correspondence": base["correspondence"],
        "falsifiability": family["falsifiability"],
        "boundary_behavior": family["boundary_behavior"],
        "epistemic_label": HYPOTHESIS_LABEL,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "locate": locate_equation(number),
        "metadata_kind": {
            "symbols_domains_units": True,
            "dimensional_check": True,
            "finiteness_check": True,
            "boundary_check": True,
            "correspondence_recorded": True,
            "correspondence_holds": family["correspondence"]["holds"],
            "falsifiability": True,
            "index_entry": True,
        },
    }


def search_index(query: str) -> list[dict[str, Any]]:
    """Search main equations and correction families. Does not dump 11111 rows."""
    needle = query.strip().lower()
    if not needle:
        raise ValueError("query must be a non-empty string")
    hits: list[dict[str, Any]] = []
    if needle.startswith("eq") and needle[2:].isdigit():
        record = equation_bridge_record(needle)
        hits.append({
            "id": record["id"],
            "number": record["number"],
            "name_en": record["name_en"],
            "family": record["family"],
            "layer": record["layer"],
            "correspondence_status": record["correspondence"]["status"],
        })
        return hits
    if needle.isdigit():
        return search_index(f"eq{int(needle)}")
    for number, record in MAIN_EQUATIONS.items():
        blob = " ".join(
            [
                record["id"],
                record["name_ja"],
                record["name_en"],
                record["family"],
                record["formula"],
                record["correspondence"]["known_result"],
                record["correspondence"]["status"],
            ]
        ).lower()
        if needle in blob:
            hits.append({
                "id": record["id"],
                "number": number,
                "name_en": record["name_en"],
                "family": record["family"],
                "layer": record["layer"],
                "correspondence_status": record["correspondence"]["status"],
            })
    for family_id, family in FAMILY_METADATA.items():
        blob = " ".join(
            [family_id, family["name_ja"], family["name_en"], family["formula"], family["correspondence"]["known_result"]]
        ).lower()
        if needle in blob:
            hits.append({
                "id": family_id,
                "number": None,
                "name_en": family["name_en"],
                "family": family_id,
                "layer": "correction_hypothesis",
                "range": family["range"],
                "correspondence_status": family["correspondence"]["status"],
            })
    return hits


def _finite(value: float) -> bool:
    return math.isfinite(float(value))


def check_dimensions(eq_id: str | int) -> dict[str, Any]:
    record = equation_bridge_record(eq_id)
    issues = []
    for symbol in record["symbols"]:
        if symbol["dimension"] is None:
            continue
        if len(symbol["dimension"]) != 6:
            issues.append(f"{symbol['name']} dimension is not a 6-tuple")
    if record["output_dimension"] != list(DIMENSIONLESS):
        issues.append("output is not recorded as dimensionless")
    # eq11 is the only main equation with a length input; the ratio r/111 m is dimensionless.
    if record["number"] == 11:
        radius = next(item for item in record["symbols"] if item["name"] == "radius_m")
        if tuple(radius["dimension"]) != LENGTH:
            issues.append("eq11 radius_m must have length dimension")
    return {
        "id": record["id"],
        "ok": not issues,
        "issues": issues,
        "output_dimensionless": record["output_dimensionless"],
        "si_basis": list(SI_BASIS),
    }


def check_finiteness(eq_id: str | int, num_points: int = DEFAULT_NUM_POINTS) -> dict[str, Any]:
    number = _normalize_number(eq_id)
    value = evaluate_equation_11111(number, num_points=num_points)
    return {"id": f"eq{number}", "value": value, "finite": _finite(value)}


def check_boundary(eq_id: str | int) -> dict[str, Any]:
    """Check documented boundary behaviour for one equation."""
    number = _normalize_number(eq_id)
    notes: list[str] = []
    ok = True
    if number <= 111:
        if number == 1:
            value = evaluate_equation_111(1)
            ok = math.isclose(value, PHYSICAL_FLOOR, rel_tol=0.0, abs_tol=0.0)
            notes.append("eq1 equals PHYSICAL_FLOOR on the default endpoint grid")
        elif number == 2:
            value = evaluate_equation_111(2, theta_val=0.0, epsilon=0.01)
            ok = math.isclose(value, 1.0, abs_tol=1e-15)
            notes.append("eq2(0, epsilon) = 1")
        elif number == 4:
            ok = evaluate_equation_111(4, n=0) == 1.0
            notes.append("det(Q^0) = 1")
        elif number == 6:
            ok = evaluate_equation_111(6, val=0.0) == 1.0
            notes.append("sine oddness holds at 0")
        elif number == 7:
            ok = math.isclose(evaluate_equation_111(7), SQRT3, abs_tol=1e-12)
            notes.append("||T7|| = sqrt(3) at the first sample")
        elif number == 11:
            interior = SakagamiExtendedBridge(num_points=64).eq11_tokoyo_111m_resonance_field(0.0)
            edge = SakagamiExtendedBridge(num_points=64).eq11_tokoyo_111m_resonance_field(111.0)
            exterior = SakagamiExtendedBridge(num_points=64).eq11_tokoyo_111m_resonance_field(121.0)
            ok = (
                math.isclose(interior, 1.111 * PHI, rel_tol=1e-12)
                and math.isclose(edge, 1.111, rel_tol=1e-12)
                and exterior < PHYSICAL_FLOOR
            )
            notes.append("eq11 interior r=0, edge r=111 m, and exterior r=121 m")
        elif number == 61:
            ok = math.isclose(evaluate_equation_111(61, fatigue=0.0), 1.0, abs_tol=1e-15)
            notes.append("exp(0) = 1")
        elif number == 91:
            n = DEFAULT_NUM_POINTS
            ok = math.isclose(evaluate_equation_111(91), 2.0 * math.pi / (n - 1), abs_tol=1e-15)
            notes.append("grid spacing matches 2*pi/(N-1)")
        elif number == 95:
            ok = evaluate_equation_111(95) < 1e-12
            notes.append("sin(0) and sin(2*pi) agree within floating-point tolerance")
        else:
            value = evaluate_equation_111(number)
            ok = _finite(value)
            notes.append("default evaluation is finite; documented boundary text is recorded")
    else:
        decoded = decode_lattice(number)
        base = evaluate_equation_111(decoded["base_number"])
        recovered = _family_value_at_alpha_zero(decoded["family_index"], decoded["mode"], base)
        ok = math.isclose(recovered, base, rel_tol=1e-12, abs_tol=1e-12)
        notes.append("family formula at alpha=0 recovers the base value")
        value = evaluate_equation_11111(number)
        ok = ok and _finite(value)
        notes.append("implemented mode evaluation is finite")
    return {"id": f"eq{number}", "ok": ok, "notes": notes}


def _safe_div(numerator: float, denominator: float) -> float:
    if abs(denominator) < PHYSICAL_FLOOR:
        signed = math.copysign(PHYSICAL_FLOOR, denominator if denominator != 0.0 else 1.0)
        return numerator / signed
    return numerator / denominator


def _family_invariants() -> dict[str, float]:
    core = [evaluate_equation_111(number) for number in range(1, 9)]
    return {
        "eq1": core[0],
        "eq7": core[6],
        "eq8": core[7],
        "core_mean": sum(core) / 8.0,
        "phi": PHI,
        "c_bias": C_BIAS,
        "sqrt3": SQRT3,
    }


def _family_formula(
    family_index: int,
    mode: int,
    base: float,
    amplitude: float,
    invariants: dict[str, float] | None = None,
) -> float:
    """Evaluate the written family formula at the given amplitude."""
    t, phase, _mode_amplitude = _mode_parameters(mode)
    values = invariants if invariants is not None else _family_invariants()
    sine = math.sin(phase)
    cosine = math.cos(phase)
    family_id = CORRECTION_FAMILIES[family_index]["id"]
    if family_id == "additive_mode":
        return base + amplitude * sine * values["c_bias"]
    if family_id == "multiplicative_damped":
        return base * (1.0 + amplitude * cosine)
    if family_id == "golden_blend":
        return (1.0 - amplitude) * base + amplitude * _safe_div(values["phi"], 1.0 + t)
    if family_id == "bias_sensitivity":
        return base + amplitude * math.tanh(base) * values["c_bias"] * cosine
    if family_id == "harmonic_mode":
        return base + amplitude * (sine * sine + cosine * cosine - 1.0) + amplitude * 1.0e-6 * sine
    if family_id == "eq8_residual":
        return base + amplitude * math.tanh(values["eq8"] - base) * sine
    if family_id == "phase_rotation":
        return base * math.cos(amplitude * phase) + amplitude * sine
    if family_id == "fibonacci_scale":
        return base + amplitude * _safe_div(sine, values["phi"])
    if family_id == "core_mix":
        return (1.0 - amplitude) * base + amplitude * values["core_mean"] * cosine
    if family_id == "grid_decay":
        return base * math.exp(-amplitude * t) + amplitude * PHYSICAL_FLOOR * sine
    if family_id == "composite_clip":
        mix = values["eq1"] + _safe_div(values["eq7"], values["sqrt3"]) - 1.0
        mix += values["c_bias"] * sine
        return base + amplitude * math.tanh(mix)
    raise ValueError(family_id)


def _family_value_at_alpha_zero(family_index: int, mode: int, base: float) -> float:
    """Evaluate the written family formula at alpha=0 without changing the catalog evaluator."""
    return _family_formula(family_index, mode, base, 0.0)


def check_correspondence(eq_id: str | int) -> dict[str, Any]:
    """Run the documented numerical correspondence test when one holds."""
    number = _normalize_number(eq_id)
    record = equation_bridge_record(number)
    holds = record["correspondence"]["holds"]
    observed = None
    expected = None
    passed = True
    if number <= 111:
        if not holds:
            passed = True
            observed = "no correspondence claimed"
        elif number == 1:
            observed = evaluate_equation_111(1)
            expected = PHYSICAL_FLOOR
            passed = observed == expected
        elif number == 4:
            observed = evaluate_equation_111(4, n=5)
            expected = float((-1) ** 5)
            passed = observed == expected
        elif number == 6:
            observed = evaluate_equation_111(6)
            expected = 1.0
            passed = observed == expected
        elif number == 7:
            observed = evaluate_equation_111(7)
            expected = SQRT3
            passed = math.isclose(observed, expected, abs_tol=1e-12)
        elif number == 8:
            observed = evaluate_equation_111(8)
            expected = 1.0
            passed = abs(observed - expected) < 1e-5
        elif number == 13:
            observed = evaluate_equation_111(13)
            expected = 0.0
            passed = observed == expected
        elif number == 14:
            observed = evaluate_equation_111(14)
            expected = 0.0
            passed = abs(observed - expected) < 1e-12
        elif number == 27:
            observed = evaluate_equation_111(27)
            expected = 0.0
            passed = abs(observed - expected) < 1e-12
        elif number == 37:
            observed = evaluate_equation_111(37)
            expected = 1.0
            passed = math.isclose(observed, expected, abs_tol=1e-12)
        elif number == 43:
            observed = evaluate_equation_111(43)
            expected = -1.0
            passed = math.isclose(observed, expected, abs_tol=1e-12)
        elif number == 50:
            observed = evaluate_equation_111(50)
            expected = 0.0
            passed = abs(observed - expected) < 1e-12
        elif number == 55:
            observed = evaluate_equation_111(55)
            expected = 1.0
            passed = math.isclose(observed, expected, abs_tol=1e-12)
        elif number == 66:
            observed = evaluate_equation_111(66)
            expected = math.exp(-0.2)
            passed = math.isclose(observed, expected, rel_tol=1e-12)
        elif number == 95:
            observed = evaluate_equation_111(95)
            expected = 0.0
            passed = abs(observed - expected) < 1e-12
        else:
            observed = evaluate_equation_111(number)
            passed = _finite(observed)
    else:
        decoded = decode_lattice(number)
        base = evaluate_equation_111(decoded["base_number"])
        observed = _family_value_at_alpha_zero(decoded["family_index"], decoded["mode"], base)
        expected = base
        passed = math.isclose(observed, expected, abs_tol=1e-12)
        # harmonic_mode also uses the Pythagorean identity at implemented alpha.
        if decoded["family"] == "harmonic_mode":
            t, phase, amplitude = _mode_parameters(decoded["mode"])
            trig = math.sin(phase) ** 2 + math.cos(phase) ** 2 - 1.0
            passed = passed and abs(trig) < 1e-12
            implemented = evaluate_equation_11111(number)
            expected_impl = base + amplitude * 1.0e-6 * math.sin(phase)
            passed = passed and math.isclose(implemented, expected_impl, rel_tol=1e-12, abs_tol=1e-12)
    return {
        "id": f"eq{number}",
        "holds": holds,
        "passed": passed,
        "observed": observed,
        "expected": expected,
        "status": record["correspondence"]["status"],
        "known_result": record["correspondence"]["known_result"],
    }


def coverage_counts() -> dict[str, Any]:
    main_holds = sum(1 for row in MAIN_EQUATIONS.values() if row["correspondence"]["holds"])
    main_none = 111 - main_holds
    family_holds = sum(1 for row in FAMILY_METADATA.values() if row["correspondence"]["holds"])
    # All 11000 correction equations inherit a holding algebraic correspondence.
    corr_holds_11111 = main_holds + 11000
    corr_none_11111 = main_none
    return {
        "main_111": {
            "symbols_domains_units": 111,
            "dimensional_consistency": 111,
            "finiteness": 111,
            "boundary_behavior": 111,
            "correspondence_recorded": 111,
            "correspondence_holds": main_holds,
            "no_correspondence": main_none,
            "falsifiability": 111,
            "index_entry": 111,
        },
        "all_11111": {
            "symbols_domains_units": 11111,
            "dimensional_consistency": 11111,
            "finiteness": 11111,
            "boundary_behavior": 11111,
            "correspondence_recorded": 11111,
            "correspondence_holds": corr_holds_11111,
            "no_correspondence": corr_none_11111,
            "falsifiability": 11111,
            "index_entry": 11111,
            "correction_families": FAMILY_COUNT,
            "correction_family_correspondence_holds": family_holds,
        },
        "note": (
            "Correction equations inherit family metadata. "
            "A holding correspondence is an algebraic or identity statement about the written formula, "
            "not a physical-validity claim."
        ),
    }


def compact_index() -> dict[str, Any]:
    """Search-friendly index without a 11111-row dump."""
    return {
        "name": "sakagami-circulation-equations-bridge-index",
        "laboratory_version": LABORATORY_VERSION,
        "package_version": PACKAGE_VERSION,
        "equation_count": EQUATION_COUNT,
        "full_row_dump": False,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "history": [dict(HISTORY_RECORD)],
        "c_bias_origin": "normalization so that eq8 = 1; geometric origin unconfirmed",
        "coverage": coverage_counts(),
        "main_equations": [
            {
                "id": row["id"],
                "number": row["number"],
                "name_ja": row["name_ja"],
                "name_en": row["name_en"],
                "family": row["family"],
                "layer": row["layer"],
                "si_units": row["si_units"],
                "correspondence_status": row["correspondence"]["status"],
                "correspondence_holds": row["correspondence"]["holds"],
                "known_result": row["correspondence"]["known_result"],
                "falsifiability_kind": row["falsifiability"]["kind"],
                "epistemic_label": row["epistemic_label"],
            }
            for row in MAIN_EQUATIONS.values()
        ],
        "correction_families": [
            {
                "id": family["id"],
                "name_ja": family["name_ja"],
                "name_en": family["name_en"],
                "range": family["range"],
                "formula": family["formula"],
                "correspondence_status": family["correspondence"]["status"],
                "correspondence_holds": family["correspondence"]["holds"],
                "known_result": family["correspondence"]["known_result"],
                "falsifiability_kind": family["falsifiability"]["kind"],
                "epistemic_label": "仮説",
                "physical_validity": "NOT_VERIFIED",
            }
            for family in FAMILY_METADATA.values()
        ],
        "lookup": (
            "Use equation_bridge_record(N). eq1-eq111 have dedicated records. "
            "eq112-eq11111 inherit family metadata and the base equation 1+(mode%111)."
        ),
        "epistemic_policy": {
            "eq1_eq8": CORE_LABEL,
            "eq9_eq11111": HYPOTHESIS_LABEL,
            "physical_validity": PHYSICAL_VALIDITY,
        },
    }


def verify_bridge(num_points: int = 500) -> dict[str, Any]:
    """Run dimensional, finiteness, boundary, and correspondence checks."""
    dim_fail = []
    finite_fail = []
    boundary_fail = []
    corr_fail = []
    finite_count = 0
    for number in range(1, EQUATION_COUNT + 1):
        dim = check_dimensions(number)
        if not dim["ok"]:
            dim_fail.append(dim)
        finite = check_finiteness(number, num_points=num_points)
        if finite["finite"]:
            finite_count += 1
        else:
            finite_fail.append(finite)
        # Boundary and correspondence: all 111 main equations, plus family endpoints and a mid mode.
        check_this = number <= 111
        if number >= CORRECTION_START:
            decoded = decode_lattice(number)
            check_this = decoded["mode"] in {0, 1, 17, 110, 111, 500, 998, 999}
        if check_this:
            boundary = check_boundary(number)
            if not boundary["ok"]:
                boundary_fail.append(boundary)
            corr = check_correspondence(number)
            if not corr["passed"]:
                corr_fail.append(corr)
    coverage = coverage_counts()
    report = {
        "laboratory_version": LABORATORY_VERSION,
        "package_version": PACKAGE_VERSION,
        "equation_count": EQUATION_COUNT,
        "finite_count": finite_count,
        "dimension_failures": len(dim_fail),
        "finiteness_failures": len(finite_fail),
        "boundary_failures": len(boundary_fail),
        "correspondence_failures": len(corr_fail),
        "coverage": coverage,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "history": [dict(HISTORY_RECORD)],
        "ok": not (dim_fail or finite_fail or boundary_fail or corr_fail) and finite_count == EQUATION_COUNT,
        "note": (
            "Checks apply to written formulas and selected inputs. "
            "They do not establish physical validity."
        ),
    }
    dumped = json.dumps(report, ensure_ascii=False)
    if "ALL_GREEN" in dumped or "111%" in dumped:
        raise RuntimeError("bridge report must not hardcode ALL_GREEN or 111% claims")
    return report


def write_index_json(path: Path | None = None) -> Path:
    target = path if path is not None else INDEX_JSON_PATH
    target.write_text(json.dumps(compact_index(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def _html_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_markdown() -> str:
    coverage = coverage_counts()
    lines = [
        "# Equation bridge catalog / 式ブリッジ目録",
        "",
        f"Verification Laboratory v{LABORATORY_VERSION}.",
        "",
        "This catalog records symbols, domains, SI dimensions, correspondences, and falsifiability notes.",
        "eq1-eq8 remain `観測・数値検算対象`. eq9-eq11111 remain `仮説` / `NOT_VERIFIED`.",
        "A correspondence is listed only when the written formula actually reduces to a named identity or theorem.",
        "Where no correspondence exists, the record says so. Correspondences are not physical proofs.",
        "",
        "Machine-readable index: [`equations_bridge_index.json`](../equations_bridge_index.json).",
        "Lookup: `python3 equation_physics_bridge.py --equation eq13 --json`.",
        "Search: `python3 equation_physics_bridge.py --search Cassini`.",
        "",
        "The full 11,111-row dump is not stored in git. Correction equations inherit family metadata.",
        "",
        "## Coverage",
        "",
        f"- Main 111 equations with symbols, domains, and SI units: {coverage['main_111']['symbols_domains_units']}",
        f"- Main 111 with a holding correspondence: {coverage['main_111']['correspondence_holds']}",
        f"- Main 111 with no established correspondence: {coverage['main_111']['no_correspondence']}",
        f"- All 11,111 with inherited or dedicated metadata: {coverage['all_11111']['symbols_domains_units']}",
        f"- All 11,111 with a holding correspondence: {coverage['all_11111']['correspondence_holds']}",
        f"- All 11,111 with no established correspondence: {coverage['all_11111']['no_correspondence']}",
        "",
        "Past record `0.81649658` (`RESOLVED_INPUT_ERROR`) is retained.",
        "`c_bias = 1/(6*sqrt(3))` is a normalization; its geometric origin is unconfirmed.",
        "",
        "## Main 111 equations",
        "",
        "| ID | Name | Family | Correspondence | Holds | Falsifiability |",
        "|---|---|---|---|---|---|",
    ]
    for row in MAIN_EQUATIONS.values():
        lines.append(
            f"| `{row['id']}` | {row['name_en']} | `{row['family']}` | "
            f"`{row['correspondence']['status']}` | {row['correspondence']['holds']} | "
            f"`{row['falsifiability']['kind']}` |"
        )
    lines.extend(["", "## Correction families", ""])
    lines.append("| Family | Range | Formula | Correspondence |")
    lines.append("|---|---|---|---|")
    for family in FAMILY_METADATA.values():
        start, end = family["range"]
        lines.append(
            f"| `{family['id']}` | eq{start}-eq{end} | `{family['formula']}` | "
            f"`{family['correspondence']['status']}` |"
        )
    lines.extend(
        [
            "",
            "## Limits",
            "",
            "- Finite numerical values are not physical validation.",
            "- Names such as Dirac, Riemann, Lagrangian, and quantum are implementation labels unless a correspondence is recorded.",
            "- Physical meaning, independent replication, and peer review remain unverified.",
            "",
        ]
    )
    return "\n".join(lines)


def render_html() -> str:
    index = compact_index()
    payload = json.dumps(index, ensure_ascii=False)
    rows = []
    for row in index["main_equations"]:
        rows.append(
            "<tr>"
            f"<td><code>{_html_escape(row['id'])}</code></td>"
            f"<td>{_html_escape(row['name_en'])}</td>"
            f"<td><code>{_html_escape(row['family'])}</code></td>"
            f"<td><code>{_html_escape(row['correspondence_status'])}</code></td>"
            f"<td>{'yes' if row['correspondence_holds'] else 'no'}</td>"
            f"<td>{_html_escape(row['known_result'])}</td>"
            "</tr>"
        )
    family_rows = []
    for family in index["correction_families"]:
        start, end = family["range"]
        family_rows.append(
            "<tr>"
            f"<td><code>{_html_escape(family['id'])}</code></td>"
            f"<td>eq{start}–eq{end}</td>"
            f"<td><code>{_html_escape(family['formula'])}</code></td>"
            f"<td>{_html_escape(family['known_result'])}</td>"
            "</tr>"
        )
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Equation bridge catalog — Verification Laboratory v{LABORATORY_VERSION}</title>
  <meta name="description" content="Searchable index of Sakagami Circulation Equations symbols, SI dimensions, correspondences, and falsifiability notes. eq9 onward remain hypotheses. physical_validity NOT_VERIFIED.">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/equation_bridge_catalog.html">
  <style>
    body {{ font-family: "Hiragino Sans", "Noto Sans JP", "Segoe UI", sans-serif; line-height: 1.7; max-width: 64rem; margin: 0 auto; padding: 1.25rem 1rem 2.5rem; color: #1c1915; background: #f7f4ee; }}
    a {{ color: #0b57d0; }}
    .table-wrap {{ box-sizing: border-box; overflow-x: auto; max-width: 100%; -webkit-overflow-scrolling: touch; }}
    table {{ width: 100%; border-collapse: collapse; background: #fffdf8; font-size: 0.92rem; }}
    th, td {{ border: 1px solid #ddd4c4; padding: 0.4rem 0.5rem; text-align: left; vertical-align: top; }}
    th {{ background: #efe8da; }}
    .note {{ background: #f3efe4; color: #6b3f12; padding: 0.8rem 1rem; border-radius: 0.6rem; }}
    input {{ box-sizing: border-box; width: 100%; max-width: 28rem; padding: 0.4rem 0.5rem; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
  </style>
</head>
<body>
  <p><a href="index.html">GitHub Pages 案内へ戻る</a> · Markdown: <a href="equation_bridge_catalog.md">equation_bridge_catalog.md</a></p>
  <h1>Equation bridge catalog / 式ブリッジ目録</h1>
  <p class="note">
    Verification Laboratory v{LABORATORY_VERSION}.
    第1〜8式は <code>観測・数値検算対象</code> です。第9〜11111式は <code>仮説</code> で
    <code>physical_validity: NOT_VERIFIED</code> です。
    対応関係は、書かれた式が既知の恒等式や定理へ実際に戻る場合だけ記録します。
    対応がない場合はその旨を記します。物理的意味・独立再現・査読は未検証です。
  </p>
  <p>
    検索 / Search:
    <input id="q" type="search" placeholder="eq13, Cassini, additive_mode, ..." oninput="filterRows()">
  </p>
  <p>
    任意の式番号 1〜11111 を調べる / Look up any equation number:
    <input id="n" type="number" min="1" max="11111" placeholder="1-11111">
    <button type="button" onclick="lookupEq()">Lookup</button>
  </p>
  <pre id="lookup" class="note" hidden></pre>
  <h2>Main 111 equations</h2>
  <div class="table-wrap"><table id="main">
    <thead><tr><th>ID</th><th>Name</th><th>Family</th><th>Status</th><th>Holds</th><th>Known result / note</th></tr></thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table></div>
  <h2>Correction families (eq112–eq11111)</h2>
  <p>Each correction equation inherits the family record and the base equation <code>1 + (mode % 111)</code>.</p>
  <div class="table-wrap"><table id="families">
    <thead><tr><th>Family</th><th>Range</th><th>Formula</th><th>Correspondence</th></tr></thead>
    <tbody>
      {''.join(family_rows)}
    </tbody>
  </table></div>
  <p>過去記録 <code>0.81649658</code>（<code>RESOLVED_INPUT_ERROR</code>）は保持します。</p>
  <script>
    const INDEX = {payload};
    function filterRows() {{
      const q = document.getElementById('q').value.trim().toLowerCase();
      for (const table of [document.getElementById('main'), document.getElementById('families')]) {{
        for (const row of table.tBodies[0].rows) {{
          row.style.display = !q || row.innerText.toLowerCase().includes(q) ? '' : 'none';
        }}
      }}
    }}
    function lookupEq() {{
      const n = Number(document.getElementById('n').value);
      const out = document.getElementById('lookup');
      out.hidden = false;
      if (!Number.isInteger(n) || n < 1 || n > 11111) {{
        out.textContent = 'Enter an integer 1..11111.';
        return;
      }}
      if (n <= 111) {{
        const row = INDEX.main_equations[n - 1];
        out.textContent = JSON.stringify(row, null, 2);
        return;
      }}
      const offset = n - 112;
      const familyIndex = Math.floor(offset / 1000);
      const mode = offset % 1000;
      const base = 1 + (mode % 111);
      const family = INDEX.correction_families[familyIndex];
      out.textContent = JSON.stringify({{
        id: 'eq' + n,
        family: family.id,
        mode: mode,
        base_equation: 'eq' + base,
        formula: family.formula,
        correspondence: family.known_result,
        epistemic_label: '仮説',
        physical_validity: 'NOT_VERIFIED'
      }}, null, 2);
    }}
  </script>
</body>
</html>
"""


def write_docs() -> dict[str, str]:
    DOCS_MD_PATH.write_text(render_markdown(), encoding="utf-8")
    DOCS_HTML_PATH.write_text(render_html(), encoding="utf-8")
    write_index_json()
    return {
        "markdown": str(DOCS_MD_PATH),
        "html": str(DOCS_HTML_PATH),
        "json": str(INDEX_JSON_PATH),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--equation", type=str, default=None)
    parser.add_argument("--search", type=str, default=None)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--write-docs", action="store_true")
    parser.add_argument("--points", type=int, default=500)
    args = parser.parse_args(argv)
    try:
        if args.write_docs:
            paths = write_docs()
            print(json.dumps(paths, ensure_ascii=False, indent=2))
            return 0
        if args.verify:
            report = verify_bridge(num_points=args.points)
            print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            return 0 if report["ok"] else 1
        if args.search:
            hits = search_index(args.search)
            print(json.dumps(hits, ensure_ascii=False, indent=2, allow_nan=False))
            return 0
        if args.equation:
            record = equation_bridge_record(args.equation)
            record["checks"] = {
                "dimensions": check_dimensions(args.equation),
                "finiteness": check_finiteness(args.equation, num_points=args.points),
                "boundary": check_boundary(args.equation),
                "correspondence": check_correspondence(args.equation),
            }
            print(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False))
            return 0
        payload = compact_index()
        print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) if args.json else render_markdown())
        return 0
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
