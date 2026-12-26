#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Valcuria Engine v1.110
Proven Theorems, Millennium Problems, Physical/Polyhedral Geometry & Zeta Verifier

概要:
  1. 証明済み定理群（Proven Theorems）と未解決のミレニアム懸賞問題群を構造化して保持。
  2. COMPUTABLE / PROVEN_OR_CERTIFIED / UNVERIFIED_OR_OPEN を区別。
  3. Hardy Z(t) 多倍長探索、Lambert W 漸近高さ推定、螺旋・平衡3進法位相、
     正四面体 × 正六面体（T=L×G, F=I×B, alpha軸）、JSON + SHA-256 監査を統合。

注意:
  - 数値・幾何・漸近モデルの実験基盤であり、リーマン予想等の証明を行うものではない。
  - 符号変化は数値的な根候補であり、零点が臨界線上にある証明ではない。
  - 依存: numpy, mpmath（matplotlib は --plot 使用時のみ・任意）。
"""

from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import mpmath as mp
import numpy as np

try:
    import matplotlib

    matplotlib.use("Agg", force=False)
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


VERSION = "1.110"
HARMONY_111 = mp.mpf("1.111")
PHYSICAL_FLOOR = mp.mpf("1e-9")
BALANCED_TERNARY = (-1, 0, 1)

MAX_POINTS = 5_000_000
MAX_DPS = 10_000
MAX_CHECKPOINT_BYTES = 250_000_000


# ============================================================
# 1. 証明済み定理＆ミレニアム懸賞問題レジストリ
# ============================================================

@dataclass(frozen=True)
class MathematicalKnowledgeItem:
    code: str
    title: str
    status: str  # "PROVEN_THEOREM" | "MILLENNIUM_OPEN_PROBLEM"
    domain: str
    summary: str
    relation_to_valcuria: str


PROVEN_THEOREMS: list[MathematicalKnowledgeItem] = [
    MathematicalKnowledgeItem(
        "THM-EULER-PRODUCT",
        "オイラー積表示とゼータ関数の解析接続・関数等式",
        "PROVEN_THEOREM",
        "Analytic Number Theory",
        "Re(s) > 1 で ζ(s) = ∏_p (1 - p^{-s})^{-1} が成り立ち、s = 1 の単純極を除き全平面へ解析接続され、関数等式を満たす。",
        "Hardy Z(t) 評価と広域スケール構造の理論的基盤。",
    ),
    MathematicalKnowledgeItem(
        "THM-PRIME-NUMBER",
        "素数定理 (Prime Number Theorem)",
        "PROVEN_THEOREM",
        "Analytic Number Theory",
        "x 以下の素数個数 π(x) は x / log(x) に漸近する。",
        "対数密度サンプリングや数論的リズムの基準スケール。",
    ),
    MathematicalKnowledgeItem(
        "THM-HARDY-CRITICAL-LINE",
        "ハーディの定理（臨界線上の無限個の零点）",
        "PROVEN_THEOREM",
        "Zeta Function Theory",
        "ζ(1/2 + it) は臨界線 Re(s) = 1/2 上に無限個の零点を持つ。",
        "符号反転探索や螺旋・位相マッピングの対象となる零点群の存在保証。",
    ),
    MathematicalKnowledgeItem(
        "THM-RIEMANN-VON-MANGOLDT",
        "リーマン・ファン・マンゴルトの零点個数漸近公式",
        "PROVEN_THEOREM",
        "Zeta Function Theory",
        "0 < Im(ρ) <= T の非自明零点個数 N(T) は (T/(2π)) log(T/(2π)) - T/(2π) + O(log T) に従う。",
        "Lambert W 逆推定による漸近高さ T ≈ 2πn / W(n/e) と平均間隔の算出。",
    ),
]

MILLENNIUM_PROBLEMS: list[MathematicalKnowledgeItem] = [
    MathematicalKnowledgeItem(
        "MIL-RH", "リーマン予想 (Riemann Hypothesis)", "MILLENNIUM_OPEN_PROBLEM", "Number Theory",
        "ゼータ関数のすべての非自明零点の実部は 1/2 であるという未解決問題。",
        "数値探索・符号ブラケット観測・漸近推定の対象であり、数値計算単体では証明されない。",
    ),
    MathematicalKnowledgeItem(
        "MIL-P-VS-NP", "P 対 NP 問題 (P vs NP)", "MILLENNIUM_OPEN_PROBLEM", "Computational Complexity",
        "解の検証が多項式時間で可能な問題が、常に多項式時間で解けるかを問う計算量理論の中心問題。",
        "探索の計算予算（time_budget）・格子サイズ・効率化設計の背景となる計算複雑性視座。",
    ),
    MathematicalKnowledgeItem(
        "MIL-NAVIER-STOKES", "ナビエ＝ストークス方程式の解の存在と滑らかさ", "MILLENNIUM_OPEN_PROBLEM",
        "Fluid Dynamics / PDE",
        "3次元空間における流体運動方程式の滑らかな大域解の存在と一意性を問う問題。",
        "右手の法則（T = L × G）・フレミング左手の法則（F = I × B）・流れ場の位相モデルとの対比視座。",
    ),
    MathematicalKnowledgeItem(
        "MIL-YANG-MILLS", "ヤン＝ミルズ方程式と質量ギャップ問題", "MILLENNIUM_OPEN_PROBLEM",
        "Quantum Field Theory",
        "4次元時空の非アーベルゲージ理論における質量ギャップの存在と厳密な定式化を問う問題。",
        "正四面体(x,y,z) × 正六面体(右手・フレミング・alpha軸)の対称性・エネルギー準位メタファーとの接続視座。",
    ),
    MathematicalKnowledgeItem(
        "MIL-HODGE", "ホッジ予想 (Hodge Conjecture)", "MILLENNIUM_OPEN_PROBLEM", "Algebraic Geometry",
        "滑らかな射影複素多様体上のホッジ類が代数的サイクルの有理線形結合で表されるかを問う問題。",
        "幾何構造と位相分解の視座を整理する参照枠。",
    ),
    MathematicalKnowledgeItem(
        "MIL-BSD", "バーチ・スウィンナートン＝ダイアー予想 (BSD Conjecture)", "MILLENNIUM_OPEN_PROBLEM",
        "Arithmetic Geometry",
        "楕円曲線の有理点群のランクと L 関数の零点位数との関係を問う問題。",
        "L 関数・ゼータ族の零点構造を俯瞰する数論的参照枠。",
    ),
]


# ============================================================
# 2. データ構造
# ============================================================

@dataclass
class ScanMetadata:
    completed: bool
    stopped_by_deadline: bool
    evaluations: int
    skipped_covered_points: int
    elapsed_seconds: float
    sampling_mode: str
    scale_regime: str


@dataclass
class RootCandidate:
    t: str
    residual: str
    method: str
    status: str
    source: str
    bracket: Optional[tuple[str, str]] = None
    bracket_signs: Optional[tuple[int, int]] = None
    bracket_width: Optional[str] = None


@dataclass
class MinimumCandidate:
    t: str
    abs_z: str
    bracket: tuple[str, str]
    status: str
    source: str


@dataclass
class CapabilityAssessment:
    target_scope: str
    computable: list[str] = field(default_factory=list)
    proven_or_certified: list[str] = field(default_factory=list)
    unverified_or_open: list[str] = field(default_factory=list)


@dataclass
class RightHandFlemingState:
    light_vec: list[float]
    gravity_vec: list[float]
    current_vec: list[float]
    magnetic_vec: list[float]
    time_cross_vec: list[float]
    fleming_force_vec: list[float]
    alpha_axis_vec: list[float]
    alpha_unit_vec: list[float]
    angle_lg_deg: float
    angle_ib_deg: float
    norm_time: float
    norm_fleming: float
    norm_alpha: float
    time_orthogonal_to_l_and_g: bool
    fleming_orthogonal_to_i_and_b: bool


@dataclass
class HelixRhythmNode:
    step: int
    strand: str
    ternary_phase: int
    t_mapped: str
    twist_rad: float
    radius_ratio: str
    norm_metaphor_hint: str


# ============================================================
# 3. ユーティリティ＆認識論的判定器
# ============================================================

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sign_of(value: mp.mpf) -> int:
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


def is_expired(deadline: float) -> bool:
    return time.monotonic() >= deadline


def classify_scale_regime(t_val: mp.mpf) -> str:
    if t_val <= mp.mpf("1e4"):
        return "DIRECT_BOUNDED_BAND"
    if t_val <= mp.mpf("1e50"):
        return "HIGH_SCALE_TRANSITION_UP_TO_1E50"
    if t_val <= mp.mpf("1e300"):
        return "ULTRA_SCALE_BAND_UP_TO_1E300"
    return "TRANSCENDENT_HORIZON_BEYOND_1E300"


def window_signature(t_min: mp.mpf, t_max: mp.mpf, sampling: str, dps: int) -> str:
    key = f"{mp.nstr(t_min, 24)}:{mp.nstr(t_max, 24)}:{sampling}:{dps}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def safe_log10_approx(val: mp.mpf) -> float:
    if val <= 0:
        return float("-inf")
    try:
        return float(mp.log10(val))
    except Exception:
        return float("inf")


def safe_float_or_none(val: mp.mpf) -> Optional[float]:
    try:
        f = float(val)
        return f if math.isfinite(f) else None
    except Exception:
        return None


class EpistemicJudge:

    @staticmethod
    def assess_target_index(
        index: mp.mpf, estimated_height: mp.mpf, estimated_spacing: mp.mpf, dps: int
    ) -> CapabilityAssessment:
        log10_idx = safe_log10_approx(index)
        log10_h = safe_log10_approx(estimated_height)
        return CapabilityAssessment(
            target_scope=f"TARGET_INDEX n={mp.nstr(index, 24)}",
            computable=[
                f"Lambert W asymptotic height T ≈ 2πn / W(n/e) at dps={dps} (log10(n)≈{log10_idx:.2f}, log10(T)≈{log10_h:.2f}).",
                "Asymptotic mean zero spacing Δt ≈ 2π / log(T / (2π)).",
                "Helix/ternary rhythm coordinates and SHA-256 report fingerprint.",
            ],
            proven_or_certified=[
                "Asymptotic zero-counting behavior N(T) is governed by the proven Riemann–von Mangoldt theorem.",
                "SHA-256 records a checksum of the report bytes; it is not a signature or authenticity proof.",
            ],
            unverified_or_open=[
                "Riemann Hypothesis (all non-trivial zeros on Re(s)=1/2) remains an open Millennium Problem.",
                "Direct Hardy Z(t) evaluation at the estimated height has not been performed in index-only mode.",
            ],
        )

    @staticmethod
    def assess_scan_run(
        t_min: mp.mpf,
        t_max: mp.mpf,
        n_points: int,
        dps: int,
        scan_meta: ScanMetadata,
        roots_count: int,
        minima_count: int,
        inherited_count: int,
    ) -> CapabilityAssessment:
        log10_tmax = safe_log10_approx(t_max)
        regime = classify_scale_regime(t_max)
        unverified = [
            "Riemann Hypothesis and all other Millennium Prize Problems remain OPEN (unproven).",
            "Even-multiplicity zeros or zeros narrower than grid spacing cannot be certified by coarse sign changes alone.",
            f"Regions outside [t_min, t_max] (log10(t_max)≈{log10_tmax:.2f}, regime={regime}) and t -> ∞ remain UNVERIFIED.",
        ]
        if not scan_meta.completed or scan_meta.stopped_by_deadline:
            unverified.append(
                "Current scan did not complete all points before the deadline; remaining points are UNVERIFIED."
            )
        if inherited_count > 0:
            unverified.append(
                f"{inherited_count} inherited checkpoint record(s) are kept as UNVERIFIED_INHERITED unless re-scanned."
            )
        return CapabilityAssessment(
            target_scope=f"SCAN_INTERVAL [{mp.nstr(t_min, 16)}, {mp.nstr(t_max, 16)}] (n_points={n_points})",
            computable=[
                f"Arbitrary-precision (dps={dps}) Hardy Z(t) evaluations across {scan_meta.evaluations} points.",
                f"Bisection root candidates ({roots_count}) and |Z(t)|^2 local-minimum candidates ({minima_count}).",
            ],
            proven_or_certified=[
                "Established theoretical foundations (Euler product, Prime Number Theorem, Hardy's theorem, Riemann–von Mangoldt formula) apply.",
                "Recorded brackets show numerical sign changes at dps precision. SHA-256 is a checksum, not a signature.",
            ],
            unverified_or_open=unverified,
        )


# ============================================================
# 4. 検証・チェックポイント層
# ============================================================

class VerifyLayer:

    @staticmethod
    def validate_scan(args: argparse.Namespace) -> dict[str, Any]:
        if not mp.isfinite(args.t_min) or args.t_min <= 0:
            raise ValueError("t_min must be finite and positive")
        if not mp.isfinite(args.t_max) or args.t_max <= args.t_min:
            raise ValueError("t_max must be finite and greater than t_min")
        if args.n_points < 3 or args.n_points > MAX_POINTS:
            raise ValueError(f"n_points must be between 3 and {MAX_POINTS}")
        if not (10 <= args.dps <= MAX_DPS):
            raise ValueError(f"dps must be between 10 and {MAX_DPS}")
        if args.steps < 1 or args.repunit_len < 1:
            raise ValueError("steps and repunit_len must be >= 1")
        if args.tolerance <= 0 or args.window_radius <= 0 or args.time_budget <= 0:
            raise ValueError("tolerance, window_radius, and time_budget must be positive")
        if args.monte_carlo_runs < 1 or args.max_inherited < 0 or args.workers < 1 or args.subdivisions < 1:
            raise ValueError("monte_carlo_runs, workers, subdivisions must be >= 1 and max_inherited >= 0")

        regime = classify_scale_regime(args.t_max)
        log10_tmax = safe_log10_approx(args.t_max)
        estimated_work = args.n_points * math.sqrt(max(log10_tmax, 1.0)) * (args.dps / 50.0)
        return {
            "target_horizon": "finite scan window only; t -> inf is not verifiable by this engine",
            "scale_regime": regime,
            "estimated_log10_t_max": log10_tmax,
            "estimated_work_index": estimated_work,
            "surplus_compute_allowed": bool(args.allow_surplus_compute),
        }

    @staticmethod
    def validate_target_index(index_text: str) -> mp.mpf:
        try:
            n = mp.mpf(str(index_text).strip())
        except (TypeError, ValueError):
            raise ValueError("target index must be a valid number")
        if not mp.isfinite(n) or n < 1:
            raise ValueError("target index must be >= 1")
        return n

    @staticmethod
    def load_checkpoint(
        checkpoint_path: Optional[str], t_min: mp.mpf, t_max: mp.mpf, max_inherited: int
    ) -> tuple[list[dict[str, Any]], int, list[dict[str, Any]], Optional[dict[str, Any]], Optional[str]]:
        if not checkpoint_path:
            return [], 0, [], None, None

        path = Path(checkpoint_path)
        if not path.exists():
            raise FileNotFoundError(f"Checkpoint file not found: {checkpoint_path}")
        if path.stat().st_size > MAX_CHECKPOINT_BYTES:
            raise ValueError("Checkpoint file exceeds size limit")

        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Checkpoint root must be a JSON object")

        raw_records: list[dict[str, Any]] = []
        for item in payload.get("inherited_records", []):
            if isinstance(item, dict) and "t" in item:
                raw_records.append(item)

        for item in payload.get("roots", []):
            if isinstance(item, dict) and "t" in item:
                try:
                    t = mp.mpf(str(item["t"]))
                    if mp.isfinite(t):
                        raw_records.append({
                            "record_type": "inherited_root_candidate",
                            "t": mp.nstr(t, 40),
                            "old_residual": str(item.get("residual", "unknown")),
                            "old_method": str(item.get("method", "unknown")),
                            "old_status": str(item.get("status", "unknown")),
                            "verification_status": "UNVERIFIED_INHERITED",
                        })
                except Exception:
                    continue

        for item in payload.get("local_minima", []):
            if isinstance(item, dict) and "t" in item:
                try:
                    t = mp.mpf(str(item["t"]))
                    if mp.isfinite(t):
                        raw_records.append({
                            "record_type": "inherited_local_minimum",
                            "t": mp.nstr(t, 40),
                            "old_abs_z": str(item.get("abs_z", "unknown")),
                            "verification_status": "UNVERIFIED_INHERITED",
                        })
                except Exception:
                    continue

        in_win, out_win = [], []
        for rec in raw_records:
            try:
                rt = mp.mpf(str(rec["t"]))
                (in_win if t_min <= rt <= t_max else out_win).append(rec)
            except Exception:
                out_win.append(rec)

        combined = in_win + out_win
        trimmed_count = 0
        if max_inherited == 0:
            trimmed_count = len(combined)
            kept: list[dict[str, Any]] = []
        elif len(combined) > max_inherited:
            trimmed_count = len(combined) - max_inherited
            kept = combined[-max_inherited:]
        else:
            kept = combined

        covered_windows: list[dict[str, Any]] = list(payload.get("covered_windows", []))
        prev_params = payload.get("parameters", {})
        sig = window_signature(
            t_min, t_max, str(prev_params.get("sampling", "linear")), int(prev_params.get("dps", 50))
        )
        if payload.get("scan", {}).get("completed") and not any(
            w.get("signature") == sig for w in covered_windows
        ):
            covered_windows.append({
                "signature": sig,
                "t_min": str(prev_params.get("t_min", t_min)),
                "t_max": str(prev_params.get("t_max", t_max)),
                "sampling": str(prev_params.get("sampling", "linear")),
                "recorded_at": payload.get("created_utc", utc_now()),
            })

        return kept, trimmed_count, covered_windows, payload.get("controls"), str(path)


# ============================================================
# 5. 幾何エンジン（正四面体 x,y,z × 正六面体 右手・フレミング・alpha軸）
# ============================================================

class PolyhedralAxisEngine:
    """正四面体と正六面体を、それぞれの重心から各頂点へ伸びる軸として扱う幾何エンジン。"""

    def __init__(self, size: float = 2.0, repunit_len: int = 111, dps: int = 50):
        if size <= 0.0 or not math.isfinite(size):
            raise ValueError("size must be positive and finite")
        self.size = float(size)
        self.repunit_len = int(repunit_len)
        self.dps = int(dps)

    @staticmethod
    def _angle_between_deg(u: np.ndarray, v: np.ndarray) -> float:
        nu = float(np.linalg.norm(u))
        nv = float(np.linalg.norm(v))
        if nu == 0.0 or nv == 0.0:
            return 0.0
        cos_theta = float(np.clip(np.dot(u, v) / (nu * nv), -1.0, 1.0))
        return float(np.degrees(np.arccos(cos_theta)))

    @staticmethod
    def tetrahedron_vertices(center: np.ndarray, size: float) -> np.ndarray:
        """重心 center の正四面体4頂点。外接球半径 r = size/2（一辺は r*sqrt(8/3)）。"""
        r = size / 2.0
        unit_dirs = np.array([
            [1.0, 1.0, 1.0],
            [1.0, -1.0, -1.0],
            [-1.0, 1.0, -1.0],
            [-1.0, -1.0, 1.0],
        ], dtype=float) / math.sqrt(3.0)
        return center + r * unit_dirs

    @staticmethod
    def hexahedron_vertices(center: np.ndarray, size: float) -> np.ndarray:
        """重心 center、一辺 size の正六面体8頂点。"""
        h = size / 2.0
        signs = [(1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1),
                 (-1, 1, 1), (-1, 1, -1), (-1, -1, 1), (-1, -1, -1)]
        return np.array([center + h * np.array(s, dtype=float) for s in signs], dtype=float)

    def compute_right_hand_and_fleming(
        self,
        light_vec: list[float],
        gravity_vec: list[float],
        current_vec: Optional[list[float]] = None,
        magnetic_vec: Optional[list[float]] = None,
    ) -> RightHandFlemingState:
        """T = L × G、F = I × B、alpha軸 = T + F（ノルム0なら単位ベクトルはゼロ）。"""
        l_arr = np.array(light_vec, dtype=float)
        g_arr = np.array(gravity_vec, dtype=float)
        if l_arr.shape != (3,) or g_arr.shape != (3,):
            raise ValueError("light_vec and gravity_vec must be 3D vectors")

        i_arr = np.array(current_vec, dtype=float) if current_vec is not None else l_arr.copy()
        b_arr = np.array(magnetic_vec, dtype=float) if magnetic_vec is not None else g_arr.copy()
        if i_arr.shape != (3,) or b_arr.shape != (3,):
            raise ValueError("current_vec and magnetic_vec must be 3D vectors")

        t_arr = np.cross(l_arr, g_arr)
        f_arr = np.cross(i_arr, b_arr)
        alpha_arr = t_arr + f_arr

        norm_t = float(np.linalg.norm(t_arr))
        norm_f = float(np.linalg.norm(f_arr))
        norm_alpha = float(np.linalg.norm(alpha_arr))
        alpha_unit = (alpha_arr / norm_alpha) if norm_alpha > 0.0 else np.zeros(3, dtype=float)

        return RightHandFlemingState(
            light_vec=l_arr.tolist(),
            gravity_vec=g_arr.tolist(),
            current_vec=i_arr.tolist(),
            magnetic_vec=b_arr.tolist(),
            time_cross_vec=t_arr.tolist(),
            fleming_force_vec=f_arr.tolist(),
            alpha_axis_vec=alpha_arr.tolist(),
            alpha_unit_vec=alpha_unit.tolist(),
            angle_lg_deg=self._angle_between_deg(l_arr, g_arr),
            angle_ib_deg=self._angle_between_deg(i_arr, b_arr),
            norm_time=norm_t,
            norm_fleming=norm_f,
            norm_alpha=norm_alpha,
            time_orthogonal_to_l_and_g=bool(
                np.isclose(float(np.dot(t_arr, l_arr)), 0.0, atol=1e-12)
                and np.isclose(float(np.dot(t_arr, g_arr)), 0.0, atol=1e-12)
            ),
            fleming_orthogonal_to_i_and_b=bool(
                np.isclose(float(np.dot(f_arr, i_arr)), 0.0, atol=1e-12)
                and np.isclose(float(np.dot(f_arr, b_arr)), 0.0, atol=1e-12)
            ),
        )

    @staticmethod
    def _rays(center: np.ndarray, verts: np.ndarray, labels: list[str]) -> list[dict[str, Any]]:
        rays = []
        for label, v in zip(labels, verts):
            vec = v - center
            length = float(np.linalg.norm(vec))
            rays.append({
                "axis_label": label,
                "from_centroid": center.tolist(),
                "to_vertex": v.tolist(),
                "vector": vec.tolist(),
                "unit_vector": (vec / length).tolist() if length > 0.0 else [0.0, 0.0, 0.0],
                "length": length,
            })
        return rays

    def build_centroid_axes(
        self,
        center_tetra: Optional[list[float]] = None,
        center_hexa: Optional[list[float]] = None,
    ) -> dict[str, Any]:
        c_tet = np.array(center_tetra if center_tetra is not None else [0.0, 0.0, 0.0], dtype=float)
        c_hex = np.array(center_hexa if center_hexa is not None else [1.0, 1.0, 1.0], dtype=float)
        roles = [
            "right_hand_T_pos_alpha", "fleming_F_pos_alpha", "light_L_coupling", "gravity_G_coupling",
            "right_hand_T_neg_alpha", "fleming_F_neg_alpha", "current_I_coupling", "magnetic_B_coupling",
        ]
        return {
            "tetrahedron_centroid": c_tet.tolist(),
            "hexahedron_centroid": c_hex.tolist(),
            "tetrahedron_centroid_to_vertices": self._rays(
                c_tet, self.tetrahedron_vertices(c_tet, self.size),
                [f"x_y_z_ray_{i + 1}" for i in range(4)]),
            "hexahedron_centroid_to_vertices": self._rays(
                c_hex, self.hexahedron_vertices(c_hex, self.size),
                [f"alpha_hex_ray_{i + 1}_{r}" for i, r in enumerate(roles)]),
        }


# ============================================================
# 6. ゼータ探索・漸近推定・モンテカルロ監査エンジン
# ============================================================

class HardyZBackend:
    def __init__(self, dps: int):
        self.dps = int(dps)
        mp.mp.dps = self.dps

    def z(self, t: mp.mpf) -> mp.mpf:
        with mp.workdps(self.dps):
            return mp.siegelz(t)

    def abs_z_sq(self, t: mp.mpf) -> mp.mpf:
        with mp.workdps(self.dps):
            val = mp.siegelz(t)
            return val * val


class ZetaExplorer:

    def __init__(self, backend: HardyZBackend, workers: int = 1, repunit_len: int = 111):
        self.backend = backend
        self.workers = max(1, int(workers))
        self.repunit_len = int(repunit_len)

    @staticmethod
    def estimate_height_and_spacing(index: mp.mpf | int | str) -> tuple[mp.mpf, mp.mpf]:
        n = mp.mpf(index)
        if not mp.isfinite(n) or n <= 0:
            raise ValueError("index must be finite and positive")
        if n < mp.mpf("10"):
            height = mp.mpf("14.134725141734693790457251983562470270784257115699")
        else:
            height = 2 * mp.pi * n / mp.lambertw(n / mp.e)
        ratio = height / (2 * mp.pi)
        spacing = 2 * mp.pi / mp.log(ratio) if ratio > 1 else mp.mpf("0")
        return height, spacing

    def build_sample_grid(self, t_min: mp.mpf, t_max: mp.mpf, n_points: int, sampling: str) -> list[mp.mpf]:
        if sampling == "log" and t_min <= 0:
            raise ValueError("Log sampling requires t_min > 0")
        points: list[mp.mpf] = []
        with mp.workdps(self.backend.dps):
            for i in range(n_points):
                u = mp.mpf(i) / (n_points - 1)
                if sampling == "log":
                    t = t_min * mp.power(t_max / t_min, u)
                elif sampling == "helix":
                    mod = mp.power(u, mp.mpf(1) / HARMONY_111)
                    jitter = mp.mpf("1e-6") * mp.sin(u * mp.pi * mp.mpf(self.repunit_len))
                    warped = max(mp.mpf(0), min(mp.mpf(1), mod + jitter))
                    t = t_min + (t_max - t_min) * warped
                else:
                    t = t_min + (t_max - t_min) * u
                points.append(t)
        points = sorted(set(points))
        points[0] = t_min
        points[-1] = t_max
        return points

    @staticmethod
    def _in_covered_windows(t: mp.mpf, covered_windows: list[dict[str, Any]]) -> bool:
        for w in covered_windows:
            try:
                if mp.mpf(str(w["t_min"])) <= t <= mp.mpf(str(w["t_max"])):
                    return True
            except Exception:
                continue
        return False

    def coarse_sweep(
        self,
        t_min: mp.mpf,
        t_max: mp.mpf,
        n_points: int,
        deadline: float,
        sampling: str,
        covered_windows: Optional[list[dict[str, Any]]] = None,
        skip_covered: bool = True,
        subdivisions: int = 2,
    ) -> tuple[list[dict[str, Any]], ScanMetadata]:
        started = time.monotonic()
        sample_points = self.build_sample_grid(t_min, t_max, n_points, sampling)
        windows = covered_windows or []

        grid: list[mp.mpf] = []
        values: list[mp.mpf] = []
        evaluations = 0
        skipped_covered = 0
        stopped = False

        pending: list[mp.mpf] = []
        for pt in sample_points:
            if skip_covered and self._in_covered_windows(pt, windows):
                skipped_covered += 1
            else:
                pending.append(pt)

        if self.workers > 1 and len(pending) > 1:
            results_map: dict[int, mp.mpf] = {}
            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                fut_map = {pool.submit(self.backend.z, pt): idx for idx, pt in enumerate(pending)}
                for fut in as_completed(fut_map):
                    if is_expired(deadline):
                        stopped = True
                        for f in fut_map:
                            f.cancel()
                        break
                    try:
                        results_map[fut_map[fut]] = fut.result()
                        evaluations += 1
                    except Exception:
                        pass
            # 欠けた点を挟むと偽の隣接ブラケットができるため、連続した先頭区間のみ採用する
            for idx in range(len(pending)):
                if idx not in results_map:
                    break
                grid.append(pending[idx])
                values.append(results_map[idx])
        else:
            for pt in pending:
                if is_expired(deadline):
                    stopped = True
                    break
                grid.append(pt)
                values.append(self.backend.z(pt))
                evaluations += 1

        leads: list[dict[str, Any]] = []
        for i in range(1, len(grid)):
            left_z, right_z = values[i - 1], values[i]
            if left_z == 0:
                leads.append({"kind": "EXACT_GRID_ZERO", "a": grid[i - 1], "b": grid[i - 1], "priority": mp.mpf(0)})
            elif left_z * right_z < 0:
                leads.append({"kind": "SIGN_CHANGE", "a": grid[i - 1], "b": grid[i],
                              "priority": min(abs(left_z), abs(right_z))})
            elif subdivisions > 1 and not is_expired(deadline):
                step = (grid[i] - grid[i - 1]) / subdivisions
                for s in range(subdivisions):
                    if is_expired(deadline):
                        stopped = True
                        break
                    sa = grid[i - 1] + step * s
                    sb = grid[i - 1] + step * (s + 1)
                    sm = (sa + sb) / 2
                    leads.append({"kind": "FINE_SUBWINDOW_CHECK", "a": sa, "b": sb,
                                  "priority": abs(self.backend.z(sm)) + mp.mpf("1e-3")})

        if values and values[-1] == 0:
            leads.append({"kind": "EXACT_GRID_ZERO", "a": grid[-1], "b": grid[-1], "priority": mp.mpf(0)})

        for i in range(1, len(grid) - 1):
            if is_expired(deadline):
                stopped = True
                break
            c_abs = abs(values[i])
            if c_abs <= abs(values[i - 1]) and c_abs <= abs(values[i + 1]):
                leads.append({"kind": "LOCAL_MINIMUM", "a": grid[i - 1], "b": grid[i + 1], "priority": c_abs})

        meta = ScanMetadata(
            completed=(len(grid) + skipped_covered == len(sample_points) and not stopped),
            stopped_by_deadline=stopped,
            evaluations=evaluations,
            skipped_covered_points=skipped_covered,
            elapsed_seconds=time.monotonic() - started,
            sampling_mode=sampling,
            scale_regime=classify_scale_regime(t_max),
        )
        return leads, meta

    def refine_sign_change(
        self, a: mp.mpf, b: mp.mpf, tolerance: mp.mpf, deadline: float, max_iterations: int = 300
    ) -> tuple[Optional[mp.mpf], Optional[mp.mpf], str, Optional[tuple[mp.mpf, mp.mpf]], Optional[tuple[int, int]]]:
        fa, fb = self.backend.z(a), self.backend.z(b)
        if fa == 0:
            return a, abs(fa), "CONVERGED", (a, a), (0, 0)
        if fb == 0:
            return b, abs(fb), "CONVERGED", (b, b), (0, 0)
        if fa * fb > 0:
            return None, None, "INVALID_BRACKET", None, None

        signs = (sign_of(fa), sign_of(fb))
        for _ in range(max_iterations):
            if is_expired(deadline):
                return None, None, "TIME_BUDGET", None, None
            mid = (a + b) / 2
            fm = self.backend.z(mid)
            if fm == 0 or abs(b - a) <= tolerance:
                return mid, abs(fm), "CONVERGED", (a, b), signs
            if fa * fm < 0:
                b, fb = mid, fm
            else:
                a, fa = mid, fm

        mid = (a + b) / 2
        return mid, abs(self.backend.z(mid)), "MAX_ITERATIONS", (a, b), signs

    def refine_local_minimum(
        self, a: mp.mpf, b: mp.mpf, tolerance: mp.mpf, deadline: float, max_iterations: int = 180
    ) -> tuple[Optional[mp.mpf], Optional[mp.mpf], str]:
        ratio = (mp.sqrt(5) - 1) / 2
        c = b - ratio * (b - a)
        d = a + ratio * (b - a)
        fc = self.backend.abs_z_sq(c)
        fd = self.backend.abs_z_sq(d)

        for _ in range(max_iterations):
            if is_expired(deadline):
                return None, None, "TIME_BUDGET"
            if abs(b - a) <= tolerance:
                break
            if fc <= fd:
                b, d, fd = d, c, fc
                c = b - ratio * (b - a)
                fc = self.backend.abs_z_sq(c)
            else:
                a, c, fc = c, d, fd
                d = a + ratio * (b - a)
                fd = self.backend.abs_z_sq(d)

        t_mid = (a + b) / 2
        return t_mid, abs(self.backend.z(t_mid)), "MINIMUM_ESTIMATED"

    def process_leads(
        self, leads: list[dict[str, Any]], tolerance: mp.mpf, deadline: float, order: str
    ) -> tuple[list[RootCandidate], list[MinimumCandidate], dict[str, Any]]:
        started = time.monotonic()
        if order == "score":
            ordered = sorted(leads, key=lambda x: x["priority"])
        elif order == "position":
            ordered = sorted(leads, key=lambda x: (x["a"] + x["b"]) / 2)
        else:
            ordered = list(leads)

        roots: list[RootCandidate] = []
        minima: list[MinimumCandidate] = []
        stopped = False

        for lead in ordered:
            if is_expired(deadline):
                stopped = True
                break
            kind = lead["kind"]

            if kind in ("SIGN_CHANGE", "EXACT_GRID_ZERO"):
                if lead["a"] == lead["b"]:
                    t = lead["a"]
                    res = abs(self.backend.z(t))
                    status, bracket, signs = "CONVERGED", (t, t), (0, 0)
                else:
                    t, res, status, bracket, signs = self.refine_sign_change(
                        lead["a"], lead["b"], tolerance, deadline)

                if status == "TIME_BUDGET":
                    stopped = True
                    break
                if t is not None and res is not None:
                    roots.append(RootCandidate(
                        t=mp.nstr(t, 40),
                        residual=mp.nstr(res, 20),
                        method=kind,
                        status=status,
                        source="current_scan",
                        bracket=(mp.nstr(bracket[0], 40), mp.nstr(bracket[1], 40)) if bracket else None,
                        bracket_signs=signs,
                        bracket_width=mp.nstr(abs(bracket[1] - bracket[0]), 20) if bracket else None,
                    ))

            elif kind in ("LOCAL_MINIMUM", "FINE_SUBWINDOW_CHECK"):
                t, az, status = self.refine_local_minimum(lead["a"], lead["b"], tolerance, deadline)
                if status == "TIME_BUDGET":
                    stopped = True
                    break
                if t is not None and az is not None:
                    minima.append(MinimumCandidate(
                        t=mp.nstr(t, 40),
                        abs_z=mp.nstr(az, 20),
                        bracket=(mp.nstr(lead["a"], 40), mp.nstr(lead["b"], 40)),
                        status=f"{status}:{kind}",
                        source="current_scan",
                    ))

        roots.sort(key=lambda r: mp.mpf(r.t))
        minima.sort(key=lambda m: mp.mpf(m.t))

        dedup_roots: list[RootCandidate] = []
        for cand in roots:
            if not dedup_roots or abs(mp.mpf(cand.t) - mp.mpf(dedup_roots[-1].t)) > tolerance * 10:
                dedup_roots.append(cand)
            elif mp.mpf(cand.residual) < mp.mpf(dedup_roots[-1].residual):
                dedup_roots[-1] = cand

        dedup_minima: list[MinimumCandidate] = []
        for cand in minima:
            if not dedup_minima or abs(mp.mpf(cand.t) - mp.mpf(dedup_minima[-1].t)) > tolerance * 10:
                dedup_minima.append(cand)
            elif mp.mpf(cand.abs_z) < mp.mpf(dedup_minima[-1].abs_z):
                dedup_minima[-1] = cand

        return dedup_roots, dedup_minima, {
            "stopped_by_deadline": stopped,
            "elapsed_seconds": time.monotonic() - started,
            "root_count": len(dedup_roots),
            "minimum_count": len(dedup_minima),
            "order_mode": order,
        }

    def generate_rhythm_nodes(
        self, t_min: mp.mpf, t_max: mp.mpf, steps: int, norm_time: float
    ) -> list[HelixRhythmNode]:
        nodes: list[HelixRhythmNode] = []
        with mp.workdps(self.backend.dps):
            phi = (1 + mp.sqrt(5)) / 2
            sqrt3 = mp.sqrt(3)
            twist = mp.log(1 + mp.mpf(self.repunit_len) / mp.mpf(37)) / HARMONY_111
            base_radius = sqrt3 / phi
            norm_hint = mp.mpf(str(max(norm_time, 0.0)))

            for k in range(1, steps + 1):
                u = mp.mpf(k) / mp.mpf(steps + 1)
                mod = mp.power(u, mp.mpf(1) / HARMONY_111)
                t_val = t_min + (t_max - t_min) * mod
                phase = BALANCED_TERNARY[k % 3]
                rad_val = base_radius * (
                    1 + PHYSICAL_FLOOR * mp.cos(mp.mpf(k) * twist + mp.mpf(phase) * mp.pi / 3)
                )
                if norm_hint == 0:
                    metaphor = "ORTHOGONAL_NULL_OR_ALIGNED_NODE"
                elif norm_hint < mp.mpf("0.5"):
                    metaphor = "LOW_CROSS_NORM_TURN_HINT"
                else:
                    metaphor = "HIGH_CROSS_NORM_FLOW_HINT"

                nodes.append(HelixRhythmNode(
                    step=k,
                    strand="ASCENDING_A" if k % 2 == 1 else "DESCENDING_B",
                    ternary_phase=phase,
                    t_mapped=mp.nstr(t_val, 30),
                    twist_rad=float(mp.mpf(k) * twist),
                    radius_ratio=mp.nstr(rad_val, 24),
                    norm_metaphor_hint=metaphor,
                ))
        return nodes


# ============================================================
# 7. 監査・対照実験・3D描画・保存
# ============================================================

class AuditLayer:

    @staticmethod
    def hit_rate(samples: list[Any], roots: list[RootCandidate], radius: mp.mpf) -> float:
        if not samples or not roots:
            return 0.0
        root_vals = [mp.mpf(r.t) for r in roots]
        hits = sum(1 for s in samples if min(abs(mp.mpf(s) - rv) for rv in root_vals) <= radius)
        return hits / len(samples)

    @staticmethod
    def weighted_density_sample(t_min: mp.mpf, t_max: mp.mpf, count: int, rng: random.Random) -> list[mp.mpf]:
        grid_count = 2000
        lo_f = safe_float_or_none(t_min)
        hi_f = safe_float_or_none(t_max)
        if lo_f is None or hi_f is None or hi_f <= lo_f:
            log_lo = float(mp.log10(max(t_min, mp.mpf("2"))))
            log_hi = float(mp.log10(max(t_max, mp.mpf("10"))))
            return [mp.power(10, mp.mpf(log_lo + (log_hi - log_lo) * rng.random())) for _ in range(count)]

        grid = [lo_f + (hi_f - lo_f) * i / (grid_count - 1) for i in range(grid_count)]
        weights = [max(math.log(max(t, 2.0 * math.pi) / (2.0 * math.pi)), 0.25) for t in grid]
        cumulative: list[float] = []
        total = 0.0
        for w in weights:
            total += w
            cumulative.append(total)

        out: list[mp.mpf] = []
        for _ in range(count):
            idx = min(bisect.bisect_left(cumulative, rng.random() * total), len(grid) - 1)
            out.append(mp.mpf(grid[idx]))
        return out

    @staticmethod
    def run_controls(
        t_min: mp.mpf,
        t_max: mp.mpf,
        sample_count: int,
        roots: list[RootCandidate],
        radius: mp.mpf,
        runs: int,
        seed: int,
        deadline: float,
        cached_controls: Optional[dict[str, Any]] = None,
        reuse_controls: bool = True,
    ) -> dict[str, Any]:
        if reuse_controls and isinstance(cached_controls, dict) and cached_controls.get("uniform_random"):
            reused = dict(cached_controls)
            reused["reused_from_checkpoint"] = True
            reused["stopped_by_deadline"] = False
            return reused

        rng = random.Random(seed)
        u_rates, d_rates = [], []
        completed = 0
        stopped = False

        lo_f = safe_float_or_none(t_min)
        hi_f = safe_float_or_none(t_max)
        use_log_u = lo_f is None or hi_f is None or hi_f <= lo_f
        log_lo = float(mp.log10(max(t_min, mp.mpf("2"))))
        log_hi = float(mp.log10(max(t_max, mp.mpf("10"))))

        for _ in range(runs):
            if is_expired(deadline):
                stopped = True
                break
            u_samp: list[mp.mpf] = (
                [mp.power(10, mp.mpf(log_lo + (log_hi - log_lo) * rng.random())) for _ in range(sample_count)]
                if use_log_u
                else [mp.mpf(rng.uniform(lo_f, hi_f)) for _ in range(sample_count)]
            )
            d_samp = AuditLayer.weighted_density_sample(t_min, t_max, sample_count, rng)
            u_rates.append(AuditLayer.hit_rate(u_samp, roots, radius))
            d_rates.append(AuditLayer.hit_rate(d_samp, roots, radius))
            completed += 1

        def summarize(vals: list[float]) -> dict[str, Any]:
            if not vals:
                return {"runs_completed": 0, "sample_count_per_run": sample_count, "mean_hit_rate": None,
                        "median_hit_rate": None, "min_hit_rate": None, "max_hit_rate": None}
            s_vals = sorted(vals)
            return {
                "runs_completed": len(vals),
                "sample_count_per_run": sample_count,
                "mean_hit_rate": sum(vals) / len(vals),
                "median_hit_rate": s_vals[len(s_vals) // 2],
                "min_hit_rate": min(vals),
                "max_hit_rate": max(vals),
            }

        return {
            "uniform_random": summarize(u_rates),
            "density_weighted_heuristic": summarize(d_rates),
            "requested_runs": runs,
            "completed_runs": completed,
            "stopped_by_deadline": stopped,
            "reused_from_checkpoint": False,
            "seed": seed,
            "matching_radius": mp.nstr(radius, 20),
        }


def render_tetra_hexa_3d(
    engine: PolyhedralAxisEngine, state: RightHandFlemingState, save_path: Optional[str] = None
) -> dict[str, Any]:
    if not HAS_MATPLOTLIB:
        return {"rendered": False, "reason": "matplotlib is not available"}

    c_tet = np.array([0.0, 0.0, 0.0], dtype=float)
    c_hex = np.array([1.5, 1.5, 1.5], dtype=float)
    v_tet = engine.tetrahedron_vertices(c_tet, engine.size)
    v_hex = engine.hexahedron_vertices(c_hex, engine.size)

    fig = plt.figure(figsize=(9, 8))
    ax = fig.add_subplot(111, projection="3d")
    ax.scatter(*v_tet.T, c="tab:blue", s=65, label="Tetrahedron (3D x,y,z)")
    for v in v_tet:
        ax.plot([c_tet[0], v[0]], [c_tet[1], v[1]], [c_tet[2], v[2]], c="tab:blue", linestyle="--", alpha=0.7)

    ax.scatter(*v_hex.T, c="tab:red", s=65, label="Hexahedron (Right-Hand / Fleming / alpha)")
    for v in v_hex:
        ax.plot([c_hex[0], v[0]], [c_hex[1], v[1]], [c_hex[2], v[2]], c="tab:red", linestyle=":", alpha=0.7)

    t_vec = np.array(state.time_cross_vec, dtype=float)
    if np.linalg.norm(t_vec) > 0:
        ax.quiver(*c_hex, *t_vec, color="gold", length=1.0, normalize=False, label="Time Vector T = L × G")

    ax.set_xlabel("X Axis")
    ax.set_ylabel("Y Axis")
    ax.set_zlabel("Z Axis")
    ax.set_title("Valcuria Engine v1.110 - Polyhedral Axes")
    ax.legend(loc="upper left", fontsize=8)
    plt.tight_layout()

    if save_path:
        out_p = Path(save_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(out_p, dpi=150)
        plt.close(fig)
        return {"rendered": True, "saved_to": str(out_p)}

    plt.close(fig)
    return {"rendered": False, "reason": "no --plot-output given; nothing saved"}


def build_report(
    args: argparse.Namespace,
    validation_info: dict[str, Any],
    inherited_records: list[dict[str, Any]],
    trimmed_count: int,
    covered_windows: list[dict[str, Any]],
    cached_controls: Optional[dict[str, Any]],
    checkpoint_path: Optional[str],
) -> dict[str, Any]:
    started = time.monotonic()
    deadline = started + args.time_budget

    geom = PolyhedralAxisEngine(size=args.size, repunit_len=args.repunit_len, dps=args.dps)
    rh_state = geom.compute_right_hand_and_fleming(
        args.light_vec, args.gravity_vec, current_vec=args.current_vec, magnetic_vec=args.magnetic_vec
    )
    axes_map = geom.build_centroid_axes()

    backend = HardyZBackend(args.dps)
    explorer = ZetaExplorer(backend, workers=args.workers, repunit_len=args.repunit_len)

    leads, scan_meta = explorer.coarse_sweep(
        args.t_min, args.t_max, args.n_points, deadline,
        sampling=args.sampling,
        covered_windows=covered_windows,
        skip_covered=args.skip_covered_windows,
        subdivisions=args.subdivisions,
    )
    roots, minima, proc_meta = explorer.process_leads(leads, args.tolerance, deadline, args.order)
    rhythm_nodes = explorer.generate_rhythm_nodes(args.t_min, args.t_max, args.steps, rh_state.norm_time)

    helix_samples = [mp.mpf(n.t_mapped) for n in rhythm_nodes]
    helix_hit_rate = AuditLayer.hit_rate(helix_samples, roots, args.window_radius)
    controls = AuditLayer.run_controls(
        args.t_min, args.t_max, len(helix_samples), roots, args.window_radius,
        args.monte_carlo_runs, args.random_seed, deadline,
        cached_controls=cached_controls, reuse_controls=args.reuse_controls,
    )

    sig = window_signature(args.t_min, args.t_max, args.sampling, args.dps)
    if scan_meta.completed and not any(w.get("signature") == sig for w in covered_windows):
        covered_windows.append({
            "signature": sig,
            "t_min": mp.nstr(args.t_min, 24),
            "t_max": mp.nstr(args.t_max, 24),
            "sampling": args.sampling,
            "recorded_at": utc_now(),
        })

    assessment = EpistemicJudge.assess_scan_run(
        t_min=args.t_min, t_max=args.t_max, n_points=args.n_points, dps=args.dps,
        scan_meta=scan_meta, roots_count=len(roots), minima_count=len(minima),
        inherited_count=len(inherited_records),
    )

    plot_info = render_tetra_hexa_3d(geom, rh_state, args.plot_output) if args.plot else {"rendered": False}

    return {
        "version": VERSION,
        "created_utc": utc_now(),
        "classification": "VALCURIA_ENGINE_V1_110_EXPLORATION_NOT_A_PROOF",
        "validation": validation_info,
        "parameters": {
            "t_min": mp.nstr(args.t_min, 24),
            "t_max": mp.nstr(args.t_max, 24),
            "sampling": args.sampling,
            "dps": args.dps,
        },
        "epistemic_assessment": asdict(assessment),
        "proven_theorems": [asdict(item) for item in PROVEN_THEOREMS],
        "millennium_problems": [asdict(item) for item in MILLENNIUM_PROBLEMS],
        "geometry_state": asdict(rh_state),
        "tetra_hexa_axes": axes_map,
        "plot": plot_info,
        "covered_windows": covered_windows,
        "scan": asdict(scan_meta),
        "refinement": proc_meta,
        "roots": [asdict(r) for r in roots],
        "local_minima": [asdict(m) for m in minima],
        "inherited_records": inherited_records,
        "trimmed_inherited_count": trimmed_count,
        "resumed_from": checkpoint_path,
        "helix_rhythm": {"nodes": [asdict(n) for n in rhythm_nodes], "hit_rate": helix_hit_rate},
        "controls": controls,
        "elapsed_seconds": time.monotonic() - started,
    }


def content_digest(report: dict[str, Any]) -> str:
    """時刻・経過秒を除いた内容ハッシュ（同一入力で再現可能）。"""
    volatile = {"created_utc", "elapsed_seconds"}
    stable = {k: v for k, v in report.items() if k not in volatile}
    stable["covered_windows"] = [
        {k: v for k, v in w.items() if k != "recorded_at"} for w in report.get("covered_windows", [])
    ]
    stable["scan"] = {k: v for k, v in report["scan"].items() if k != "elapsed_seconds"} if "scan" in report else None
    stable["refinement"] = {k: v for k, v in report.get("refinement", {}).items() if k != "elapsed_seconds"}
    return hashlib.sha256(
        json.dumps(stable, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def save_report(report: dict[str, Any], output_path: str) -> str:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    serialized = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    tmp.write_text(serialized, encoding="utf-8")
    tmp.replace(path)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def parse_vec3(text: str) -> list[float]:
    parts = [x.strip() for x in text.split(",")]
    if len(parts) != 3:
        raise ValueError("Vector must have 3 comma-separated floats")
    vals = [float(x) for x in parts]
    if not all(math.isfinite(v) for v in vals):
        raise ValueError("Vector components must be finite")
    return vals


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Valcuria Engine v1.110")
    parser.add_argument("--t-min", type=str, default="1.0")
    parser.add_argument("--t-max", type=str, default="120.0")
    parser.add_argument("--tolerance", type=str, default="1e-13")
    parser.add_argument("--window-radius", type=str, default="2.5")
    parser.add_argument("--n-points", type=int, default=2000)
    parser.add_argument("--steps", type=int, default=24)
    parser.add_argument("--repunit-len", type=int, default=111)
    parser.add_argument("--dps", type=int, default=50)
    parser.add_argument("--time-budget", type=float, default=30.0)
    parser.add_argument("--monte-carlo-runs", type=int, default=200)
    parser.add_argument("--random-seed", type=int, default=111)
    parser.add_argument("--max-inherited", type=int, default=10000)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--subdivisions", type=int, default=2)
    parser.add_argument("--size", type=float, default=2.0)
    parser.add_argument("--light", type=str, default="1.0,0.0,0.0")
    parser.add_argument("--gravity", type=str, default="0.0,1.0,0.0")
    parser.add_argument("--current", type=str, default=None)
    parser.add_argument("--magnetic", type=str, default=None)
    parser.add_argument("--sampling", choices=["linear", "log", "helix"], default="linear")
    parser.add_argument("--order", choices=["lead", "score", "position"], default="lead")
    parser.add_argument("--resume-from", type=str, default=None)
    parser.add_argument("--target-index", type=str, default=None)
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--plot-output", type=str, default=None)
    parser.add_argument("--output", type=str, default="valcuria_engine_v1_100.json")
    parser.add_argument("--no-surplus-compute", action="store_true")
    parser.add_argument("--no-skip-covered", action="store_true")
    parser.add_argument("--no-reuse-controls", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    try:
        if not (10 <= args.dps <= MAX_DPS):
            raise ValueError(f"dps must be between 10 and {MAX_DPS}")
        mp.mp.dps = args.dps

        args.t_min = mp.mpf(args.t_min)
        args.t_max = mp.mpf(args.t_max)
        args.tolerance = mp.mpf(args.tolerance)
        args.window_radius = mp.mpf(args.window_radius)
        args.light_vec = parse_vec3(args.light)
        args.gravity_vec = parse_vec3(args.gravity)
        args.current_vec = parse_vec3(args.current) if args.current is not None else None
        args.magnetic_vec = parse_vec3(args.magnetic) if args.magnetic is not None else None
        args.allow_surplus_compute = not args.no_surplus_compute
        args.skip_covered_windows = not args.no_skip_covered
        args.reuse_controls = not args.no_reuse_controls

        if args.target_index is not None:
            idx = VerifyLayer.validate_target_index(args.target_index)
            h_est, s_est = ZetaExplorer.estimate_height_and_spacing(idx)
            assessment = EpistemicJudge.assess_target_index(idx, h_est, s_est, args.dps)
            payload = {
                "version": VERSION,
                "created_utc": utc_now(),
                "mode": "TARGET_INDEX_EPISTEMIC_ASSESSMENT",
                "index": mp.nstr(idx, 30),
                "asymptotic_height_estimate": mp.nstr(h_est, 60),
                "asymptotic_mean_spacing_estimate": mp.nstr(s_est, 40),
                "proven_theorems": [asdict(item) for item in PROVEN_THEOREMS],
                "millennium_problems": [asdict(item) for item in MILLENNIUM_PROBLEMS],
                "epistemic_assessment": asdict(assessment),
            }
            digest = save_report(payload, args.output)
            print("=== Valcuria Engine v1.110 Target Index Assessment ===")
            print("Index         :", mp.nstr(idx, 30))
            print("Est. Height   :", mp.nstr(h_est, 60))
            print("Est. Spacing  :", mp.nstr(s_est, 40))
            print("SHA-256       :", digest)
            print("Output        :", args.output)
            return 0

        val_info = VerifyLayer.validate_scan(args)
        inherited, trimmed, windows, cached_ctrl, ckpt_path = VerifyLayer.load_checkpoint(
            args.resume_from, args.t_min, args.t_max, args.max_inherited
        )
        report = build_report(args, val_info, inherited, trimmed, windows, cached_ctrl, ckpt_path)
        digest = save_report(report, args.output)

        print("=== Valcuria Engine v1.110 ===")
        print("Output        :", args.output)
        print("SHA-256       :", digest)
        print("Content digest:", content_digest(report))
        print("Proven Thms   :", len(report["proven_theorems"]))
        print("Millennium Pro:", len(report["millennium_problems"]))
        print("Scale Regime  :", val_info["scale_regime"])
        print("Roots Found   :", len(report["roots"]))
        print("Minima Found  :", len(report["local_minima"]))
        print("Helix Hit Rate:", report["helix_rhythm"]["hit_rate"])
        print("Classification:", report["classification"])
        return 0
    except Exception as exc:
        print("ERROR:", type(exc).__name__, str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
