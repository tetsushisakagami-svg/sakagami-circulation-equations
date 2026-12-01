#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TetsushiSakagami宇宙論 v3.00 (2026-11-29)
Retarded/Advanced Wave, Right-Hand Field & Safety Governance Edition

v2.1 の時間流補正・ホワイトホール減衰振動・ワームホール補正を基盤に、
先進波・後退波の6仮説、てっちゃん右手の法則 T = L x G、合成軸 alpha = T + F、
平衡3進位相 {-1, 0, +1}、疲労配慮・可逆性・ネガティヴ安全装置を統合した数値実験。

阪上循環方程式群との接続:
  - phi, c_bias, 台形積分, 第3式 E_k(θ) は sakagami_equations.SakagamiEquationsBridge
    のものをそのまま使う（再実装しない）。仮説③は ternary_phase=0 のとき第3式と
    ビット単位で一致する。
  - 第8式の循環率をレポートに同梱し、ブリッジの健全性を同時に記録する。

注意:
  本コードは数値実験・仮説・比喩モデルであり、実際の重力理論・量子力学・
  ワームホール時空の証明や物理観測を代替しない。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import numpy as np

from sakagami_equations import SakagamiEquationsBridge, _trapezoid

VERSION = "3.00"
GRAVITATIONAL_CONSTANT_CODATA = 6.67430e-11
TERNARY_ETA_0 = 0.15


@dataclass
class CosmologyV300Governance:
    reversibility: float = 1.0          # R in [0, 1]
    fatigue: float = 0.2                # F in [0, 1] (>= 0.8 -> REST_REQUIRED)
    transparency: float = 1.0           # T_trans in [0, 1]
    harmony: float = 1.0                # H in [0, 1]
    premise_valid: bool = True          # Malicia: 前提妥当性
    meaning_inflation: float = 0.1      # Nihilia: 意味膨張度 >= 0
    side_effect_risk: float = 0.0       # Umbra: 副作用・影のリスク in [0, 1]

    def __post_init__(self) -> None:
        for name in ("reversibility", "fatigue", "transparency", "harmony", "side_effect_risk"):
            val = getattr(self, name)
            if not math.isfinite(val) or not (0.0 <= val <= 1.0):
                raise ValueError(f"{name} must be finite in [0.0, 1.0], got {val}")
        if not math.isfinite(self.meaning_inflation) or self.meaning_inflation < 0.0:
            raise ValueError(f"meaning_inflation must be finite and >= 0.0, got {self.meaning_inflation}")

    def audit_safety(self) -> dict[str, Any]:
        rest_required = self.fatigue >= 0.8
        trip_reasons: list[str] = []

        if not self.premise_valid:
            trip_reasons.append("Malicia: 前提条件の妥当性を再検証してください")
        if self.meaning_inflation >= 1.0 or self.transparency < 0.5:
            trip_reasons.append("Nihilia: 意味の膨張または透明性低下を抑制してください")
        if rest_required or self.side_effect_risk >= 0.5 or self.reversibility < 0.5:
            trip_reasons.append("Umbra: 疲労・副作用・可逆性リスクを点検してください")
        if self.harmony < 0.5:
            trip_reasons.append("Harmony: 調和度が低下しています。点検してください")

        if rest_required:
            status_code = "REST_REQUIRED"
        elif self.harmony < 0.5:
            status_code = "HARMONY_CHECK"
        elif trip_reasons:
            status_code = "SAFETY_GUARD_ACTIVE"
        else:
            status_code = "ALL_GREEN"

        return {
            "status_code": status_code,
            "rest_required": rest_required,
            "safety_trip": len(trip_reasons) > 0,
            "trip_reasons": trip_reasons,
            "sustainability_score": round(
                self.transparency + self.reversibility + self.harmony - self.fatigue,
                4,
            ),
        }


