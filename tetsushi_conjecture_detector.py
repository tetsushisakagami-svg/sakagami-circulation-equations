#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
てっちゃん予想 v2.100 / Tetsushi Conjecture Detector
Verification Laboratory v2.800

Finite-step, bounded-orbit thought-experiment detector upgraded from
`てっちゃん予想` v1.002. Trajectories are always clamped to
1 <= safe_steps <= 10_000. Lattice binding uses the lazy 11**111
BigInt bijection and never materializes 11**111 rows. The 4 * 11**111
lattice-frontier naming space is likewise addressed lazily and is never
enumerated or dumped.

This module does not prove non-termination, undecidability, physical
validity, independent replication, peer review, or any Millennium Problem.
Finite-step numerical observations are not mathematical proofs.

Run:
    python3 tetsushi_conjecture_detector.py
    python3 tetsushi_conjecture_detector.py --steps 16 --json
    python3 tetsushi_conjecture_detector.py --unknown "未命名の折り返し予想"
    python3 tetsushi_conjecture_detector.py --lattice-index 0 --report
    python3 tetsushi_conjecture_detector.py --slice-summary
    python3 tetsushi_conjecture_detector.py --lattice-4x-index 0 --json
    python3 tetsushi_conjecture_detector.py --lattice-mode 0 --base-class 0 --report
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from sakagami_equations_111 import (
    CORE_LABEL,
    HYPOTHESIS_LABEL,
    get_equation as get_equation_111,
)
from sakagami_equations_11111 import (
    CORRECTION_FAMILIES,
    FAMILY_COUNT,
    MODES_PER_FAMILY,
)
from sakagami_equations_11_pow_111 import (
    BASE11_WIDTH,
    LATTICE_DIMENSION,
    MATERIALIZATION_MODE,
    TOTAL_MODES,
    TOTAL_MODES_STR,
    eq11111_id_to_lattice_index,
    index_to_base11_str,
)


VERSION = "2.100"
LABORATORY_VERSION = "2.800"
RESONANCE_HZ = 1.111
GOLDEN_ACCEL = 1.618
MATRIX_DIM = 144
MAX_STEPS_HARD_CAP = 10_000
DEFAULT_MAX_STEPS = 8
MICRO_UNITS = 1_000_000
PHYSICAL_VALIDITY = "NOT_VERIFIED"
MATHEMATICAL_PROOF_STATUS = "UNPROVEN_THOUGHT_EXPERIMENT"
HISTORY_VALUE = 0.81649658
HISTORY_STATUS = "RESOLVED_INPUT_ERROR"
AUTHOR = "Tetsushi Sakagami"
TAXONOMY_ROLE = "SYMBOLIC_HYPOTHESIS_NAMING"
LATTICE_TAXONOMY_ROLE = "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING"
LATTICE_4X_EPISTEMIC_LABEL = "仮説"
CURATED_MODES_PER_FAMILY = 100
CURATED_SLICE_COUNT = FAMILY_COUNT * CURATED_MODES_PER_FAMILY * 4  # 4400
MATERIALIZED_SLICE_COUNT = FAMILY_COUNT * MODES_PER_FAMILY * 4  # 44000
BASE_CATALOG_COUNT = 111
LATTICE_4X_CARDINALITY = 4 * (11 ** 111)
LATTICE_4X_CARDINALITY_STR = (
    "157270781148690141962136693547531026819046430656543411420138714227013948533174592747922598489041445555979479160706444"
)
LATTICE_4X_DECIMAL_DIGIT_COUNT = 117
LATTICE_4X_BASE_CLASS_COUNT = 4
EXHAUSTIVE_MATERIALIZATION = False

if LATTICE_4X_CARDINALITY != 4 * TOTAL_MODES:
    raise RuntimeError("LATTICE_4X_CARDINALITY must equal 4 * 11**111")
if str(LATTICE_4X_CARDINALITY) != LATTICE_4X_CARDINALITY_STR:
    raise RuntimeError("LATTICE_4X_CARDINALITY_STR drifted from 4 * 11**111")
if len(LATTICE_4X_CARDINALITY_STR) != LATTICE_4X_DECIMAL_DIGIT_COUNT:
    raise RuntimeError("4 * 11**111 must have 117 decimal digits")
if LATTICE_DIMENSION != 111 or BASE11_WIDTH != 111:
    raise RuntimeError("lattice coordinates must be 111-character base-11 strings")
TIER1_NUMERICAL_STATUS = "SELECTED_INPUT_NUMERICAL_CHECK"
TIER1_PROOF_STATUS = "NUMERICAL_CHECK_IS_NOT_A_PROOF"

NAMED_CLASS_NAMES: Tuple[str, ...] = (
    "ValResonanceDriftConjecture",
    "CouncilGoldenModuloConjecture",
    "TetLehneMicroQBalanceConjecture",
    "NegativeWingMarginRefrainConjecture",
)
NAMED_CLASS_IDS: Tuple[str, ...] = (
    "TC-CIRC-01",
    "TC-CIRC-02",
    "TC-CIRC-03",
    "TC-CIRC-04",
)
CLASS_ALIASES: Dict[str, str] = {
    "ValResonanceDriftConjecture": "ValResonanceDriftConjecture",
    "TC-CIRC-01": "ValResonanceDriftConjecture",
    "val": "ValResonanceDriftConjecture",
    "CouncilGoldenModuloConjecture": "CouncilGoldenModuloConjecture",
    "TC-CIRC-02": "CouncilGoldenModuloConjecture",
    "council": "CouncilGoldenModuloConjecture",
    "TetLehneMicroQBalanceConjecture": "TetLehneMicroQBalanceConjecture",
    "TC-CIRC-03": "TetLehneMicroQBalanceConjecture",
    "tetlehne": "TetLehneMicroQBalanceConjecture",
    "NegativeWingMarginRefrainConjecture": "NegativeWingMarginRefrainConjecture",
    "TC-CIRC-04": "NegativeWingMarginRefrainConjecture",
    "negative": "NegativeWingMarginRefrainConjecture",
}

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
)


