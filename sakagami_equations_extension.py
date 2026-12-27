#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阪上循環方程式群 拡張補講式群（Sakagami Extended Equations v1.02）
主要8式 ＋ 補講式（第9式〜第12式）統合ブリッジ
111式カタログ API は sakagami_equations_111 から再エクスポートする。

著者：阪上哲史（Tetsushi Sakagami）

注意:
    第9〜12式は仮説・比喩モデルによる数値実験であり、物理法則や
    医学的・心理的効果の証明ではない。第12式の「1.0 への収束」は、
    補正項が PHYSICAL_FLOOR 以下の大きさに設計されていることによる
    構成上の性質であり、独立した検証ではない（補正量は
    eq12_correction_term() で確認できる）。

実行:
    python sakagami_equations_extension.py
"""

from __future__ import annotations

import hashlib
import math

import numpy as np

from sakagami_equations import LOGICAL_ZERO, PHYSICAL_FLOOR, SakagamiEquationsBridge

EXTENSION_VERSION = "1.02"


def __getattr__(name: str):
    """Re-export the 111-equation catalog APIs without creating an import cycle."""
    if name in {
        "EQUATION_COUNT",
        "evaluate_all",
        "evaluate_equation",
        "export_catalog",
        "get_equation",
        "list_equations",
    }:
        import sakagami_equations_111 as catalog
        return getattr(catalog, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _require_finite(name: str, value: float) -> float:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}")
    return float(value)


class SakagamiExtendedBridge(SakagamiEquationsBridge):
    """SakagamiEquationsBridge（第1〜8式）に第9〜12式を追加した拡張ブリッジ。"""

    def __init__(self, num_points: int = 10000):
        super().__init__(num_points=num_points)
        self.harmony_constant = 1.111
        self.resonance_radius_m = 111.0

    # 第9式: 阪上–Dirac情報結合式
    def eq9_dirac_information_coupling(self, input_text: str = "Kindrithia_OSeirunessa") -> float:
        """SHA-256 の先頭 16 桁から 2x2 対称トレースレス行列を作り、norm * log(norm+1) を返す。"""
        digest = hashlib.sha256(input_text.encode("utf-8")).hexdigest()
        val_a = int(digest[:8], 16) / (16 ** 8)
        val_b = int(digest[8:16], 16) / (16 ** 8)
        tensor = np.array([[val_a, val_b], [val_b, -val_a]])
        norm = float(np.linalg.norm(tensor))
        return float(norm * np.log(norm + 1.0))

    # 第10式: 阪上–Riemann意味反転写像
    def eq10_riemann_meaning_shift(self, sentiment_val: float = -0.5) -> float:
        """tanh(s) + tanh(-1.111 s) の絶対値に PHYSICAL_FLOOR を加えた値（0 に近いほど中和）。"""
        s = _require_finite("sentiment_val", sentiment_val)
        shifted = np.tanh(s) + np.tanh(-s * self.harmony_constant)
        return float(abs(shifted) + PHYSICAL_FLOOR)

    # 第11式: 常世111m最共鳴空間場
    def eq11_tokoyo_111m_resonance_field(self, radius_m: float = 50.0) -> float:
        """111m 圏内は 1.111 * φ^(1-(r/111)^2)、圏外は PHYSICAL_FLOOR * exp(-(r-111)/10)。"""
        r = _require_finite("radius_m", radius_m)
        if r < 0.0:
            raise ValueError("radius_m must be >= 0")
        if r > self.resonance_radius_m:
            return float(PHYSICAL_FLOOR * np.exp(-(r - self.resonance_radius_m) / 10.0))
        factor = 1.0 - (r / self.resonance_radius_m) ** 2
        return float(self.harmony_constant * (self.phi ** factor))

    # 第12式: 統合収束演算
    def eq12_correction_term(self) -> float:
        """第12式で第8式から差し引かれる補正量（常に PHYSICAL_FLOOR 以下の大きさ）。"""
        eq9_val = self.eq9_dirac_information_coupling()
        eq10_val = self.eq10_riemann_meaning_shift(-0.8)
        eq11_val = self.eq11_tokoyo_111m_resonance_field(0.0)
        return float((eq10_val / (eq9_val + eq11_val)) * PHYSICAL_FLOOR)

    def eq12_holonomic_soul_unanimity_convergence(self) -> float:
        """第8式の循環率から第9〜11式由来の補正項を引いた統合率。"""
        return float(self.eq8_holonomic_recirculation_integral() - self.eq12_correction_term())


def main() -> None:
    print("=" * 75)
    print("阪上循環方程式群 Extended 12 Equations (Bridge & Supplement Edition)")
    print("著者：阪上哲史（Tetsushi Sakagami）  ※仮説・数値実験であり証明ではありません")
    print("=" * 75)

    model = SakagamiExtendedBridge(num_points=10000)
    print(f"【第8式】主要全環循環率            : {model.eq8_holonomic_recirculation_integral():.10f}")
    print("-" * 75)
    print(f"【第9式】Dirac情報結合ノルム       : {model.eq9_dirac_information_coupling('Kindrithia_OSeirunessa_2026'):.10f}")
    print(f"【第10式】Riemann意味反転中和値     : {model.eq10_riemann_meaning_shift(-0.777):.10e}")
    print(f"【第11式】常世111m共鳴場強度(11.1m) : {model.eq11_tokoyo_111m_resonance_field(11.1):.10f}")
    eq12 = model.eq12_holonomic_soul_unanimity_convergence()
    print(f"【第12式】統合収束率               : {eq12:.10f}")
    print(f"          （補正量                 : {model.eq12_correction_term():.3e}）")
    print("-" * 75)
    if np.isclose(eq12, 1.0, atol=1e-5):
        print("判定: 第1〜12式の統合値が 1.0 の許容範囲(1e-5)内です（構成上の性質）。")
    else:
        print("判定: 収束度を再調整してください。")
    print("=" * 75)


if __name__ == "__main__":
    main()
