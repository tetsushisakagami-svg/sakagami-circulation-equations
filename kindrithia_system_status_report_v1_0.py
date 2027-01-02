#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
===============================================================================
KINDRITHIA System Status Report v1.1
Sakagami Circulation Equations - Public Validation Environment Status
===============================================================================

目的
----
sakagami-circulation-equations リポジトリの現在の状態を、
存在するファイルと記録済みの限界に基づいて報告する。

この報告はファイルの有無と宣言済みスコープの記録であり、
数学的証明、物理的妥当性、独立再現、査読の代わりではない。
===============================================================================
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

VERSION = "1.1"
ROOT = Path(__file__).resolve().parent

PUBLIC_FILES = (
    "README.md",
    "LICENSE",
    "VERSIONS.md",
    "llms.txt",
    "machine_readable.json",
    "sakagami_equations.py",
    "sakagami_equations_111.py",
    "equations_111_catalog.json",
    "sakagami_equations_11111.py",
    "equations_11111_manifest.json",
    "valcuria_engine_v1_100.py",
    "kindrithia_charter_practical_v1_003.py",
    "KINDRITHIA_CHARTER_PRACTICAL_1_003.txt",
    "kindrithia_canonical_guard_v1_004.py",
    "kindrithia_canonical_finalize_v1_005.py",
)

GENERATED_FILES = (
    "kindrithia_manifest_v1_003.json",
    "kindrithia_canonical_verification.json",
    "kindrithia_manifest_sha256.txt",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _file_status(name: str) -> dict:
    path = ROOT / name
    return {
        "file": name,
        "present": path.is_file(),
        "status": "PRESENT" if path.is_file() else "MISSING",
    }


def generate_status_report() -> dict:
    """Inspect the public tree and report observed file presence."""
    public = [_file_status(name) for name in PUBLIC_FILES]
    generated = [_file_status(name) for name in GENERATED_FILES]
    missing_public = [item["file"] for item in public if not item["present"]]
    generated_present = all(item["present"] for item in generated)
    generated_partial = any(item["present"] for item in generated) and not generated_present

    if missing_public:
        overall = "HOLD_MISSING_PUBLIC_FILES"
    elif generated_partial:
        overall = "HOLD_PARTIAL_CANONICAL_ARTIFACTS"
    elif generated_present:
        overall = "CANONICAL_ARTIFACTS_PRESENT_UNVERIFIED_HERE"
    else:
        overall = "READY_TO_FINALIZE"

    return {
        "schema": "kindrithia-system-status-report-v1",
        "version": VERSION,
        "generated_at": utc_now(),
        "project": {
            "name": "Sakagami Circulation Equations",
            "repository": "tetsushisakagami-svg/sakagami-circulation-equations",
            "laboratory_version": "4.104",
            "language_composition": {
                "python": "主実装 + 検証フレームワーク",
                "c": "Juno-Val Audit Core および補助診断コード",
                "json": "マニフェスト + レポート形式",
                "text": "宣誓正本 + ドキュメント",
            },
        },
        "observed_files": {
            "public": public,
            "generated_canonical_artifacts": generated,
            "missing_public": missing_public,
        },
        "research_stance": {
            "numerical_checks": "SELECTED_INPUTS_ONLY",
            "physical_validity": "NOT_PERFORMED",
            "independent_replication": "NOT_PERFORMED",
            "peer_reviewed": False,
            "parameter_tuning": "NOT_CLAIMED",
        },
        "public_validation_environment": {
            "overall_status": overall,
            "notes": [
                "Canonical artifacts are generated only by an explicit finalize run.",
                "SHA-256 detects later byte changes; it is not a signature or eternal storage.",
                "Presence of LICENSE or README does not prove scientific claims.",
            ],
        },
        "scientific_integrity_declarations": {
            "openai_certification": "NONE_CONFIRMED",
            "independent_third_party_verification": "NOT_PERFORMED",
            "code_review_support": "Dialogue-based AI support may have been used; this is not independent replication",
            "falsification_memory": "RETENTION_POLICY_ACTIVE",
            "past_observations": [
                {
                    "id": "EQ8-OBSERVED-081649658",
                    "value": 0.81649658,
                    "status": "RESOLVED_INPUT_ERROR",
                    "retention": "RECORD_KEPT_NO_DURATION_GUARANTEE",
                    "note": "sqrt3 was checked as sqrt2; record kept",
                }
            ],
        },
        "fail_closed_design_properties": {
            "hash_verification": "Real data only - no temporary hashes",
            "single_mismatch": "Immediately halts execution",
            "status_on_failure": "FAIL_CLOSED",
            "canonical_confirmation": "Only after ALL checks pass",
            "eternal_storage_guarantee": False,
            "design_philosophy": "Transparency over promises",
        },
        "summary": {
            "STATUS": overall,
            "SCIENTIFIC_INTEGRITY_POLICY": "DECLARED",
            "FAIL_CLOSED_DESIGN": "IMPLEMENTED_IN_GUARD_AND_FINALIZE",
            "PHYSICAL_STATUS": "UNVERIFIED",
            "INDEPENDENT_REPLICATION": "NOT_PERFORMED",
            "PEER_REVIEW": "NOT_PERFORMED",
        },
    }


def main() -> int:
    report = generate_status_report()
    print("=" * 80)
    print(f"KINDRITHIA System Status Report v{VERSION}")
    print("=" * 80)
    print()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print()
    print("=" * 80)
    print("This report inspects files and declared limits.")
    print("It does not certify mathematics, physics, or independent replication.")
    print("=" * 80)
    print()
    return 0 if not report["observed_files"]["missing_public"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