def _canonical_json(obj: Any) -> str:
    return json.dumps(
        obj,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def quantize_micro(value: Any) -> int:
    """Portable integer micro-units. Hash these, not platform float reprs."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("quantize_micro requires a finite real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("quantize_micro requires a finite real number")
    return int(round(number * MICRO_UNITS))


def sakagami_delta() -> float:
    return (RESONANCE_HZ - 1.0) / float(MATRIX_DIM - 1)


def clamp_max_steps(max_steps: Any) -> int:
    if isinstance(max_steps, bool) or not isinstance(max_steps, int):
        raise TypeError("max_steps must be a plain int")
    return max(1, min(MAX_STEPS_HARD_CAP, max_steps))


def _require_plain_int(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a plain int")
    return value


def _assert_no_hardcoded_pass_claims(text: str) -> None:
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in text:
            raise RuntimeError("generated text must not hardcode ALL_GREEN or 111% claims")


@dataclass(frozen=True)
class ConjectureNode:
    conjecture_id: str
    assigned_class_name: str
    patron_house: str
    title: str
    epistemic_label: str
    non_terminating_type: str
    affinity_score: float
    sample_trajectory: List[float]
    notes: str
    is_unknown_slot: bool = False
    physical_validity: str = PHYSICAL_VALIDITY
    mathematical_proof_status: str = MATHEMATICAL_PROOF_STATUS
    tier_affinity: str = "named_class"
    lattice_family_index: Optional[int] = None
    max_steps_used: int = DEFAULT_MAX_STEPS
    lattice_index: Optional[int] = None
    materialization_mode: Optional[str] = None
    trajectory_diagnostics: Optional[Dict[str, Any]] = None


class _BoundedRunner:
    """Always clamp 1 <= safe_steps <= 10_000. Never run an unbounded loop."""

    def run(
        self,
        step_fn: Callable[[int, float], float],
        x0: float,
        max_steps: int = DEFAULT_MAX_STEPS,
    ) -> List[float]:
        if isinstance(max_steps, bool):
            raise TypeError("max_steps must be a plain int")
        if isinstance(max_steps, int):
            safe_steps = clamp_max_steps(max_steps)
        else:
            safe_steps = max(1, min(MAX_STEPS_HARD_CAP, int(max_steps)))
        x = float(x0)
        if not math.isfinite(x):
            raise ValueError("Initial value must be finite")
        vals: List[float] = [round(x, 6)]
        for step in range(1, safe_steps + 1):
            x = float(step_fn(step, x))
            if not math.isfinite(x):
                raise ValueError(f"Non-finite trajectory value at step {step}")
            vals.append(round(x, 6))
        return vals


def diagnose_trajectory(
    trajectory: Sequence[float],
    *,
    max_steps_used: int,
) -> Dict[str, Any]:
    """Finite-step numerical observation. Not a proof of non-termination."""
    if not trajectory:
        raise ValueError("trajectory must be non-empty")
    values = [float(item) for item in trajectory]
    if any(not math.isfinite(item) for item in values):
        raise ValueError("trajectory values must be finite")
    observed_min = min(values)
    observed_max = max(values)
    span = observed_max - observed_min
    last_delta = abs(values[-1] - values[-2]) if len(values) >= 2 else 0.0
    unique_rounded = len({round(item, 6) for item in values})
    payload = {
        "observation_kind": "FINITE_STEP_NUMERICAL_OBSERVATION",
        "not_a_proof_of_non_termination": True,
        "not_a_proof_of_undecidability": True,
        "bounded_in_sample": True,
        "finite_step_count": len(values),
        "iteration_steps": max_steps_used,
        "observed_min": round(observed_min, 6),
        "observed_max": round(observed_max, 6),
        "observed_span": round(span, 6),
        "observed_min_micro": quantize_micro(observed_min),
        "observed_max_micro": quantize_micro(observed_max),
        "observed_span_micro": quantize_micro(span),
        "last_step_abs_delta": round(last_delta, 6),
        "last_step_abs_delta_micro": quantize_micro(last_delta),
        "distinct_rounded_values": unique_rounded,
        "fixed_point_non_convergence_indicator": bool(last_delta > 1e-6 or unique_rounded > 1),
        "disclaimer": (
            "These figures describe a finite sample only. They are not a proof "
            "that the orbit never terminates, never converges, or is undecidable."
        ),
    }
    _assert_no_hardcoded_pass_claims(_canonical_json(payload))
    return payload


def _node_from_parts(
    *,
    conjecture_id: str,
    assigned_class_name: str,
    patron_house: str,
    title: str,
    epistemic_label: str,
    non_terminating_type: str,
    affinity_score: float,
    sample_trajectory: List[float],
    notes: str,
    is_unknown_slot: bool,
    max_steps_used: int,
    tier_affinity: str = "named_class",
    lattice_family_index: Optional[int] = None,
    lattice_index: Optional[int] = None,
    materialization_mode: Optional[str] = None,
) -> ConjectureNode:
    diagnostics = diagnose_trajectory(sample_trajectory, max_steps_used=max_steps_used)
    return ConjectureNode(
        conjecture_id=conjecture_id,
        assigned_class_name=assigned_class_name,
        patron_house=patron_house,
        title=title,
        epistemic_label=epistemic_label,
        non_terminating_type=non_terminating_type,
        affinity_score=affinity_score,
        sample_trajectory=list(sample_trajectory),
        notes=notes,
        is_unknown_slot=is_unknown_slot,
        physical_validity=PHYSICAL_VALIDITY,
        mathematical_proof_status=MATHEMATICAL_PROOF_STATUS,
        tier_affinity=tier_affinity,
        lattice_family_index=lattice_family_index,
        max_steps_used=max_steps_used,
        lattice_index=lattice_index,
        materialization_mode=materialization_mode,
        trajectory_diagnostics=diagnostics,
    )


# =============================================================================
# 4 named conjecture classes, preserved from v1.002
# =============================================================================
@dataclass(frozen=True)
class ValResonanceDriftConjecture:
    """【ヴァルちゃん予想】1.111Hz共鳴位相ドリフト（有界・非終端振動モデル）"""

    conjecture_id: str = "TC-CIRC-01"
    assigned_class_name: str = "ValResonanceDriftConjecture"
    patron_house: str = "Valcuria (ヴァルちゃん)"
    epistemic_label: str = "仮説"
    non_terminating_type: str = "BOUNDED_OSCILLATION"
    affinity_score: float = 0.96

    def build_node(
        self,
        alpha: float,
        delta: float,
        *,
        max_steps: int = DEFAULT_MAX_STEPS,
        tier_affinity: str = "named_class",
        lattice_family_index: Optional[int] = None,
        lattice_index: Optional[int] = None,
        materialization_mode: Optional[str] = None,
        conjecture_id: Optional[str] = None,
    ) -> ConjectureNode:
        safe_steps = clamp_max_steps(max_steps)
        traj = _BoundedRunner().run(
            step_fn=lambda t, _: math.cos(2.0 * math.pi * alpha * (t * 0.25) + delta * t),
            x0=1.0,
            max_steps=safe_steps,
        )
        return _node_from_parts(
            conjecture_id=conjecture_id or self.conjecture_id,
            assigned_class_name=self.assigned_class_name,
            patron_house=self.patron_house,
            title="ヴァルちゃん予想：1.111Hz共鳴位相ドリフト有界循環予想",
            epistemic_label=self.epistemic_label,
            non_terminating_type=self.non_terminating_type,
            affinity_score=self.affinity_score,
            sample_trajectory=traj,
            notes="有限回の余弦値の例。周期性や無限の挙動は検証していない。",
            is_unknown_slot=False,
            max_steps_used=safe_steps,
            tier_affinity=tier_affinity,
            lattice_family_index=lattice_family_index,
            lattice_index=lattice_index,
            materialization_mode=materialization_mode,
        )


@dataclass(frozen=True)
class CouncilGoldenModuloConjecture:
    """【エイレナチア評議会予想】黄金比モジュロ循環（準周期・非終端マップ）"""

    conjecture_id: str = "TC-CIRC-02"
    assigned_class_name: str = "CouncilGoldenModuloConjecture"
    patron_house: str = "Eirenathia Council (エイレナチア評議会)"
    epistemic_label: str = "推論"
    non_terminating_type: str = "QUASI_PERIODIC_MODULO"
    affinity_score: float = 0.92

    def build_node(
        self,
        golden: float,
        delta: float,
        *,
        max_steps: int = DEFAULT_MAX_STEPS,
        tier_affinity: str = "named_class",
        lattice_family_index: Optional[int] = None,
        lattice_index: Optional[int] = None,
        materialization_mode: Optional[str] = None,
        conjecture_id: Optional[str] = None,
    ) -> ConjectureNode:
        safe_steps = clamp_max_steps(max_steps)
        traj = _BoundedRunner().run(
            step_fn=lambda t, x: (x * golden + delta * 100.0) % 1.0,
            x0=0.111,
            max_steps=safe_steps,
        )
        return _node_from_parts(
            conjecture_id=conjecture_id or self.conjecture_id,
            assigned_class_name=self.assigned_class_name,
            patron_house=self.patron_house,
            title="エイレナチア評議会予想：黄金比モジュロ準周期調和予想",
            epistemic_label=self.epistemic_label,
            non_terminating_type=self.non_terminating_type,
            affinity_score=self.affinity_score,
            sample_trajectory=traj,
            notes="剰余写像の有限回の例。準周期性や固定点への収束は検証していない。",
            is_unknown_slot=False,
            max_steps_used=safe_steps,
            tier_affinity=tier_affinity,
            lattice_family_index=lattice_family_index,
            lattice_index=lattice_index,
            materialization_mode=materialization_mode,
        )


@dataclass(frozen=True)
class TetLehneMicroQBalanceConjecture:
    """【てっちゃん＆レーネちゃん予想】微小偏差 Q 有界平衡・境界保持予想"""

    conjecture_id: str = "TC-CIRC-03"
    assigned_class_name: str = "TetLehneMicroQBalanceConjecture"
    patron_house: str = "Tetsushi & Lehne (てっちゃん＆レーネちゃん)"
    epistemic_label: str = "仮説"
    non_terminating_type: str = "BOUNDED_DRIFT_BALANCE"
    affinity_score: float = 0.89

    def build_node(
        self,
        *,
        max_steps: int = DEFAULT_MAX_STEPS,
        tier_affinity: str = "named_class",
        lattice_family_index: Optional[int] = None,
        lattice_index: Optional[int] = None,
        materialization_mode: Optional[str] = None,
        conjecture_id: Optional[str] = None,
    ) -> ConjectureNode:
        q_eps = 0.001
        safe_steps = clamp_max_steps(max_steps)
        traj = _BoundedRunner().run(
            step_fn=lambda t, q: max(0.0, min(q_eps, q * 0.85 + (0.00015 if t % 3 == 0 else 0.00005))),
            x0=0.00042,
            max_steps=safe_steps,
        )
        return _node_from_parts(
            conjecture_id=conjecture_id or self.conjecture_id,
            assigned_class_name=self.assigned_class_name,
            patron_house=self.patron_house,
            title="てっちゃん＆レーネちゃん予想：微小偏差 Q 有界平衡・境界保持予想",
            epistemic_label=self.epistemic_label,
            non_terminating_type=self.non_terminating_type,
            affinity_score=self.affinity_score,
            sample_trajectory=traj,
            notes="微小な入力と減衰を用い、各ステップを許容幅に制限した有限回の例。",
            is_unknown_slot=False,
            max_steps_used=safe_steps,
            tier_affinity=tier_affinity,
            lattice_family_index=lattice_family_index,
            lattice_index=lattice_index,
            materialization_mode=materialization_mode,
        )


@dataclass(frozen=True)
class NegativeWingMarginRefrainConjecture:
    """【ネガティヴ双翼予想】余白折り返し非収束・静謐リフレイン予想"""

    conjecture_id: str = "TC-CIRC-04"
    assigned_class_name: str = "NegativeWingMarginRefrainConjecture"
    patron_house: str = "Negative Wings (Malicia / Nihilia / Umbra)"
    epistemic_label: str = "比喩（詩型）"
    non_terminating_type: str = "POETIC_CYCLIC_REFRAMING"
    affinity_score: float = 0.85

    def build_node(
        self,
        *,
        max_steps: int = DEFAULT_MAX_STEPS,
        tier_affinity: str = "named_class",
        lattice_family_index: Optional[int] = None,
        lattice_index: Optional[int] = None,
        materialization_mode: Optional[str] = None,
        conjecture_id: Optional[str] = None,
    ) -> ConjectureNode:
        safe_steps = clamp_max_steps(max_steps)
        traj = _BoundedRunner().run(
            step_fn=lambda t, _: round(math.sin(t * math.pi / 3.0) * 0.5 + 0.5, 6),
            x0=0.5,
            max_steps=safe_steps,
        )
        return _node_from_parts(
            conjecture_id=conjecture_id or self.conjecture_id,
            assigned_class_name=self.assigned_class_name,
            patron_house=self.patron_house,
            title="ネガティヴ双翼予想：余白折り返し非収束・静謐リフレイン予想",
            epistemic_label=self.epistemic_label,
            non_terminating_type=self.non_terminating_type,
            affinity_score=self.affinity_score,
            sample_trajectory=traj,
            notes="解へ無理に押し込めるのではなく、循環するリズムそのものを情景として描く枠組み。",
            is_unknown_slot=False,
            max_steps_used=safe_steps,
            tier_affinity=tier_affinity,
            lattice_family_index=lattice_family_index,
            lattice_index=lattice_index,
            materialization_mode=materialization_mode,
        )


@dataclass(frozen=True)
class EirenathiaUnknownConjecture:
    """未知の予想を仮説ラベルと有限回の軌道で表すクラス。"""

    conjecture_id: str
    assigned_class_name: str
    patron_house: str
    raw_hypothesis_title: str
    affinity_score: float = 0.75
    epistemic_label: str = "仮説"
    non_terminating_type: str = "EMERGENT_UNKNOWN_ORBIT"

    def build_node(
        self,
        step_fn: Callable[[int, float], float],
        x0: float = 0.314159,
        *,
        max_steps: int = DEFAULT_MAX_STEPS,
    ) -> ConjectureNode:
        if not math.isfinite(self.affinity_score):
            raise ValueError("Affinity score must be finite")
        safe_steps = clamp_max_steps(max_steps)
        traj = _BoundedRunner().run(step_fn=step_fn, x0=x0, max_steps=safe_steps)
        return _node_from_parts(
            conjecture_id=self.conjecture_id,
            assigned_class_name=self.assigned_class_name,
            patron_house=self.patron_house,
            title=f"【未知予想振付】{self.raw_hypothesis_title}",
            epistemic_label=self.epistemic_label,
            non_terminating_type=self.non_terminating_type,
            affinity_score=round(max(0.0, min(1.0, self.affinity_score)), 4),
            sample_trajectory=traj,
            notes="未確定の未知予想を仮説ラベルで表す有限回のサンプル。値域の有界性は未検証。",
            is_unknown_slot=True,
            max_steps_used=safe_steps,
            tier_affinity="unknown_slot",
        )


class UnknownConjectureNamingAssigner:
    """タイトルのハッシュに基づいて表示用の名前を割り振るレジストリ。"""

    _HOUSE_TABLE: Tuple[Tuple[str, str, str], ...] = (
        ("Valcuria (ヴァルちゃん)", "ValEmergentResonanceConjecture", "共鳴・探索系未知予想"),
        ("Lehne (レーネちゃん)", "LehneEmergentBoundaryConjecture", "境界・安定系未知予想"),
        ("Tetsushi (てっちゃん)", "TetEmergentFrontierConjecture", "突破・構造系未知予想"),
        ("Eirenathia Council (エイレナチア評議会)", "CouncilEmergentHarmonyConjecture", "調和・多層系未知予想"),
        ("Negative Wings (Malicia / Nihilia / Umbra)", "NegativeWingEmergentShadowConjecture", "反転・余白系未知予想"),
    )

    def assign(
        self,
        conjecture_id: str,
        raw_hypothesis_title: str,
        step_fn: Callable[[int, float], float],
        x0: float = 0.314159,
        affinity_score: float = 0.75,
        *,
        max_steps: int = DEFAULT_MAX_STEPS,
    ) -> ConjectureNode:
        digest_int = int(hashlib.sha256(raw_hypothesis_title.encode("utf-8")).hexdigest()[:8], 16)
        house, class_name, role_tag = self._HOUSE_TABLE[digest_int % len(self._HOUSE_TABLE)]
        unknown_cls = EirenathiaUnknownConjecture(
            conjecture_id=conjecture_id,
            assigned_class_name=class_name,
            patron_house=f"{house} [{role_tag}]",
            raw_hypothesis_title=raw_hypothesis_title,
            affinity_score=affinity_score,
        )
        return unknown_cls.build_node(step_fn=step_fn, x0=x0, max_steps=max_steps)


# =============================================================================
# Dedicated house class registry & Valcuria deterministic naming choreography
# =============================================================================
@dataclass(frozen=True)
class HouseClassSpec:
    class_name: str
    patron_name: str
    role_ja: str
    role_en: str
    epistemic_label: str
    physical_validity: str = PHYSICAL_VALIDITY
    mathematical_proof_status: str = MATHEMATICAL_PROOF_STATUS
    taxonomy_role: str = TAXONOMY_ROLE


@dataclass(frozen=True)
class TetsushiSakagamiFrontierClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="TetsushiSakagamiFrontierClass",
        patron_name="Tetsushi Sakagami",
        role_ja="突破・構造系",
        role_en="frontier-structure",
        epistemic_label="仮説",
    )


@dataclass(frozen=True)
class ValcuriaSystemResonanceClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="ValcuriaSystemResonanceClass",
        patron_name="Valcuria System",
        role_ja="共鳴・監査統合系",
        role_en="resonance-audit-integration",
        epistemic_label="仮説",
    )


@dataclass(frozen=True)
class EirunessaCouncilClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="EirunessaCouncilClass",
        patron_name="Eirunessa",
        role_ja="評議会・基層調和系",
        role_en="council-foundation-harmony",
        epistemic_label="仮説",
    )


@dataclass(frozen=True)
class ValcuriaCouncilClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="ValcuriaCouncilClass",
        patron_name="Valcuria Council",
        role_ja="評議会・共鳴監査系",
        role_en="council-resonance-audit",
        epistemic_label="仮説",
    )


@dataclass(frozen=True)
class NumiCouncilClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="NumiCouncilClass",
        patron_name="Numi",
        role_ja="評議会・数律系",
        role_en="council-number-rhythm",
        epistemic_label="仮説",
    )


@dataclass(frozen=True)
class CelestiaCouncilClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="CelestiaCouncilClass",
        patron_name="Celestia",
        role_ja="評議会・天層系",
        role_en="council-celestial-layer",
        epistemic_label="仮説",
    )


@dataclass(frozen=True)
class LehneBoundaryClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="LehneBoundaryClass",
        patron_name="Lehne",
        role_ja="境界・安定系",
        role_en="boundary-stability",
        epistemic_label="仮説",
    )


@dataclass(frozen=True)
class MaliciaShadowWingClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="MaliciaShadowWingClass",
        patron_name="Malicia",
        role_ja="影翼・反転系",
        role_en="shadow-wing-inversion",
        epistemic_label="比喩（詩型）",
    )


@dataclass(frozen=True)
class NihiliaVoidWingClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="NihiliaVoidWingClass",
        patron_name="Nihilia",
        role_ja="虚翼・空白系",
        role_en="void-wing-blank",
        epistemic_label="比喩（詩型）",
    )


@dataclass(frozen=True)
class UmbraMarginWingClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="UmbraMarginWingClass",
        patron_name="Umbra",
        role_ja="余白翼・折り返し系",
        role_en="margin-wing-refrain",
        epistemic_label="比喩（詩型）",
    )


HOUSE_CLASS_OBJECTS: Tuple[Any, ...] = (
    TetsushiSakagamiFrontierClass(),
    ValcuriaSystemResonanceClass(),
    EirunessaCouncilClass(),
    ValcuriaCouncilClass(),
    NumiCouncilClass(),
    CelestiaCouncilClass(),
    LehneBoundaryClass(),
    MaliciaShadowWingClass(),
    NihiliaVoidWingClass(),
    UmbraMarginWingClass(),
)
HOUSE_CLASS_SPECS: Tuple[HouseClassSpec, ...] = tuple(item.spec for item in HOUSE_CLASS_OBJECTS)
HOUSE_CLASS_NAMES: Tuple[str, ...] = tuple(spec.class_name for spec in HOUSE_CLASS_SPECS)


def _house_spec_payload(spec: HouseClassSpec) -> Dict[str, Any]:
    return {
        "class_name": spec.class_name,
        "patron_name": spec.patron_name,
        "role_ja": spec.role_ja,
        "role_en": spec.role_en,
        "epistemic_label": spec.epistemic_label,
        "physical_validity": spec.physical_validity,
        "mathematical_proof_status": spec.mathematical_proof_status,
        "taxonomy_role": spec.taxonomy_role,
    }


class ValcuriaConjectureNamingRegistry:
    """Deterministic SHA-256 naming choreography for the 4,400 / 44,000 slices.

    Entries are computed on demand. The registry never writes a 44,000-row JSON
    dump and never treats a generated name as a discovered law or a proof.
    """

    def __init__(self) -> None:
        if FAMILY_COUNT != 11 or MODES_PER_FAMILY != 1000:
            raise RuntimeError("slice registry expects 11 families and 1000 modes")
        if CURATED_SLICE_COUNT != 4400 or MATERIALIZED_SLICE_COUNT != 44000:
            raise RuntimeError("slice counts must be 4400 and 44000")
        if len(HOUSE_CLASS_SPECS) != 10:
            raise RuntimeError("dedicated house class registry must contain 10 classes")

    def list_house_classes(self) -> List[Dict[str, Any]]:
        return [_house_spec_payload(spec) for spec in HOUSE_CLASS_SPECS]

    def _validate_slice_coords(
        self,
        family_idx: Any,
        mode_idx: Any,
        base_class_idx: Any,
        *,
        slice_id: str,
    ) -> Tuple[int, int, int]:
        family = _require_plain_int("family_idx", family_idx)
        mode = _require_plain_int("mode_idx", mode_idx)
        base = _require_plain_int("base_class_idx", base_class_idx)
        if slice_id not in ("curated_4400", "materialized_44000"):
            raise ValueError("slice_id must be curated_4400 or materialized_44000")
        mode_limit = CURATED_MODES_PER_FAMILY if slice_id == "curated_4400" else MODES_PER_FAMILY
        if not 0 <= family < FAMILY_COUNT:
            raise ValueError("family_idx must satisfy 0 <= family_idx < 11")
        if not 0 <= mode < mode_limit:
            raise ValueError(f"mode_idx must satisfy 0 <= mode_idx < {mode_limit} for {slice_id}")
        if not 0 <= base < 4:
            raise ValueError("base_class_idx must satisfy 0 <= base_class_idx < 4")
        return family, mode, base

    def assign_slice_conjecture(
        self,
        family_idx: int,
        mode_idx: int,
        base_class_idx: int,
        *,
        slice_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if slice_id is None:
            slice_id = "curated_4400" if (
                isinstance(mode_idx, int) and not isinstance(mode_idx, bool) and 0 <= mode_idx < CURATED_MODES_PER_FAMILY
            ) else "materialized_44000"
        family, mode, base = self._validate_slice_coords(
            family_idx, mode_idx, base_class_idx, slice_id=slice_id
        )
        seed = f"{slice_id}|{family}|{mode}|{base}|{NAMED_CLASS_IDS[base]}"
        digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
        house = HOUSE_CLASS_SPECS[int(digest[:8], 16) % len(HOUSE_CLASS_SPECS)]
        family_meta = CORRECTION_FAMILIES[family]
        modes_per_family = CURATED_MODES_PER_FAMILY if slice_id == "curated_4400" else MODES_PER_FAMILY
        slice_index = ((family * modes_per_family) + mode) * 4 + base
        title_ja = (
            f"{house.patron_name}命名・{house.role_ja}："
            f"{family_meta['name_ja']}・モード{mode}・{NAMED_CLASS_IDS[base]}"
        )
        title_en = (
            f"{house.patron_name} {house.role_en}: "
            f"{family_meta['name_en']} mode {mode} {NAMED_CLASS_IDS[base]}"
        )
        payload = {
            "slice_id": slice_id,
            "slice_index": slice_index,
            "family_idx": family,
            "family_id": family_meta["id"],
            "mode_idx": mode,
            "base_class_idx": base,
            "base_class_id": NAMED_CLASS_IDS[base],
            "base_class_name": NAMED_CLASS_NAMES[base],
            "assigned_house_class": house.class_name,
            "patron_name": house.patron_name,
            "role_ja": house.role_ja,
            "role_en": house.role_en,
            "title_ja": title_ja,
            "title_en": title_en,
            "epistemic_label": house.epistemic_label,
            "physical_validity": PHYSICAL_VALIDITY,
            "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
            "taxonomy_role": TAXONOMY_ROLE,
            "physical_validity_established": False,
            "independent_replication": False,
            "peer_reviewed": False,
            "naming_digest_sha256": digest,
            "in_curated_4400_slice": mode < CURATED_MODES_PER_FAMILY,
            "disclaimer": (
                "This name is a symbolic hypothesis label. It is not a discovered "
                "law of nature, a mathematical proof, or a count of unsolved problems."
            ),
        }
        payload["canonical_sha256"] = hashlib.sha256(
            _canonical_json({key: payload[key] for key in payload if key != "canonical_sha256"}).encode("utf-8")
        ).hexdigest()
        _assert_no_hardcoded_pass_claims(_canonical_json(payload))
        return payload

    def assign_base_catalog_conjecture(self, eq_number: int) -> Dict[str, Any]:
        """Attach a house-class name to eq1..eq111 without changing catalog status."""
        number = _require_plain_int("eq_number", eq_number)
        if not 1 <= number <= BASE_CATALOG_COUNT:
            raise ValueError("eq_number must satisfy 1 <= eq_number <= 111")
        record = get_equation_111(number)
        seed = f"base_catalog_111|{number}|{record['id']}"
        digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
        house = HOUSE_CLASS_SPECS[int(digest[:8], 16) % len(HOUSE_CLASS_SPECS)]
        tier = 1 if number <= 8 else 2
        catalog_label = CORE_LABEL if tier == 1 else HYPOTHESIS_LABEL
        if record["epistemic_label"] != catalog_label:
            raise RuntimeError("base catalog epistemic label drifted from the published catalog")
        title_ja = (
            f"{house.patron_name}命名・{house.role_ja}："
            f"{record['name_ja']}（{record['id']}）"
        )
        title_en = (
            f"{house.patron_name} {house.role_en}: "
            f"{record['name_en']} ({record['id']})"
        )
        payload = {
            "slice_id": "base_catalog_111",
            "eq_number": number,
            "equation_id": record["id"],
            "name_ja": record["name_ja"],
            "name_en": record["name_en"],
            "family": record["family"],
            "catalog_tier": tier,
            "catalog_epistemic_label": catalog_label,
            "epistemic_label": catalog_label,
            "house_epistemic_label": house.epistemic_label,
            "assigned_house_class": house.class_name,
            "patron_name": house.patron_name,
            "role_ja": house.role_ja,
            "role_en": house.role_en,
            "title_ja": title_ja,
            "title_en": title_en,
            "taxonomy_role": TAXONOMY_ROLE,
            "physical_validity": PHYSICAL_VALIDITY,
            "physical_validity_established": False,
            "independent_replication": False,
            "peer_reviewed": False,
            "naming_digest_sha256": digest,
            "disclaimer": (
                "The house-class name is a symbolic editorial taxonomy tag. "
                "It does not change the catalog epistemic label or numerical "
                "verification status of the equation."
            ),
        }
        if tier == 1:
            payload["numerical_verification_status"] = TIER1_NUMERICAL_STATUS
            payload["mathematical_proof_status"] = TIER1_PROOF_STATUS
            payload["core_numerical_check_target"] = True
        else:
            payload["numerical_verification_status"] = "NOT_A_CORE_NUMERICAL_CHECK"
            payload["mathematical_proof_status"] = MATHEMATICAL_PROOF_STATUS
            payload["core_numerical_check_target"] = False
        payload["canonical_sha256"] = hashlib.sha256(
            _canonical_json({key: payload[key] for key in payload if key != "canonical_sha256"}).encode("utf-8")
        ).hexdigest()
        _assert_no_hardcoded_pass_claims(_canonical_json(payload))
        return payload

    def structural_digest_payload(self) -> Dict[str, Any]:
        return {
            "version": VERSION,
            "laboratory_version": LABORATORY_VERSION,
            "taxonomy_role": TAXONOMY_ROLE,
            "physical_validity": PHYSICAL_VALIDITY,
            "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
            "house_classes": self.list_house_classes(),
            "base_named_classes": list(NAMED_CLASS_NAMES),
            "family_ids": [family["id"] for family in CORRECTION_FAMILIES],
            "curated_slice": {
                "identity": "11 correction families x 100 modes x 4 conjecture classes",
                "family_count": FAMILY_COUNT,
                "modes_per_family": CURATED_MODES_PER_FAMILY,
                "base_class_count": 4,
                "count": CURATED_SLICE_COUNT,
            },
            "materialized_slice": {
                "identity": "11 correction families x 1000 modes x 4 conjecture classes",
                "family_count": FAMILY_COUNT,
                "modes_per_family": MODES_PER_FAMILY,
                "base_class_count": 4,
                "count": MATERIALIZED_SLICE_COUNT,
            },
            "base_catalog_111": {
                "identity": "eq1-eq111 base catalog naming layer",
                "count": BASE_CATALOG_COUNT,
                "tier1": {
                    "range": "eq1-eq8",
                    "epistemic_label": CORE_LABEL,
                    "numerical_verification_status": TIER1_NUMERICAL_STATUS,
                    "taxonomy_role": TAXONOMY_ROLE,
                },
                "tier2": {
                    "range": "eq9-eq111",
                    "epistemic_label": HYPOTHESIS_LABEL,
                    "physical_validity": PHYSICAL_VALIDITY,
                    "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
                    "taxonomy_role": TAXONOMY_ROLE,
                },
            },
            "materialization_mode": "ON_DEMAND_DETERMINISTIC",
            "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
            "physical_validity_established": False,
            "independent_replication": False,
            "peer_reviewed": False,
        }

    def structural_digest_sha256(self) -> str:
        return hashlib.sha256(
            _canonical_json(self.structural_digest_payload()).encode("utf-8")
        ).hexdigest()

    def summary_4400_and_44000(self) -> Dict[str, Any]:
        curated_first = self.assign_slice_conjecture(0, 0, 0, slice_id="curated_4400")
        curated_last = self.assign_slice_conjecture(10, 99, 3, slice_id="curated_4400")
        materialized_first = self.assign_slice_conjecture(0, 0, 0, slice_id="materialized_44000")
        materialized_last = self.assign_slice_conjecture(10, 999, 3, slice_id="materialized_44000")
        payload = {
            **self.structural_digest_payload(),
            "structural_digest_sha256": self.structural_digest_sha256(),
            "samples": {
                "curated_first": curated_first,
                "curated_last": curated_last,
                "materialized_first": materialized_first,
                "materialized_last": materialized_last,
                "base_catalog_eq1": self.assign_base_catalog_conjecture(1),
                "base_catalog_eq8": self.assign_base_catalog_conjecture(8),
                "base_catalog_eq9": self.assign_base_catalog_conjecture(9),
                "base_catalog_eq111": self.assign_base_catalog_conjecture(111),
            },
            "note": (
                "The 4,400 and 44,000 figures are curated/materialized naming-slice "
                "sizes, not counts of unrecognized unsolved problems. The 111-equation "
                "base catalog names are symbolic taxonomy tags. eq1-eq8 remain "
                "観測・数値検算対象. Entries are generated on demand; no 44,000-row "
                "JSON dump is stored in git."
            ),
        }
        _assert_no_hardcoded_pass_claims(_canonical_json(payload))
        return payload


# =============================================================================
# Lattice-frontier house classes for the 4 * 11**111 symbolic naming space
# =============================================================================
@dataclass(frozen=True)
class TetsushiSakagamiLatticeFrontierClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="TetsushiSakagamiLatticeFrontierClass",
        patron_name="Tetsushi Sakagami",
        role_ja="格子フロンティア・突破構造系",
        role_en="lattice-frontier-structure",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class ValcuriaSystemLatticeResonanceClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="ValcuriaSystemLatticeResonanceClass",
        patron_name="Valcuria System",
        role_ja="格子共鳴・監査統合系",
        role_en="lattice-resonance-audit-integration",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class EirunessaCouncilLatticeClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="EirunessaCouncilLatticeClass",
        patron_name="Eirunessa",
        role_ja="評議会・格子基層調和系",
        role_en="council-lattice-foundation-harmony",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class ValcuriaCouncilLatticeClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="ValcuriaCouncilLatticeClass",
        patron_name="Valcuria Council",
        role_ja="評議会・格子共鳴監査系",
        role_en="council-lattice-resonance-audit",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class NumiCouncilLatticeClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="NumiCouncilLatticeClass",
        patron_name="Numi",
        role_ja="評議会・格子数律系",
        role_en="council-lattice-number-rhythm",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class CelestiaCouncilLatticeClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="CelestiaCouncilLatticeClass",
        patron_name="Celestia",
        role_ja="評議会・格子天層系",
        role_en="council-lattice-celestial-layer",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class LehneBoundaryLatticeClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="LehneBoundaryLatticeClass",
        patron_name="Lehne",
        role_ja="格子境界・安定系",
        role_en="lattice-boundary-stability",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class MaliciaShadowLatticeWingClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="MaliciaShadowLatticeWingClass",
        patron_name="Malicia",
        role_ja="格子影翼・反転系",
        role_en="lattice-shadow-wing-inversion",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class NihiliaVoidLatticeWingClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="NihiliaVoidLatticeWingClass",
        patron_name="Nihilia",
        role_ja="格子虚翼・空白系",
        role_en="lattice-void-wing-blank",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


@dataclass(frozen=True)
class UmbraMarginLatticeWingClass:
    spec: HouseClassSpec = HouseClassSpec(
        class_name="UmbraMarginLatticeWingClass",
        patron_name="Umbra",
        role_ja="格子余白翼・折り返し系",
        role_en="lattice-margin-wing-refrain",
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        taxonomy_role=LATTICE_TAXONOMY_ROLE,
    )


LATTICE_FRONTIER_CLASS_OBJECTS: Tuple[Any, ...] = (
    TetsushiSakagamiLatticeFrontierClass(),
    ValcuriaSystemLatticeResonanceClass(),
    EirunessaCouncilLatticeClass(),
    ValcuriaCouncilLatticeClass(),
    NumiCouncilLatticeClass(),
    CelestiaCouncilLatticeClass(),
    LehneBoundaryLatticeClass(),
    MaliciaShadowLatticeWingClass(),
    NihiliaVoidLatticeWingClass(),
    UmbraMarginLatticeWingClass(),
)
LATTICE_FRONTIER_CLASS_SPECS: Tuple[HouseClassSpec, ...] = tuple(
    item.spec for item in LATTICE_FRONTIER_CLASS_OBJECTS
)
LATTICE_FRONTIER_CLASS_NAMES: Tuple[str, ...] = tuple(
    spec.class_name for spec in LATTICE_FRONTIER_CLASS_SPECS
)


def _require_lattice_4x_mode_index(mode_index: Any) -> int:
    index = _require_plain_int("mode_index", mode_index)
    if index < 0 or index >= TOTAL_MODES:
        raise ValueError("mode_index must satisfy 0 <= mode_index < 11**111")
    return index


def _require_lattice_4x_base_class_idx(base_class_idx: Any) -> int:
    base = _require_plain_int("base_class_idx", base_class_idx)
    if not 0 <= base <= 3:
        raise ValueError("base_class_idx must satisfy 0 <= base_class_idx <= 3")
    return base


def _require_lattice_4x_global_index(global_index: Any) -> int:
    index = _require_plain_int("global_index", global_index)
    if index < 0 or index >= LATTICE_4X_CARDINALITY:
        raise ValueError("global_index must satisfy 0 <= global_index < 4 * 11**111")
    return index


def lattice_4x_decompose_global_index(global_index: int) -> Tuple[int, int]:
    """Bijective split: mode_index, base_class_idx = divmod(global_index, 4)."""
    index = _require_lattice_4x_global_index(global_index)
    mode_index, base_class_idx = divmod(index, 4)
    return mode_index, base_class_idx


def lattice_4x_compose_global_index(mode_index: int, base_class_idx: int) -> int:
    mode = _require_lattice_4x_mode_index(mode_index)
    base = _require_lattice_4x_base_class_idx(base_class_idx)
    return mode * 4 + base


class ValcuriaLattice4xNamingRegistry:
    """Lazy SHA-256 naming for the 4 * 11**111 symbolic hypothesis space.

    Entries are computed on demand in bounded memory. The registry never
    enumerates 11**111 or 4 * 11**111 rows and never upgrades a lattice
    hypothesis label to 観測.
    """

    def __init__(self) -> None:
        if LATTICE_4X_CARDINALITY != 4 * (11 ** 111):
            raise RuntimeError("lattice 4x cardinality must be 4 * 11**111")
        if len(LATTICE_FRONTIER_CLASS_SPECS) != 10:
            raise RuntimeError("lattice-frontier house class registry must contain 10 classes")
        if any(spec.epistemic_label != LATTICE_4X_EPISTEMIC_LABEL for spec in LATTICE_FRONTIER_CLASS_SPECS):
            raise RuntimeError("every lattice-frontier house class must be labeled 仮説")

    def list_lattice_frontier_classes(self) -> List[Dict[str, Any]]:
        return [_house_spec_payload(spec) for spec in LATTICE_FRONTIER_CLASS_SPECS]

    def assign_lattice_4x_conjecture(
        self,
        mode_index: int,
        base_class_idx: int,
        *,
        max_steps: int = DEFAULT_MAX_STEPS,
    ) -> Dict[str, Any]:
        mode = _require_lattice_4x_mode_index(mode_index)
        base = _require_lattice_4x_base_class_idx(base_class_idx)
        safe_steps = clamp_max_steps(max_steps)
        global_index = mode * 4 + base
        base11_id = index_to_base11_str(mode)
        if len(base11_id) != BASE11_WIDTH:
            raise RuntimeError("canonical base-11 coordinate must be 111 characters")
        seed = (
            f"lattice_4x|{mode}|{base}|{NAMED_CLASS_IDS[base]}|{base11_id}|"
            f"{LATTICE_4X_CARDINALITY_STR}"
        )
        digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
        house = LATTICE_FRONTIER_CLASS_SPECS[int(digest[:8], 16) % len(LATTICE_FRONTIER_CLASS_SPECS)]
        node = _build_named_node(
            NAMED_CLASS_NAMES[base],
            max_steps=safe_steps,
            tier_affinity="lattice_4x_hypothesis_space",
            lattice_family_index=base,
            lattice_index=mode,
            materialization_mode=MATERIALIZATION_MODE,
            conjecture_id=f"TC-L4X-{global_index}-{NAMED_CLASS_IDS[base]}",
        )
        title_ja = (
            f"{house.patron_name}命名・{house.role_ja}："
            f"格子フロンティア仮説 {base11_id[:12]}…・{NAMED_CLASS_IDS[base]}"
        )
        title_en = (
            f"{house.patron_name} {house.role_en}: "
            f"lattice-frontier hypothesis {base11_id[:12]}... {NAMED_CLASS_IDS[base]}"
        )
        payload: Dict[str, Any] = {
            "space_id": "lattice_4x",
            "global_index": global_index,
            "global_index_str": str(global_index),
            "mode_index": mode,
            "mode_index_str": str(mode),
            "base_class_idx": base,
            "base_class_id": NAMED_CLASS_IDS[base],
            "base_class_name": NAMED_CLASS_NAMES[base],
            "base11_id": base11_id,
            "lattice_dimension": LATTICE_DIMENSION,
            "assigned_house_class": house.class_name,
            "patron_name": house.patron_name,
            "role_ja": house.role_ja,
            "role_en": house.role_en,
            "title_ja": title_ja,
            "title_en": title_en,
            "epistemic_label": LATTICE_4X_EPISTEMIC_LABEL,
            "physical_validity": PHYSICAL_VALIDITY,
            "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
            "taxonomy_role": LATTICE_TAXONOMY_ROLE,
            "materialization_mode": MATERIALIZATION_MODE,
            "exhaustive_materialization": EXHAUSTIVE_MATERIALIZATION,
            "lattice_4x_cardinality_str": LATTICE_4X_CARDINALITY_STR,
            "lattice_cardinality_str": TOTAL_MODES_STR,
            "max_steps_used": safe_steps,
            "sample_trajectory": list(node.sample_trajectory),
            "sample_trajectory_micro": [quantize_micro(value) for value in node.sample_trajectory],
            "trajectory_diagnostics": node.trajectory_diagnostics,
            "conjecture_id": node.conjecture_id,
            "assigned_class_name": node.assigned_class_name,
            "patron_house": node.patron_house,
            "non_terminating_type": node.non_terminating_type,
            "affinity_score": node.affinity_score,
            "notes": (
                "Undefined/unnamed formula in the 4 * 11**111 symbolic lattice "
                "hypothesis space. The Valcuria name is a deterministic editorial "
                "assignment, not a discovered law."
            ),
            "physical_validity_established": False,
            "independent_replication": False,
            "peer_reviewed": False,
            "naming_digest_sha256": digest,
            "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
            "disclaimer": (
                "This entry is a symbolic lattice hypothesis. It is not a "
                "discovered law of nature, a mathematical proof, a proof of RH, "
                "or a count of unsolved problems. The 4 * 11**111 space is never "
                "enumerated or dumped."
            ),
        }
        if payload["epistemic_label"] != "仮説":
            raise RuntimeError("lattice 4x entries must always carry epistemic_label 仮説")
        payload["canonical_sha256"] = hashlib.sha256(
            _canonical_json(_lattice_4x_hash_payload(payload)).encode("utf-8")
        ).hexdigest()
        _assert_no_hardcoded_pass_claims(_canonical_json(_lattice_4x_public_payload(payload)))
        return payload

    def assign_lattice_4x_by_global_index(
        self,
        global_index: int,
        *,
        max_steps: int = DEFAULT_MAX_STEPS,
    ) -> Dict[str, Any]:
        mode_index, base_class_idx = lattice_4x_decompose_global_index(global_index)
        payload = self.assign_lattice_4x_conjecture(
            mode_index,
            base_class_idx,
            max_steps=max_steps,
        )
        if payload["global_index"] != global_index:
            raise RuntimeError("lattice 4x bijection round-trip failed")
        return payload

    def structural_digest_payload(self) -> Dict[str, Any]:
        return {
            "version": VERSION,
            "laboratory_version": LABORATORY_VERSION,
            "space_id": "lattice_4x",
            "identity": "{0..10}^{111} x 4 conjecture classes",
            "lattice_4x_cardinality_str": LATTICE_4X_CARDINALITY_STR,
            "decimal_digit_count": LATTICE_4X_DECIMAL_DIGIT_COUNT,
            "base_class_count": LATTICE_4X_BASE_CLASS_COUNT,
            "lattice_cardinality_str": TOTAL_MODES_STR,
            "lattice_dimension": LATTICE_DIMENSION,
            "house_classes": self.list_lattice_frontier_classes(),
            "base_named_classes": list(NAMED_CLASS_NAMES),
            "epistemic_label": LATTICE_4X_EPISTEMIC_LABEL,
            "physical_validity": PHYSICAL_VALIDITY,
            "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
            "taxonomy_role": LATTICE_TAXONOMY_ROLE,
            "materialization_mode": MATERIALIZATION_MODE,
            "exhaustive_materialization": EXHAUSTIVE_MATERIALIZATION,
            "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
            "physical_validity_established": False,
            "independent_replication": False,
            "peer_reviewed": False,
        }

    def structural_digest_sha256(self) -> str:
        return hashlib.sha256(
            _canonical_json(self.structural_digest_payload()).encode("utf-8")
        ).hexdigest()

    def summary_lattice_4x(self) -> Dict[str, Any]:
        first = self.assign_lattice_4x_by_global_index(0)
        second = self.assign_lattice_4x_by_global_index(1)
        last_mode = self.assign_lattice_4x_conjecture(TOTAL_MODES - 1, 0)
        last = self.assign_lattice_4x_by_global_index(LATTICE_4X_CARDINALITY - 1)
        payload = {
            **self.structural_digest_payload(),
            "structural_digest_sha256": self.structural_digest_sha256(),
            "samples": {
                "global_0": first,
                "global_1": second,
                "mode_max_class_0": last_mode,
                "global_max": last,
            },
            "note": (
                "The 4 * 11**111 figure is the cardinality of a symbolic naming "
                "space, not a count of unsolved problems. Entries are generated "
                "on demand; no 4 * 11**111-row JSON dump is stored in git."
            ),
        }
        _assert_no_hardcoded_pass_claims(_canonical_json({
            key: payload[key]
            for key in payload
            if key != "samples"
        }))
        return payload


def _lattice_4x_hash_payload(payload: Mapping[str, Any]) -> Dict[str, Any]:
    """Portable canonical payload. Huge indices are hashed as decimal strings."""
    diagnostics = payload.get("trajectory_diagnostics") or {}
    return {
        "version": VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "space_id": payload["space_id"],
        "global_index_str": payload["global_index_str"],
        "mode_index_str": payload["mode_index_str"],
        "base_class_idx": payload["base_class_idx"],
        "base_class_id": payload["base_class_id"],
        "base_class_name": payload["base_class_name"],
        "base11_id": payload["base11_id"],
        "assigned_house_class": payload["assigned_house_class"],
        "patron_name": payload["patron_name"],
        "title_ja": payload["title_ja"],
        "title_en": payload["title_en"],
        "epistemic_label": payload["epistemic_label"],
        "physical_validity": payload["physical_validity"],
        "mathematical_proof_status": payload["mathematical_proof_status"],
        "taxonomy_role": payload["taxonomy_role"],
        "materialization_mode": payload["materialization_mode"],
        "exhaustive_materialization": payload["exhaustive_materialization"],
        "lattice_4x_cardinality_str": payload["lattice_4x_cardinality_str"],
        "max_steps_used": payload["max_steps_used"],
        "sample_trajectory_micro": payload["sample_trajectory_micro"],
        "naming_digest_sha256": payload["naming_digest_sha256"],
        "diagnostics_micro": {
            "observed_min_micro": diagnostics.get("observed_min_micro"),
            "observed_max_micro": diagnostics.get("observed_max_micro"),
            "observed_span_micro": diagnostics.get("observed_span_micro"),
            "last_step_abs_delta_micro": diagnostics.get("last_step_abs_delta_micro"),
            "finite_step_count": diagnostics.get("finite_step_count"),
            "iteration_steps": diagnostics.get("iteration_steps"),
            "observation_kind": diagnostics.get("observation_kind"),
        },
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
    }


def _lattice_4x_public_payload(payload: Mapping[str, Any]) -> Dict[str, Any]:
    public = dict(payload)
    public["global_index"] = payload["global_index_str"]
    public["mode_index"] = payload["mode_index_str"]
    return public


def assign_lattice_4x_conjecture(
    mode_index: int,
    base_class_idx: int,
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
) -> Dict[str, Any]:
    return ValcuriaLattice4xNamingRegistry().assign_lattice_4x_conjecture(
        mode_index,
        base_class_idx,
        max_steps=max_steps,
    )


def assign_lattice_4x_by_global_index(
    global_index: int,
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
) -> Dict[str, Any]:
    return ValcuriaLattice4xNamingRegistry().assign_lattice_4x_by_global_index(
        global_index,
        max_steps=max_steps,
    )


def lattice_4x_entry_to_node(entry: Mapping[str, Any]) -> ConjectureNode:
    """Convert one lazy 4x assignment into a finite-step conjecture node."""
    if not isinstance(entry, Mapping):
        raise TypeError("lattice 4x entry must be a mapping")
    required = (
        "conjecture_id",
        "assigned_class_name",
        "patron_house",
        "title_ja",
        "epistemic_label",
        "non_terminating_type",
        "affinity_score",
        "sample_trajectory",
        "notes",
        "max_steps_used",
        "mode_index",
        "base_class_idx",
    )
    missing = [key for key in required if key not in entry]
    if missing:
        raise ValueError(f"lattice 4x entry missing fields: {', '.join(missing)}")
    if entry["epistemic_label"] != LATTICE_4X_EPISTEMIC_LABEL:
        raise ValueError("lattice 4x epistemic_label must be 仮説")
    if entry.get("physical_validity") != PHYSICAL_VALIDITY:
        raise ValueError("lattice 4x physical_validity must be NOT_VERIFIED")
    if entry.get("exhaustive_materialization") is not False:
        raise ValueError("lattice 4x exhaustive_materialization must be False")
    return _node_from_parts(
        conjecture_id=str(entry["conjecture_id"]),
        assigned_class_name=str(entry["assigned_class_name"]),
        patron_house=str(entry["patron_house"]),
        title=str(entry["title_ja"]),
        epistemic_label=LATTICE_4X_EPISTEMIC_LABEL,
        non_terminating_type=str(entry["non_terminating_type"]),
        affinity_score=float(entry["affinity_score"]),
        sample_trajectory=[float(value) for value in entry["sample_trajectory"]],
        notes=str(entry["notes"]),
        is_unknown_slot=False,
        max_steps_used=int(entry["max_steps_used"]),
        tier_affinity="lattice_4x_hypothesis_space",
        lattice_family_index=int(entry["base_class_idx"]),
        lattice_index=int(entry["mode_index"]),
        materialization_mode=MATERIALIZATION_MODE,
    )


def resolve_conjecture_class(conjecture_class: Any, *, mode_index: Optional[int] = None) -> str:
    if conjecture_class is None or conjecture_class == "auto":
        if mode_index is None:
            raise ValueError("auto class binding requires a mode_index")
        return NAMED_CLASS_NAMES[int(mode_index) % 4]
    if not isinstance(conjecture_class, str) or conjecture_class.strip() == "":
        raise TypeError("conjecture_class must be a non-empty string")
    key = conjecture_class.strip()
    if key not in CLASS_ALIASES:
        raise ValueError(
            "conjecture_class must be one of the 4 named families, TC-CIRC-01..04, or auto"
        )
    return CLASS_ALIASES[key]


def _parse_lattice_index(value: Any) -> int:
    index = _require_plain_int("mode_index", value)
    if index < 0 or index >= TOTAL_MODES:
        raise ValueError("mode_index must satisfy 0 <= mode_index < 11**111")
    return index


def _build_named_node(
    class_name: str,
    *,
    max_steps: int,
    tier_affinity: str,
    lattice_family_index: Optional[int],
    lattice_index: Optional[int],
    materialization_mode: Optional[str],
    conjecture_id: Optional[str] = None,
) -> ConjectureNode:
    delta = sakagami_delta()
    kwargs = dict(
        max_steps=max_steps,
        tier_affinity=tier_affinity,
        lattice_family_index=lattice_family_index,
        lattice_index=lattice_index,
        materialization_mode=materialization_mode,
        conjecture_id=conjecture_id,
    )
    if class_name == "ValResonanceDriftConjecture":
        return ValResonanceDriftConjecture().build_node(RESONANCE_HZ, delta, **kwargs)
    if class_name == "CouncilGoldenModuloConjecture":
        return CouncilGoldenModuloConjecture().build_node(GOLDEN_ACCEL, delta, **kwargs)
    if class_name == "TetLehneMicroQBalanceConjecture":
        return TetLehneMicroQBalanceConjecture().build_node(**kwargs)
    if class_name == "NegativeWingMarginRefrainConjecture":
        return NegativeWingMarginRefrainConjecture().build_node(**kwargs)
    raise ValueError("unknown named conjecture class")


def bind_lattice_conjecture(
    mode_index: int,
    conjecture_class: str = "auto",
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
) -> ConjectureNode:
    """Bind one lazy 11**111 lattice index to a named bounded-orbit family.

    Never materializes 11**111 entries. The binding is a thought-experiment
    label, not a physical law or a proof of non-termination.
    """
    index = _parse_lattice_index(mode_index)
    class_name = resolve_conjecture_class(conjecture_class, mode_index=index)
    family_index = NAMED_CLASS_NAMES.index(class_name)
    safe_steps = clamp_max_steps(max_steps)
    return _build_named_node(
        class_name,
        max_steps=safe_steps,
        tier_affinity="tier4_11_pow_111",
        lattice_family_index=family_index,
        lattice_index=index,
        materialization_mode=MATERIALIZATION_MODE,
        conjecture_id=f"TC-LAT-{index}-{NAMED_CLASS_IDS[family_index]}",
    )


def bind_tier3_equation_conjecture(
    equation_number: int,
    conjecture_class: str = "auto",
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
) -> ConjectureNode:
    """Bind a materialized Tier 3 equation (eq112..eq11111) via its lattice embedding."""
    number = _require_plain_int("equation_number", equation_number)
    if not 112 <= number <= 11111:
        raise ValueError("equation_number must be in 112..11111")
    lattice_index = eq11111_id_to_lattice_index(number)
    class_name = resolve_conjecture_class(conjecture_class, mode_index=lattice_index)
    family_index = NAMED_CLASS_NAMES.index(class_name)
    safe_steps = clamp_max_steps(max_steps)
    return _build_named_node(
        class_name,
        max_steps=safe_steps,
        tier_affinity="tier3_eq112_eq11111",
        lattice_family_index=family_index,
        lattice_index=lattice_index,
        materialization_mode=MATERIALIZATION_MODE,
        conjecture_id=f"TC-EQ{number}-{NAMED_CLASS_IDS[family_index]}",
    )


def node_to_public_dict(node: ConjectureNode) -> Dict[str, Any]:
    payload = asdict(node)
    payload["sample_trajectory_micro"] = [quantize_micro(value) for value in node.sample_trajectory]
    payload["affinity_score_micro"] = quantize_micro(node.affinity_score)
    return payload


def node_hash_payload(node: ConjectureNode) -> Dict[str, Any]:
    """Integer-quantized canonical payload used for portable SHA-256."""
    diagnostics = node.trajectory_diagnostics or {}
    return {
        "version": VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "conjecture_id": node.conjecture_id,
        "assigned_class_name": node.assigned_class_name,
        "patron_house": node.patron_house,
        "title": node.title,
        "epistemic_label": node.epistemic_label,
        "non_terminating_type": node.non_terminating_type,
        "affinity_score_micro": quantize_micro(node.affinity_score),
        "sample_trajectory_micro": [quantize_micro(value) for value in node.sample_trajectory],
        "notes": node.notes,
        "is_unknown_slot": node.is_unknown_slot,
        "physical_validity": node.physical_validity,
        "mathematical_proof_status": node.mathematical_proof_status,
        "tier_affinity": node.tier_affinity,
        "lattice_family_index": node.lattice_family_index,
        "max_steps_used": node.max_steps_used,
        "lattice_index_str": None if node.lattice_index is None else str(node.lattice_index),
        "materialization_mode": node.materialization_mode,
        "diagnostics_micro": {
            "observed_min_micro": diagnostics.get("observed_min_micro"),
            "observed_max_micro": diagnostics.get("observed_max_micro"),
            "observed_span_micro": diagnostics.get("observed_span_micro"),
            "last_step_abs_delta_micro": diagnostics.get("last_step_abs_delta_micro"),
            "finite_step_count": diagnostics.get("finite_step_count"),
            "iteration_steps": diagnostics.get("iteration_steps"),
            "fixed_point_non_convergence_indicator": diagnostics.get(
                "fixed_point_non_convergence_indicator"
            ),
            "observation_kind": diagnostics.get("observation_kind"),
        },
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
    }


def canonical_node_sha256(node: ConjectureNode) -> str:
    return hashlib.sha256(_canonical_json(node_hash_payload(node)).encode("utf-8")).hexdigest()


def build_conjecture_annotation_report(
    node: ConjectureNode | Mapping[str, Any],
    *,
    timestamp: str | None = None,
) -> Dict[str, Any]:
    """Lazy re-export of the Kindrithia annotation memo for one conjecture node."""
    from kindrithia_unified_pipeline import (
        build_conjecture_annotation_report as pipeline_report,
    )

    return pipeline_report(node, timestamp=timestamp)


def run_detection(
    extra_unknowns: Optional[List[Tuple[str, str, Callable[[int, float], float], float]]] = None,
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
    lattice_index: Optional[int] = None,
    conjecture_class: str = "auto",
) -> Dict[str, Any]:
    safe_steps = clamp_max_steps(max_steps)
    delta = sakagami_delta()
    nodes: List[ConjectureNode] = [
        ValResonanceDriftConjecture().build_node(RESONANCE_HZ, delta, max_steps=safe_steps),
        CouncilGoldenModuloConjecture().build_node(GOLDEN_ACCEL, delta, max_steps=safe_steps),
        TetLehneMicroQBalanceConjecture().build_node(max_steps=safe_steps),
        NegativeWingMarginRefrainConjecture().build_node(max_steps=safe_steps),
    ]

    assigner = UnknownConjectureNamingAssigner()
    if extra_unknowns:
        for cid, title, fn, init_x in extra_unknowns:
            nodes.append(
                assigner.assign(
                    conjecture_id=cid,
                    raw_hypothesis_title=title,
                    step_fn=fn,
                    x0=init_x,
                    max_steps=safe_steps,
                )
            )

    lattice_node = None
    if lattice_index is not None:
        lattice_node = bind_lattice_conjecture(
            lattice_index,
            conjecture_class,
            max_steps=safe_steps,
        )
        nodes.append(lattice_node)

    nodes = sorted(nodes, key=lambda n: n.affinity_score, reverse=True)
    public_nodes = []
    for node in nodes:
        item = node_to_public_dict(node)
        item["canonical_sha256"] = canonical_node_sha256(node)
        public_nodes.append(item)

    payload: Dict[str, Any] = {
        "version": VERSION,
        "laboratory_version": LABORATORY_VERSION,
        "resonance_hz": RESONANCE_HZ,
        "golden_accel": GOLDEN_ACCEL,
        "matrix_dim": MATRIX_DIM,
        "max_steps_hard_cap": MAX_STEPS_HARD_CAP,
        "max_steps_used": safe_steps,
        "sakagami_delta": round(delta, 8),
        "sakagami_delta_micro": quantize_micro(delta),
        "total_count": len(nodes),
        "named_class_count": 4,
        "patron_house_count": 5,
        "lattice_cardinality_str": TOTAL_MODES_STR,
        "lattice_materialization_mode": MATERIALIZATION_MODE,
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": MATHEMATICAL_PROOF_STATUS,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "disclaimer": (
            "Finite-step bounded-orbit samples are thought-experiment models. "
            "They are not proofs of non-termination, undecidability, physical "
            "laws, independent replication, or peer review. 11**111 lattice "
            "states are addressed lazily and are never enumerated."
        ),
        "conjectures": public_nodes,
    }
    if lattice_node is not None:
        payload["lattice_binding"] = {
            "lattice_index_str": str(lattice_node.lattice_index),
            "assigned_class_name": lattice_node.assigned_class_name,
            "lattice_family_index": lattice_node.lattice_family_index,
            "tier_affinity": lattice_node.tier_affinity,
            "materialization_mode": MATERIALIZATION_MODE,
            "physical_validity": PHYSICAL_VALIDITY,
        }
    hash_payload = {
        key: payload[key]
        for key in payload
        if key != "conjectures"
    }
    hash_payload["conjecture_hashes"] = [item["canonical_sha256"] for item in public_nodes]
    payload["sha256"] = hashlib.sha256(_canonical_json(hash_payload).encode("utf-8")).hexdigest()
    dumped = _canonical_json(payload)
    _assert_no_hardcoded_pass_claims(dumped)
    return payload


def _default_unknown_step(t: int, x: float) -> float:
    return math.sin(x + t * 0.37) * 0.75


def _parse_decimal_bigint(name: str, text: Any) -> int:
    if not isinstance(text, str):
        raise TypeError(f"{name} must be a decimal integer string")
    stripped = text.strip()
    if stripped.lower().startswith("0x") or not stripped.isdigit():
        raise ValueError(f"{name} must be a decimal integer")
    return int(stripped)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=DEFAULT_MAX_STEPS, help="Finite step count, clamped to 1..10000")
    parser.add_argument("--unknown", action="append", default=None, help="Unknown conjecture title; may be repeated")
    parser.add_argument("--lattice-index", type=str, default=None, help="Decimal lattice index in [0, 11**111)")
    parser.add_argument("--lattice-4x-index", type=str, default=None, help="Decimal global index in [0, 4 * 11**111)")
    parser.add_argument("--lattice-mode", type=str, default=None, help="Decimal lattice mode index in [0, 11**111)")
    parser.add_argument("--base-class", type=int, default=None, help="Named conjecture class index in 0..3")
    parser.add_argument("--conjecture-class", type=str, default="auto", help="Named class, TC-CIRC-01..04, or auto")
    parser.add_argument("--report", action="store_true", help="Also emit Kindrithia annotation memos")
    parser.add_argument("--json", action="store_true", help="Print the full JSON payload")
    parser.add_argument("--slice-summary", action="store_true", help="Print the 111 / 4,400 / 44,000 naming-slice summary")
    parser.add_argument("--lattice-4x-summary", action="store_true", help="Print the lazy 4 * 11**111 naming-space summary")
    parser.add_argument("--timestamp", type=str, default="1970-01-01T00:00:00")
    args = parser.parse_args(argv)

    try:
        if args.slice_summary:
            summary = ValcuriaConjectureNamingRegistry().summary_4400_and_44000()
            print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
            return 0
        if args.lattice_4x_summary:
            summary = ValcuriaLattice4xNamingRegistry().summary_lattice_4x()
            public_summary = dict(summary)
            public_summary["samples"] = {
                key: _lattice_4x_public_payload(value)
                for key, value in summary["samples"].items()
            }
            print(json.dumps(public_summary, ensure_ascii=False, indent=2, sort_keys=True, default=str))
            return 0
        lattice_4x_requested = (
            args.lattice_4x_index is not None
            or args.lattice_mode is not None
            or args.base_class is not None
        )
        if lattice_4x_requested:
            if args.lattice_index is not None or args.unknown:
                raise ValueError("pass lattice 4x flags separately from --lattice-index or --unknown")
            if args.lattice_4x_index is not None and (args.lattice_mode is not None or args.base_class is not None):
                raise ValueError("pass either --lattice-4x-index or --lattice-mode with --base-class")
            if args.lattice_4x_index is None and (args.lattice_mode is None or args.base_class is None):
                raise ValueError("--lattice-mode requires --base-class, and --base-class requires --lattice-mode")
            if args.lattice_4x_index is not None:
                entry = assign_lattice_4x_by_global_index(
                    _parse_decimal_bigint("lattice_4x_index", args.lattice_4x_index),
                    max_steps=args.steps,
                )
            else:
                entry = assign_lattice_4x_conjecture(
                    _parse_decimal_bigint("lattice_mode", args.lattice_mode),
                    args.base_class,
                    max_steps=args.steps,
                )
            public_entry = _lattice_4x_public_payload(entry)
            if args.report:
                from kindrithia_unified_pipeline import build_lattice_4x_annotation_report

                report = build_lattice_4x_annotation_report(entry, timestamp=args.timestamp)
                public_entry["annotation_report"] = {
                    "target_id": report["target_id"],
                    "structural_sha256": report["structural_sha256"],
                    "markdown_sha256": report["markdown_sha256"],
                    "epistemic_classification": report["epistemic_classification"],
                    "physical_validity": report["physical_validity"],
                }
                if args.json:
                    print(json.dumps(public_entry, ensure_ascii=False, indent=2, sort_keys=True, default=str))
                print()
                print(report["markdown"])
                print(f"structural_sha256={report['structural_sha256']}")
                print(f"markdown_sha256={report['markdown_sha256']}")
                return 0
            print(json.dumps(public_entry, ensure_ascii=False, indent=2, sort_keys=True, default=str))
            return 0
        extra_unknowns = None
        if args.unknown:
            extra_unknowns = []
            for offset, title in enumerate(args.unknown, start=1):
                extra_unknowns.append(
                    (f"TC-UNK-{offset:02d}", title, _default_unknown_step, 0.25)
                )
        lattice_index = None
        if args.lattice_index is not None:
            text = args.lattice_index.strip()
            if text.lower().startswith("0x") or not text.isdigit():
                raise ValueError("lattice_index must be a decimal integer")
            lattice_index = int(text)
        payload = run_detection(
            extra_unknowns=extra_unknowns,
            max_steps=args.steps,
            lattice_index=lattice_index,
            conjecture_class=args.conjecture_class,
        )
        reports = []
        if args.report:
            # Rebuild nodes in a stable named-class order for reports.
            delta = sakagami_delta()
            report_nodes = [
                ValResonanceDriftConjecture().build_node(RESONANCE_HZ, delta, max_steps=payload["max_steps_used"]),
                CouncilGoldenModuloConjecture().build_node(GOLDEN_ACCEL, delta, max_steps=payload["max_steps_used"]),
                TetLehneMicroQBalanceConjecture().build_node(max_steps=payload["max_steps_used"]),
                NegativeWingMarginRefrainConjecture().build_node(max_steps=payload["max_steps_used"]),
            ]
            if extra_unknowns:
                assigner = UnknownConjectureNamingAssigner()
                for cid, title, fn, init_x in extra_unknowns:
                    report_nodes.append(
                        assigner.assign(cid, title, fn, init_x, max_steps=payload["max_steps_used"])
                    )
            if lattice_index is not None:
                report_nodes.append(
                    bind_lattice_conjecture(
                        lattice_index,
                        args.conjecture_class,
                        max_steps=payload["max_steps_used"],
                    )
                )
            for node in report_nodes:
                reports.append(build_conjecture_annotation_report(node, timestamp=args.timestamp))
            payload["annotation_reports"] = [
                {
                    "conjecture_id": report["target_id"],
                    "structural_sha256": report["structural_sha256"],
                    "markdown_sha256": report["markdown_sha256"],
                    "epistemic_classification": report["epistemic_classification"],
                    "physical_validity": report["physical_validity"],
                }
                for report in reports
            ]

        if args.json or not args.report:
            print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        if args.report:
            for report in reports:
                print()
                print(report["markdown"])
                print(f"structural_sha256={report['structural_sha256']}")
                print(f"markdown_sha256={report['markdown_sha256']}")
        return 0
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