class TetsushiCosmologyV300:
    """TetsushiSakagami宇宙論 v3.00（先進波・後退波6仮説＋場・安全装置統合モデル）。"""

    def __init__(
        self,
        gov: CosmologyV300Governance,
        gamma: float = 0.05,
        antimatter_factor: float = 0.01,
        wh_correction: float = 0.02,
        w_adv: float = 1.0,
        w_ret: float = 0.8,
        mu_alpha: float = 0.25,
        num_points: int = 1000,
    ):
        for name, val in (
            ("gamma", gamma),
            ("antimatter_factor", antimatter_factor),
            ("wh_correction", wh_correction),
            ("w_adv", w_adv),
            ("w_ret", w_ret),
            ("mu_alpha", mu_alpha),
        ):
            if not math.isfinite(val):
                raise ValueError(f"{name} must be finite, got {val}")
        if num_points < 10:
            raise ValueError("num_points must be >= 10")

        self.version = VERSION
        self.created_utc = datetime.now(timezone.utc).isoformat()
        self.classification = "HYPOTHESIS_AND_NUMERICAL_EXPERIMENT_NOT_A_PROOF"
        self.gov = gov
        self.gamma = float(gamma)
        self.antimatter_factor = float(antimatter_factor)
        self.wh_correction = float(wh_correction)
        self.w_adv = float(w_adv)
        self.w_ret = float(w_ret)
        self.mu_alpha = float(mu_alpha)
        self.num_points = int(num_points)

        # 阪上循環方程式群ブリッジ（θ格子・φ・c_bias の唯一の供給元）
        self.bridge = SakagamiEquationsBridge(num_points=self.num_points)
        self.phi = float(self.bridge.phi)
        self.c_bias = float(self.bridge.c_bias)

    @staticmethod
    def higgs_field_impact(t: np.ndarray) -> np.ndarray:
        """v2.1 継承: ヒッグス場による時間変調・摂動項"""
        return np.exp(-0.02 * t) * np.cos(t / 15.0) + 0.01 * np.sin(t / 20.0)

    def time_flow_v21(self, t: np.ndarray, higgs_effect: np.ndarray) -> np.ndarray:
        """v2.1 継承: 時間流の減衰振動モデル"""
        return np.exp(-higgs_effect * t) * np.cos(np.pi * t / 10.0) * np.exp(-self.antimatter_factor * t)

    @staticmethod
    def antimatter_repulsive_gravity(mass: float, radius: float) -> float:
        """旧モデルの符号未定義の数値を保持する。斥力や反物質の実測値ではない。"""
        if radius <= 0.0 or not math.isfinite(radius) or not math.isfinite(mass) or mass < 0:
            raise ValueError("mass must be nonnegative and finite and radius must be positive and finite")
        return float(-GRAVITATIONAL_CONSTANT_CODATA * mass / (radius ** 2))

    def white_hole_energy_v21(self, t: np.ndarray) -> np.ndarray:
        """v2.1 継承: ホワイトホール減衰正弦波モデル"""
        return np.exp(-t / 5.0) * np.sin(t / 10.0) * np.exp(-self.wh_correction * t)

    def wormhole_time_correction_v21(self, x: np.ndarray) -> np.ndarray:
        """v2.1 継承: ワームホール時間流補正モデル"""
        return 1.0 / (1.0 + self.gamma * np.exp(-x / 10.0))

    def _advanced_retarded_waves(
        self,
        t: np.ndarray,
        t_scale: float = 1.0,
        reverse_sign: bool = False,
    ) -> tuple[np.ndarray, np.ndarray]:
        """先進波（前方進行）と後退波（逆行・回帰呼応）の波群を生成。"""
        sign = -1.0 if reverse_sign else 1.0
        tau = sign * t_scale * t
        env = np.exp(-((t - 50.0) ** 2) / (2.0 * (25.0 ** 2)))
        psi_adv = env * np.cos(0.4 * t - 0.5 * tau)
        psi_ret = env * np.cos(0.4 * t + 0.5 * tau)
        return psi_adv, psi_ret

    def hyp1_dual_wave(self, t: np.ndarray) -> np.ndarray:
        """仮説①: 先進波・後退波の二重波重ね合わせ"""
        psi_adv, psi_ret = self._advanced_retarded_waves(t, t_scale=1.0, reverse_sign=False)
        return self.w_adv * psi_adv + self.w_ret * psi_ret

    def hyp2_right_hand_coupling(
        self,
        t: np.ndarray,
        light_vec: np.ndarray,
        gravity_vec: np.ndarray,
    ) -> dict[str, Any]:
        """仮説②: 情報場としてのてっちゃん右手の法則 T = L x G による後退波カップリング"""
        t_cross = np.cross(light_vec, gravity_vec)
        norm_t = float(np.linalg.norm(t_cross))
        denom = 1.0 + float(np.linalg.norm(light_vec)) * float(np.linalg.norm(gravity_vec))
        omega_cross = norm_t / denom

        psi_adv, psi_ret = self._advanced_retarded_waves(t, t_scale=1.0, reverse_sign=False)
        psi_right = psi_adv + omega_cross * psi_ret
        return {
            "T_right_hand": t_cross.tolist(),
            "norm_T": norm_t,
            "omega_cross": omega_cross,
            "psi_right_mean": float(np.mean(psi_right)),
            "psi_right_energy": float(_trapezoid(psi_right ** 2, t)),
        }

    def phi_ternary(self, k: int = 3, ternary_phase: int = 0) -> np.ndarray:
        """平衡3進位相場。ternary_phase=0 のとき第3式 E_k(θ) と厳密に一致する。"""
        if ternary_phase not in (-1, 0, 1):
            raise ValueError("ternary_phase must be one of -1, 0, +1")
        return self.bridge.eq3_field_E_k(k) + TERNARY_ETA_0 * ternary_phase

    def hyp3_balanced_ternary(self, k: int = 3, ternary_phase: int = 0) -> dict[str, Any]:
        """仮説③: 平衡3進位相 {-1, 0, +1} と黄金比・1/(6*sqrt(3)) による調律（第3式ブリッジ）"""
        field = self.phi_ternary(k=k, ternary_phase=ternary_phase)
        return {
            "k": k,
            "ternary_phase": ternary_phase,
            "c_bias": self.c_bias,
            "phi": self.phi,
            "mean_val": float(np.mean(field)),
            "normalized_integral": float(abs(_trapezoid(field, self.bridge.theta)) / (2.0 * np.pi)),
        }

    def sakagami_bridge_check(self) -> dict[str, Any]:
        """公開ブリッジとの整合記録（第3式との差・第8式の循環率）。"""
        max_abs_diff = float(np.max(np.abs(
            self.phi_ternary(k=3, ternary_phase=0) - self.bridge.eq3_field_E_k(3)
        )))
        rate = self.bridge.eq8_holonomic_recirculation_integral()
        return {
            "eq3_vs_hyp3_max_abs_diff": max_abs_diff,
            "eq8_circulation_rate": rate,
            "eq8_abs_error_from_1": abs(rate - 1.0),
        }

    def hyp4_safe_return_damping(self, t: np.ndarray) -> dict[str, Any]:
        """仮説④: 可逆性・疲労配慮を組み込んだ後退波「安全回帰」減衰"""
        excess_fatigue = max(0.0, self.gov.fatigue - 0.5)
        g_ret = self.gov.reversibility * math.exp(-4.0 * excess_fatigue)
        rest_required = self.gov.fatigue >= 0.8
        if rest_required:
            g_ret *= 0.1

        psi_adv, psi_ret = self._advanced_retarded_waves(t, t_scale=1.0, reverse_sign=False)
        psi_safe = psi_adv + g_ret * psi_ret
        return {
            "g_ret": g_ret,
            "rest_required": rest_required,
            "psi_safe_mean": float(np.mean(psi_safe)),
            "psi_safe_energy": float(_trapezoid(psi_safe ** 2, t)),
        }

    def hyp5_valcuria_synced_wave(
        self,
        t: np.ndarray,
        t_cross: np.ndarray,
        current_vec: np.ndarray,
        magnetic_vec: np.ndarray,
    ) -> dict[str, Any]:
        """仮説⑤: 合成軸 alpha = T + F と時空同期 (t * exp(-gamma) @ t=1) を含む二重波"""
        sync_factor = math.exp(-self.gamma)
        f_vec = np.cross(current_vec, magnetic_vec)
        alpha_vec = t_cross + f_vec
        norm_alpha = float(np.linalg.norm(alpha_vec))

        wh_corr = self.wormhole_time_correction_v21(t)
        d_sync = 1.0 / (1.0 + abs(self.gamma) * float(np.mean(wh_corr)))

        psi_adv_s, _ = self._advanced_retarded_waves(t, t_scale=sync_factor, reverse_sign=False)
        _, psi_ret_r = self._advanced_retarded_waves(t, t_scale=sync_factor, reverse_sign=True)
        psi_valcuria = d_sync * (psi_adv_s + self.mu_alpha * norm_alpha * psi_ret_r)

        return {
            "symbolic_sync": "t*exp(-gamma)",
            "sync_factor": sync_factor,
            "F_fleming": f_vec.tolist(),
            "alpha_valcuria": alpha_vec.tolist(),
            "norm_alpha": norm_alpha,
            "d_sync": d_sync,
            "psi_valcuria_mean": float(np.mean(psi_valcuria)),
            "psi_valcuria_energy": float(_trapezoid(psi_valcuria ** 2, t)),
        }

    def hyp6_negative_wing_safety(self) -> dict[str, Any]:
        """仮説⑥: ネガティヴ双翼（Malicia・Nihilia・Umbra）安全装置監査"""
        m_factor = 1.0 if self.gov.premise_valid else 0.0
        denom = 1.0 + self.gov.meaning_inflation + 2.0 * self.gov.side_effect_risk
        safety_score = round((self.gov.transparency * m_factor) / denom, 6)
        audit = self.gov.audit_safety()
        return {
            "safety_score": safety_score,
            "audit_status": audit["status_code"],
            "safety_trip": audit["safety_trip"],
            "rest_required": audit["rest_required"],
            "trip_reasons": audit["trip_reasons"],
            "sustainability_score": audit["sustainability_score"],
        }

    def run_simulation(
        self,
        light_vec: list[float],
        gravity_vec: list[float],
        current_vec: Optional[list[float]],
        magnetic_vec: Optional[list[float]],
        mass: float,
        radius: float,
        ternary_phase: int,
    ) -> dict[str, Any]:
        l_arr = np.array(light_vec, dtype=float)
        g_arr = np.array(gravity_vec, dtype=float)
        if l_arr.shape != (3,) or g_arr.shape != (3,):
            raise ValueError("light_vec and gravity_vec must be 3D vectors")

        i_arr = np.array(current_vec, dtype=float) if current_vec is not None else l_arr.copy()
        b_arr = np.array(magnetic_vec, dtype=float) if magnetic_vec is not None else g_arr.copy()
        if i_arr.shape != (3,) or b_arr.shape != (3,):
            raise ValueError("current_vec and magnetic_vec must be 3D vectors")

        t_vals = np.linspace(0.0, 100.0, self.num_points)

        higgs = self.higgs_field_impact(t_vals)
        t_flow = self.time_flow_v21(t_vals, higgs)
        wh_energy = self.white_hole_energy_v21(t_vals)
        wh_corr = self.wormhole_time_correction_v21(t_vals)
        anti_grav = self.antimatter_repulsive_gravity(mass=mass, radius=radius)

        psi_dual = self.hyp1_dual_wave(t_vals)
        h2 = self.hyp2_right_hand_coupling(t_vals, l_arr, g_arr)
        h3 = self.hyp3_balanced_ternary(k=3, ternary_phase=ternary_phase)
        h4 = self.hyp4_safe_return_damping(t_vals)
        h5 = self.hyp5_valcuria_synced_wave(t_vals, np.array(h2["T_right_hand"], dtype=float), i_arr, b_arr)
        h6 = self.hyp6_negative_wing_safety()

        return {
            "version": self.version,
            "created_utc": self.created_utc,
            "classification": self.classification,
            "governance_input": asdict(self.gov),
            "sakagami_bridge": self.sakagami_bridge_check(),
            "v21_baseline_metrics": {
                "time_flow_mean": float(np.mean(t_flow)),
                "white_hole_energy_mean": float(np.mean(wh_energy)),
                "wormhole_correction_mean": float(np.mean(wh_corr)),
                "antimatter_repulsive_gravity_model": anti_grav,
            },
            "physical_reference": {
                "newtonian_point_mass": {
                    "mass_kg": float(mass),
                    "radius_m": float(radius),
                    "radial_acceleration_m_s2": anti_grav,
                    "coordinate_convention": "outward_positive",
                    "assumptions": "SI units; outside a Newtonian spherical source; no rotation",
                },
                "legacy_antimatter_metric": (
                    "Legacy name and value retained; its original sign convention is undefined. "
                    "It is not an observational result or evidence for repulsive antimatter gravity."
                ),
                "antihydrogen_observation": {
                    "result": "ALPHA-g observed antihydrogen falling toward Earth",
                    "source": "https://www.nature.com/articles/s41586-023-06527-1",
                    "scope": "Earth antihydrogen experiment; not a fit to these inputs",
                },
            },
            "hypothesis_1_dual_wave": {
                "w_adv": self.w_adv,
                "w_ret": self.w_ret,
                "psi_dual_mean": float(np.mean(psi_dual)),
                "psi_dual_energy": float(_trapezoid(psi_dual ** 2, t_vals)),
            },
            "hypothesis_2_right_hand_coupling": h2,
            "hypothesis_3_balanced_ternary": h3,
            "hypothesis_4_safe_return_damping": h4,
            "hypothesis_5_valcuria_synced_wave": h5,
            "hypothesis_6_negative_wing_safety": h6,
            "series": {
                "t_vals": t_vals.tolist(),
                "time_flow": t_flow.tolist(),
                "white_hole_energy": wh_energy.tolist(),
                "wormhole_correction": wh_corr.tolist(),
                "psi_dual": psi_dual.tolist(),
            },
        }


