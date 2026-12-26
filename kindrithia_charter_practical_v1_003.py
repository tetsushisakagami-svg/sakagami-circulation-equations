#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
🌌 統合宣誓正本（実務版）v1.003（最終固定）
KINDRITHIA-CHARTER-PRACTICAL-1.003

GC-CORE Charter Compiler
— Sustainability / Reversibility / Non-Coercion 対応 —

■ 互換性：
v1.001 / v1.002

■ 追加機能（6要素）：
1. 本文固定
2. SHA-256検証
3. 版互換チェック
4. 正規化
5. 差分検知
6. 自己整合診断

【実装背景】
本書は、阪上循環方程式群の研究における
科学的誠実性と記録方針を宣言する
正本候補の検査補助です。永続保存や物理的妥当性は保証しません。

三原則（永続性・可逆性・非強制）は運用方針であり、
あらゆる時間軸での検証再現を保証するものではありません。
"""

import hashlib
import json
import unicodedata
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List

# ============================================================
# 🌌 GC-CORE 三原則
# ============================================================

PRINCIPLES = (
    "SUSTAINABILITY",   # 永続性
    "REVERSIBILITY",    # 可逆性
    "NON_COERCION",     # 非強制
)

# ============================================================
# 本文（Canonical Body）
# 正本は KINDRITHIA_CHARTER_PRACTICAL_1_003.txt を唯一の供給元とする。
# 埋め込み本文と正本ファイルが食い違うと、ハッシュ検査が意味を失う。
# ============================================================

CANONICAL_BODY_PATH = Path(__file__).resolve().parent / "KINDRITHIA_CHARTER_PRACTICAL_1_003.txt"
COMPILER_VERSION = "1.003.1"


def load_canonical_body(path: Path = CANONICAL_BODY_PATH) -> str:
    return path.read_text(encoding="utf-8")


BODY = load_canonical_body()

# ============================================================
# 正規化（互換維持の要）
# ============================================================

def normalize(text: str) -> str:
    """
    Unicode NFC 正規化と改行統一。
    バージョン間互換性を確保。
    """
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text

# ============================================================
# SHA-256 ハッシング
# ============================================================

def sha256(text: str) -> str:
    """本文のSHA-256ハッシュを計算"""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

# ============================================================
# 版情報
# ============================================================

@dataclass(frozen=True)
class CharterVersion:
    """版バージョン管理"""
    version: str
    sha256: str
    description: str
    date: str

KNOWN_VERSIONS = [
    CharterVersion(
        "1.001",
        "42f7b25a6b8216213965245bf5471afaa83ac414cfd639d3bb324bc7c1d98286",
        "Initial canonical charter",
        "2026-08-01"
    ),
    CharterVersion(
        "1.002",
        "UNKNOWN",
        "Compatibility version (runtime detection)",
        "2026-08-15"
    ),
    CharterVersion(
        "1.003",
        "3f8ee2c55500cc5b8d8f2e209900e63f5ca47c1b973ea70003a9ef310559c105",
        "Canonical body file KINDRITHIA_CHARTER_PRACTICAL_1_003.txt",
        "2026-09-01"
    ),
]

# ============================================================
# 差分検知
# ============================================================

def diff_ratio(old: str, new: str) -> float:
    """
    2つのテキスト間の一致率を計算。
    互換性判定に使用。
    """
    matches = sum(a == b for a, b in zip(old, new))
    return matches / max(len(old), len(new)) if max(len(old), len(new)) > 0 else 1.0

# ============================================================
# 自己整合診断
# ============================================================

def integrity_check(body: str) -> Dict:
    """
    本文の整合性を総合診断。
    """
    normalized = normalize(body)
    hash_value = sha256(normalized)

    matched_versions = [
        v.version
        for v in KNOWN_VERSIONS
        if len(v.sha256) == 64 and hash_value == v.sha256
    ]

    return {
        "principles": list(PRINCIPLES),
        "hash": hash_value,
        "compatible_with_previous": bool(matched_versions),
        "matched_versions": matched_versions,
        "length": len(normalized),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "HASH_MATCHED" if matched_versions else "HASH_NOT_IN_KNOWN_VERSIONS",
        "physical_validation": "NOT_PERFORMED",
        "independent_replication": "NOT_PERFORMED",
    }

# ============================================================
# 版の詳細情報
# ============================================================

def get_version_info() -> List[Dict]:
    """登録済みバージョン情報をJSON形式で返す"""
    return [asdict(v) for v in KNOWN_VERSIONS]

# ============================================================
# レポート生成
# ============================================================

def generate_report(body: str, output_dir: Path = None) -> Path:
    """
    統合宣誓正本の検証レポートを生成。
    JSON形式で完全に記録。
    """
    if output_dir is None:
        output_dir = Path.cwd() / "kindrithia_charter_output"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    normalized_body = normalize(body)
    integrity = integrity_check(normalized_body)
    versions = get_version_info()
    
    report = {
        "charter_type": "KINDRITHIA-CHARTER-PRACTICAL",
        "version": "1.003",
        "status": "CANONICAL_CANDIDATE",
        "compiler_version": COMPILER_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "principles": list(PRINCIPLES),
        "integrity": integrity,
        "known_versions": versions,
        "body_preview": normalized_body[:200] + "..." if len(normalized_body) > 200 else normalized_body,
        "sha256": sha256(normalized_body),
        "application": {
            "project": "Sakagami Circulation Equations",
            "repo_public": "sakagami-circulation-equations",
            "repo_private": "CONSISTENCY-FREAK-2.000-AUDIT-REPORT-",
            "verification_framework": 4,
            "scientific_integrity": "POLICY_DECLARED",
            "transparency": "POLICY_DECLARED",
            "physical_validation": "NOT_PERFORMED",
            "independent_replication": "NOT_PERFORMED",
        },
    }
    
    report_path = output_dir / "kindrithia_charter_report_v1_003.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )
    
    return report_path

# ============================================================
# 実行部
# ============================================================

def main() -> int:
    """
    統合宣誓正本の検証と報告。
    """
    print("=" * 80)
    print("🌌 統合宣誓正本（実務版）v1.003（正本ファイル照合）")
    print("KINDRITHIA-CHARTER-PRACTICAL-1.003")
    print("=" * 80)
    print()
    
    # 正規化と整合性チェック
    normalized_body = normalize(BODY)
    result = integrity_check(normalized_body)
    
    print("【GC-CORE 三原則】")
    for i, principle in enumerate(result["principles"], 1):
        print(f"  {i}. {principle}")
    print()
    
    print("【整合性検査】")
    print(f"  SHA-256: {result['hash']}")
    print(f"  既知ハッシュ一致: {'YES' if result['compatible_with_previous'] else 'NO'}")
    print(f"  本文長: {result['length']} chars")
    print(f"  ステータス: {result['status']}")
    print(f"  タイムスタンプ: {result['timestamp']}")
    print()
    
    print("【登録済みバージョン】")
    for v in get_version_info():
        print(f"  v{v['version']}: {v['description']} ({v['date']})")
    print()
    
    print("【適用対象】")
    print("  📚 公開版: sakagami-circulation-equations")
    print("  🔐 非公開版: CONSISTENCY-FREAK-2.000-AUDIT-REPORT-")
    print("  🔬 検証フレームワーク: 4段階統合")
    print("  🤝 第三者検証: NOT_PERFORMED（公式認証・独立再現は未確認）")
    print()
    
    # レポート生成
    report_path = generate_report(normalized_body)
    print(f"【レポート生成】")
    print(f"  📁 {report_path}")
    print()
    
    print("=" * 80)
    print("統合宣誓正本 v1.003 のハッシュ照合を実行しました。")
    print("   物理的妥当性・独立再現・永久保存は保証しません。")
    print("=" * 80)
    print()
    
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
