#!/usr/bin/env python3
"""阪上循環方程式群 v3.01: 数値実験・象徴モデル（物理の証明ではない）。"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from numbers import Integral, Real
from typing import Any

import numpy as np

from sakagami_equations_extension import SakagamiExtendedBridge

VERSION = "3.01-TetsushiWeb"


def _unit_interval(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be finite and between 0 and 1")


@dataclass
class GovernanceState:
    transparency: float = 1.0
    reversibility: float = 1.0
    harmony: float = 1.0
    fatigue: float = 0.2
    minority_protection: float = 1.0

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        for name in ("transparency", "reversibility", "harmony", "fatigue", "minority_protection"):
            _unit_interval(name, getattr(self, name))

    @property
    def sustainability(self) -> float:
        self._validate()
        return round(self.transparency + self.reversibility + self.harmony - self.fatigue, 4)

    @property
    def harmony_index(self) -> float:
        self._validate()
        return round((0.9 + self.minority_protection + self.transparency) / 3 - self.fatigue * 0.2, 4)

    @property
    def status(self) -> str:
        self._validate()
        if self.fatigue >= 0.8:
            return "REST_REQUIRED"
        if self.fatigue >= 0.6:
            return "CAUTION"
        return "ALL_GREEN"

    def safety_trip(self, premise_valid: bool, norm_alpha: float, side_risk: float) -> tuple[bool, list[str]]:
        self._validate()
        if not isinstance(premise_valid, bool):
            raise ValueError("premise_valid must be a bool")
        if isinstance(norm_alpha, bool) or not isinstance(norm_alpha, Real) or not math.isfinite(norm_alpha) or norm_alpha < 0:
            raise ValueError("norm_alpha must be finite and nonnegative")
        _unit_interval("side_risk", side_risk)
        reasons = []
        if not premise_valid:
            reasons.append("Malicia: premise invalid")
        if self.transparency < 0.5:
            reasons.append("Nihilia: transparency too low")
        if side_risk >= 0.5 or self.fatigue >= 0.8 or self.minority_protection < 0.5:
            reasons.append("Umbra: side-effect / fatigue / minority risk")
        if self.reversibility < 0.5 or self.harmony < 0.5:
            reasons.append("Governance: reversibility or harmony too low")
        return bool(reasons), reasons


class SakagamiEquationsV301(SakagamiExtendedBridge):
    """既存の主要8式と補講式を再利用し、分類・ガバナンスを添える。"""

    LABELS = {
        "eq1": "数値モデル / 仮説 - 偏差0量子極限 (floor処理)",
        "eq2": "数値モデル / 仮説 - ラグランジアン摂動",
        "eq3": "数値モデル / 仮説 - 場 E_k",
        "eq4": "数値モデル - 行列式 (-1)^n",
        "eq5": "数値モデル - 位相場ダイバージェンス",
        "eq6": "数値モデル - 時間反転対称性 (sinの奇関数性)",
        "eq7": "数値モデル - T7テンソルノルム",
        "eq8": "数値モデル - 全環循環統括積分",
        "eq9": "仮説・比喩 - Dirac風情報結合 (ハッシュ投影)",
        "eq10": "仮説・比喩 - Riemann風意味反転 (tanh中和)",
        "eq11": "仮説・比喩 - 常世111m共鳴場 (象徴半径)",
        "eq12": "仮説・比喩 - 統合収束率 (8式 + 9〜11式の重畳)",
    }

    def __init__(self, num_points: int = 10000, fatigue: float = 0.2):
        if isinstance(num_points, bool) or not isinstance(num_points, Integral) or num_points < 3:
            raise ValueError("num_points must be an integer >= 3")
        super().__init__(num_points=int(num_points))
        self.gov = GovernanceState(fatigue=fatigue)
        self.meta = {
            "version": VERSION,
            "author": "阪上哲史",
            "framework": "TetsushiWeb v3.01 / VQESCC v32.555-QUANTUM",
            "classification": "数値実験・象徴モデル - 物理の証明ではない",
        }

    def run_all(self) -> dict[str, Any]:
        trip, reasons = self.gov.safety_trip(premise_valid=True, norm_alpha=2.0, side_risk=0.0)
        status = self.gov.status
        if trip and status != "REST_REQUIRED":
            status = "SAFETY_GUARD_ACTIVE"
        return {
            "meta": dict(self.meta),
            "governance": {
                "sustainability": self.gov.sustainability,
                "harmony_index": self.gov.harmony_index,
                "status": status,
                "safety_trip": trip,
                "safety_reasons": reasons,
            },
            "eq1": self.eq1_quantum_zero(),
            "eq2": self.eq2_lagrangian_perturbation(np.pi / 4),
            "eq3_sample": float(self.eq3_field_E_k(1)[0]),
            "eq4": self.eq4_sakagami_matrix_det(5),
            "eq5": self.eq5_phase_stability_div(),
            "eq6": self.eq6_time_reversal_symmetry(np.pi / 3),
            "eq7_sample": float(self.eq7_tensor_T7_norm()[0]),
            "eq8": self.eq8_holonomic_recirculation_integral(),
            "eq9": self.eq9_dirac_information_coupling("Kindrithia_OSeirunessa_2026"),
            "eq10": self.eq10_riemann_meaning_shift(-0.777),
            "eq11": self.eq11_tokoyo_111m_resonance_field(11.1),
            "eq12": self.eq12_holonomic_soul_unanimity_convergence(),
            "diagnostics": {
                "eq11_at_111m": self.eq11_tokoyo_111m_resonance_field(111.0),
                "eq11_just_above_111m": self.eq11_tokoyo_111m_resonance_field(
                    math.nextafter(111.0, math.inf)
                ),
                "eq12_correction": self.eq12_correction_term(),
            },
            "labels": dict(self.LABELS),
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--points", type=int, default=10000)
    parser.add_argument("--fatigue", type=float, default=0.2)
    parser.add_argument("--json", action="store_true", help="JSON を標準出力に表示")
    args = parser.parse_args(argv)
    try:
        result = SakagamiEquationsV301(args.points, args.fatigue).run_all()
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print(f"阪上循環方程式群 v{VERSION}（数値実験・象徴モデル）")
            print(f"ガバナンス: {result['governance']['status']}")
            for name in ("eq1", "eq2", "eq3_sample", "eq4", "eq5", "eq6", "eq7_sample",
                         "eq8", "eq9", "eq10", "eq11", "eq12"):
                print(f"{name}: {result[name]}")
            print("第8式の 1 は正規化による値。第12式の値は全式の収束や物理法則の証明ではありません。")
        return 0
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