def content_digest(report: dict[str, Any]) -> str:
    """created_utc を除いた内容の SHA-256。同一入力なら実行ごとに同じ値になる。"""
    body = {k: v for k, v in report.items() if k != "created_utc"}
    serialized = json.dumps(body, ensure_ascii=False, indent=2, allow_nan=False, sort_keys=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def save_report(report: dict[str, Any], output_path: str) -> str:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)
    return content_digest(report)


def maybe_plot(report: dict[str, Any], plot_output: Optional[str]) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return

    s = report["series"]
    t_vals = np.array(s["t_vals"], dtype=float)
    plt.figure(figsize=(10, 5))
    plt.plot(t_vals, np.array(s["time_flow"], dtype=float), label="時間流モデル (v2.1継承)")
    plt.plot(t_vals, np.array(s["white_hole_energy"], dtype=float), label="WH減衰振動 (v2.1継承)", linestyle="dashed")
    plt.plot(t_vals, np.array(s["wormhole_correction"], dtype=float), label="WH時間流補正 (v2.1継承)", linestyle="dotted")
    plt.plot(t_vals, np.array(s["psi_dual"], dtype=float), label="先進・後退二重波 (仮説①)", alpha=0.8)
    plt.xlabel("時間 (t)")
    plt.ylabel("値")
    plt.title("TetsushiSakagami宇宙論 v3.00")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    if plot_output:
        out_p = Path(plot_output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(out_p, dpi=150)
    else:
        plt.show()
    plt.close()


def parse_vec3(text: str) -> list[float]:
    parts = [p.strip() for p in text.split(",")]
    if len(parts) != 3:
        raise ValueError("Vector must have 3 comma-separated floats")
    vals = [float(p) for p in parts]
    if not all(math.isfinite(v) for v in vals):
        raise ValueError("Vector components must be finite")
    return vals


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="TetsushiSakagami Cosmology v3.00")
    parser.add_argument("--light", type=str, default="1.0,0.0,0.0")
    parser.add_argument("--gravity", type=str, default="0.0,1.0,0.0")
    parser.add_argument("--current", type=str, default=None)
    parser.add_argument("--magnetic", type=str, default=None)
    parser.add_argument("--mass", type=float, default=1.0e24, help="Source mass in kg (SI reference)")
    parser.add_argument("--radius", type=float, default=1.0e7, help="Distance from source center in m (SI reference)")
    parser.add_argument("--gamma", type=float, default=0.05)
    parser.add_argument("--num-points", type=int, default=1000)
    parser.add_argument("--ternary-phase", type=int, default=0, choices=[-1, 0, 1])
    parser.add_argument("--reversibility", type=float, default=1.0)
    parser.add_argument("--fatigue", type=float, default=0.2)
    parser.add_argument("--transparency", type=float, default=1.0)
    parser.add_argument("--harmony", type=float, default=1.0)
    parser.add_argument("--meaning-inflation", type=float, default=0.1)
    parser.add_argument("--side-effect-risk", type=float, default=0.0)
    parser.add_argument("--invalid-premise", action="store_true")
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--plot-output", type=str, default=None)
    parser.add_argument("--output", type=str, default="tetsushi_cosmology_v3_00.json")
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    try:
        gov = CosmologyV300Governance(
            reversibility=args.reversibility,
            fatigue=args.fatigue,
            transparency=args.transparency,
            harmony=args.harmony,
            premise_valid=not args.invalid_premise,
            meaning_inflation=args.meaning_inflation,
            side_effect_risk=args.side_effect_risk,
        )
        model = TetsushiCosmologyV300(gov=gov, gamma=args.gamma, num_points=args.num_points)
        report = model.run_simulation(
            light_vec=parse_vec3(args.light),
            gravity_vec=parse_vec3(args.gravity),
            current_vec=parse_vec3(args.current) if args.current is not None else None,
            magnetic_vec=parse_vec3(args.magnetic) if args.magnetic is not None else None,
            mass=args.mass,
            radius=args.radius,
            ternary_phase=args.ternary_phase,
        )
        digest = save_report(report, args.output)
        if args.plot or args.plot_output:
            maybe_plot(report, args.plot_output)

        bridge = report["sakagami_bridge"]
        print("=== TetsushiSakagami宇宙論 v3.00 ===")
        print("Output        :", args.output)
        print("SHA-256       :", digest)
        print("Audit Status  :", report["hypothesis_6_negative_wing_safety"]["audit_status"])
        print("Safety Score  :", report["hypothesis_6_negative_wing_safety"]["safety_score"])
        print("Norm T (L×G)  :", report["hypothesis_2_right_hand_coupling"]["norm_T"])
        print("Norm alpha    :", report["hypothesis_5_valcuria_synced_wave"]["norm_alpha"])
        print("g_ret (Hyp4)  :", report["hypothesis_4_safe_return_damping"]["g_ret"])
        print("Bridge eq3 Δ  :", bridge["eq3_vs_hyp3_max_abs_diff"])
        print("Bridge eq8    :", bridge["eq8_circulation_rate"])
        return 0
    except Exception as exc:
        print("ERROR:", type(exc).__name__, str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
