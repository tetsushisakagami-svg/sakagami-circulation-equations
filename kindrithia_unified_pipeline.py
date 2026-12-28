#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kindrithia Unified Pipeline v1.0
KINDRITHIA-UNIFIED-PIPELINE-1.0
Verification Laboratory v3.300

Three-layer package for deterministic, paper-style hypothesis annotation
reports and machine-readable AI logs over the four public catalog tiers:

    Tier 1  eq1–eq8         観測・数値検算対象
    Tier 2  eq9–eq111       仮説 / physical_validity: NOT_VERIFIED
    Tier 3  eq112–eq11111   仮説 / physical_validity: NOT_VERIFIED
    Tier 4  {0..10}^{111}   仮説 / NOT_VERIFIED / LAZY_SYMBOLIC_BIGINT_BIJECTION

Layers
------
1. Logic Layer       : axiom-pattern checks and fail-closed tier verification
2. Translation Layer : equation / lattice state → UniverseState → AI log
3. Publication Layer : Markdown annotation memo + JSON ledger + SHA-256

Generated texts are structured academic-style hypothesis annotation memos.
They are not peer-reviewed papers, physically proven laws, or a final
physical theory. SHA-256 values are checksums, not signatures.

Run:
    python3 kindrithia_unified_pipeline.py --eq 1
    python3 kindrithia_unified_pipeline.py --eq 112 --ai-log
    python3 kindrithia_unified_pipeline.py --lattice-index 0
    python3 kindrithia_unified_pipeline.py --eq 9 --timestamp 2026-12-27T00:00:00 --json
    python3 kindrithia_unified_pipeline.py --conjecture TC-CIRC-01 --timestamp 2026-12-27T00:00:00 --json
    python3 kindrithia_unified_pipeline.py --lattice-4x-index 0 --timestamp 2026-12-27T00:00:00 --json
    python3 kindrithia_unified_pipeline.py --lattice-mode 0 --base-class 0 --ai-log
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from textwrap import dedent
from typing import Any, Dict, Literal, Mapping

from sakagami_equations_111 import (
    CORE_LABEL,
    DEFAULT_NUM_POINTS,
    HYPOTHESIS_LABEL,
    PHYSICAL_VALIDITY,
)
from sakagami_equations_11111 import (
    EQUATION_COUNT as CATALOG_11111_COUNT,
    canonical_digest_float,
    evaluate_equation as evaluate_equation_11111,
    get_equation as get_equation_11111,
)
from sakagami_equations_11_pow_111 import (
    LATTICE_DIMENSION,
    MATERIALIZATION_MODE,
    TOTAL_MODES,
    TOTAL_MODES_STR,
    evaluate_lattice_mode,
    index_to_mode_tuple,
)

PACKAGE_ID = "KINDRITHIA-UNIFIED-PIPELINE-1.0"
AI_LOG_PACKAGE_ID = "KINDRITHIA-AI-LOG-TRANSLATOR-1.0"
PIPELINE_VERSION = "1.0"
LABORATORY_VERSION = "3.300"
AUTHOR = "Tetsushi Sakagami"
ANNOTATION_BANNER = (
    "[Kindrithia Unified Pipeline — Structured Annotation Record; "
    "physical_validity: NOT_VERIFIED for Tier 2–4]"
)
HISTORY_VALUE = 0.81649658
HISTORY_STATUS = "RESOLVED_INPUT_ERROR"
DEFAULT_TIMESTAMP = "1970-01-01T00:00:00"
Label = Literal["観測", "推論", "仮説", "比喩（詩型）"]
VALID_LABELS: tuple[str, ...] = ("観測", "推論", "仮説", "比喩（詩型）")
TIER1_EPISTEMIC = CORE_LABEL
TIER_HYPOTHESIS_EPISTEMIC = HYPOTHESIS_LABEL

FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
)


# ============================================================
# 共通ユーティリティ
# ============================================================

def normalize(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text.strip()


def sha256_hex(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def labelify(text: str, label: Label, note: str = "") -> str:
    if not isinstance(text, str) or text.strip() == "":
        raise ValueError("labelify text must be a non-empty string")
    if label not in VALID_LABELS:
        raise ValueError("label must be one of 観測, 推論, 仮説, 比喩（詩型）")
    if not isinstance(note, str):
        raise TypeError("note must be a string")
    suffix = f"｜注記:{note}" if note else ""
    return f"[{label}] {text}{suffix}"


def canonical_json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_float(value: Any) -> str:
    """Portable 10-significant-digit encoding. Never hash raw platform float reprs."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("canonical float requires a finite real number")
    return canonical_digest_float(value)


def _require_plain_int(name: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a plain int")
    return value


def _require_finite_number(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite real number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite, got {value}")
    return number


def _now_timestamp(timestamp: str | None) -> str:
    if timestamp is None:
        return datetime.now().isoformat(timespec="seconds")
    if not isinstance(timestamp, str) or timestamp.strip() == "":
        raise ValueError("timestamp must be a non-empty string")
    return normalize(timestamp)


def sanitize_filename(text: str, *, fallback: str = "record") -> str:
    if not isinstance(text, str):
        raise TypeError("filename source must be a string")
    cleaned = unicodedata.normalize("NFC", text)
    cleaned = cleaned.replace("\r\n", "_").replace("\n", "_").replace("\r", "_")
    cleaned = re.sub(r"[^\w.\-]+", "_", cleaned, flags=re.UNICODE)
    cleaned = cleaned.strip("._")
    if cleaned == "":
        cleaned = fallback
    return cleaned[:120]


def _assert_no_hardcoded_pass_claims(text: str) -> None:
    for marker in FORBIDDEN_CLAIM_MARKERS:
        if marker in text:
            raise RuntimeError("generated text must not hardcode ALL_GREEN or 111% claims")


def _epistemic_tag_for_tier(tier: int) -> Label:
    if tier == 1:
        return "観測"
    return "仮説"


# ============================================================
# Target resolution: 4 tiers, fail-closed
# ============================================================

@dataclass(frozen=True)
class ResolvedTarget:
    tier: int
    kind: str
    equation_number: int | None
    lattice_index: int | None
    target_id: str


def _parse_equation_number(value: Any) -> int:
    if isinstance(value, bool):
        raise TypeError("equation id must not be a boolean")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str):
        text = value.strip().lower()
        if text.startswith("eq"):
            text = text[2:]
        if not text.isdigit():
            raise ValueError("equation id must be eq1..eq11111 or an integer 1..11111")
        number = int(text)
    else:
        raise TypeError("equation id must be eq1..eq11111 or an integer 1..11111")
    if not 1 <= number <= CATALOG_11111_COUNT:
        raise ValueError("equation id must be eq1..eq11111 or an integer 1..11111")
    return number


def _parse_lattice_index(value: Any) -> int:
    if isinstance(value, bool):
        raise TypeError("lattice_index must not be a boolean")
    if isinstance(value, str):
        text = value.strip()
        if text.lower().startswith("0x") or not text.isdigit():
            raise ValueError("lattice_index must be a decimal integer")
        number = int(text)
    elif isinstance(value, int):
        number = value
    else:
        raise TypeError("lattice_index must be a plain int")
    if number < 0 or number >= TOTAL_MODES:
        raise ValueError("lattice_index must satisfy 0 <= lattice_index < 11**111")
    return number


def resolve_target(
    target: Any = None,
    *,
    lattice_index: Any = None,
) -> ResolvedTarget:
    """Resolve a catalog equation or an on-demand lattice index. Fail-closed."""
    if lattice_index is not None:
        if target is not None:
            raise ValueError("pass either an equation target or lattice_index, not both")
        index = _parse_lattice_index(lattice_index)
        return ResolvedTarget(
            tier=4,
            kind="lattice",
            equation_number=None,
            lattice_index=index,
            target_id=f"lattice:{index}",
        )

    if isinstance(target, Mapping):
        keys = set(target)
        if "lattice_index" in keys:
            unknown = sorted(keys - {"lattice_index"})
            if unknown:
                raise ValueError(f"unexpected lattice target keys: {', '.join(unknown)}")
            index = _parse_lattice_index(target["lattice_index"])
            return ResolvedTarget(
                tier=4,
                kind="lattice",
                equation_number=None,
                lattice_index=index,
                target_id=f"lattice:{index}",
            )
        if "equation" in keys or "eq" in keys or "eq_id" in keys:
            raw = target.get("equation", target.get("eq", target.get("eq_id")))
            number = _parse_equation_number(raw)
            return _resolved_equation(number)
        raise ValueError("mapping target must contain equation or lattice_index")

    if target is None:
        raise ValueError("target is required")

    if isinstance(target, str) and target.strip().lower().startswith("lattice:"):
        index = _parse_lattice_index(target.strip().split(":", 1)[1])
        return ResolvedTarget(
            tier=4,
            kind="lattice",
            equation_number=None,
            lattice_index=index,
            target_id=f"lattice:{index}",
        )

    number = _parse_equation_number(target)
    return _resolved_equation(number)


def _resolved_equation(number: int) -> ResolvedTarget:
    if 1 <= number <= 8:
        tier = 1
    elif 9 <= number <= 111:
        tier = 2
    else:
        tier = 3
    return ResolvedTarget(
        tier=tier,
        kind="equation",
        equation_number=number,
        lattice_index=None,
        target_id=f"eq{number}",
    )


def load_target_record(
    resolved: ResolvedTarget,
    *,
    num_points: int = DEFAULT_NUM_POINTS,
) -> dict[str, Any]:
    """Load structural metadata and a finite evaluation for one resolved target."""
    points = _require_plain_int("num_points", num_points)
    if points < 3:
        raise ValueError("num_points must be >= 3")

    if resolved.kind == "equation":
        assert resolved.equation_number is not None
        record = get_equation_11111(resolved.equation_number)
        value = evaluate_equation_11111(resolved.equation_number, num_points=points)
        value = _require_finite_number("evaluation", value)
        payload = {
            **record,
            "tier": resolved.tier,
            "kind": "equation",
            "target_id": resolved.target_id,
            "value": value,
            "canonical_value": canonical_float(value),
            "num_points": points,
            "materialization_mode": None,
            "lattice_index": None,
            "base11_id": None,
            "family_histogram": None,
            "computability": "MATERIALIZED_CATALOG_ROW",
        }
        if resolved.tier >= 2:
            payload["physical_validity"] = PHYSICAL_VALIDITY
        return payload

    assert resolved.lattice_index is not None
    evaluated = evaluate_lattice_mode(resolved.lattice_index, state={"num_points": points})
    digits = index_to_mode_tuple(resolved.lattice_index)
    formula = (
        r"\mathrm{eq}_8 + \sum_{k=0}^{110} w_k \cdot 10^{-3} \cdot "
        r"\tanh(\mathrm{corr}_{d_k}(b_{1+(k \bmod 111)}) - b_{1+(k \bmod 111)})"
    )
    return {
        "id": f"lattice:{resolved.lattice_index}",
        "number": None,
        "name_ja": f"11^111 格子状態 index={resolved.lattice_index}",
        "name_en": f"11^111 lattice state index={resolved.lattice_index}",
        "family": evaluated["dominant_family"],
        "family_ja": evaluated["dominant_family"],
        "family_en": evaluated["dominant_family"],
        "category": "lattice_hypothesis",
        "base_equation": "eq8",
        "formula": formula,
        "epistemic_label": HYPOTHESIS_LABEL,
        "epistemic_label_en": "HYPOTHESIS",
        "physical_validity": PHYSICAL_VALIDITY,
        "parameters": [],
        "source": "sakagami_equations_11_pow_111.py",
        "layer": "lattice_hypothesis",
        "tier": 4,
        "kind": "lattice",
        "target_id": resolved.target_id,
        "value": _require_finite_number("lattice_value", evaluated["value"]),
        "canonical_value": canonical_float(evaluated["value"]),
        "residual": _require_finite_number("lattice_residual", evaluated["residual"]),
        "canonical_residual": canonical_float(evaluated["residual"]),
        "eq8": _require_finite_number("eq8", evaluated["eq8"]),
        "num_points": points,
        "materialization_mode": MATERIALIZATION_MODE,
        "lattice_index": resolved.lattice_index,
        "lattice_index_str": str(resolved.lattice_index),
        "base11_id": evaluated["base11_id"],
        "digits": list(digits),
        "family_histogram": dict(evaluated["family_histogram"]),
        "dominant_family": evaluated["dominant_family"],
        "embedded_eq11111_id": evaluated["embedded_eq11111_id"],
        "computability": MATERIALIZATION_MODE,
        "total_modes_str": TOTAL_MODES_STR,
        "lattice_dimension": LATTICE_DIMENSION,
    }


# ============================================================
# Logic Layer: Kindrithia 公理系との整合性チェック
# ============================================================

class KindrithiaLogic:
    """
    既存の KindrithiaPipeline の auto_verify_logic を
    独立した論理層として再構成。
    """

    def __init__(self) -> None:
        self.baseline_patterns = [
            "0 < Q < ε",
            "0 < Q < \\epsilon",
            "S_n",
            "Ψ → S_n → P_n → Φ_n",
        ]

    def verify(self, formula: str) -> bool:
        if not isinstance(formula, str):
            raise TypeError("formula must be a string")
        print(f"🔍 論理検証開始: {formula}")
        if any(pat in formula for pat in self.baseline_patterns):
            print("✅ 検証成功: Kindrithia公理系と整合しています。")
            return True
        print("⚠️ 注意: Kindrithia公理系との明示的な整合パターンが見つかりませんでした。")
        return False

    def verify_equation_record(self, record: Mapping[str, Any]) -> dict[str, Any]:
        """Fail-closed structural and epistemic checks for one catalog/lattice record."""
        if not isinstance(record, Mapping):
            raise TypeError("equation record must be a mapping")

        tier = record.get("tier")
        if isinstance(tier, bool) or not isinstance(tier, int) or tier not in (1, 2, 3, 4):
            raise ValueError("tier must be an integer 1..4")

        formula = record.get("formula")
        symbol = record.get("id") or record.get("target_id") or record.get("name_en")
        if not isinstance(formula, str) or formula.strip() == "":
            raise ValueError("formula must be a non-empty string")
        if not isinstance(symbol, str) or str(symbol).strip() == "":
            raise ValueError("equation symbol/id must be a non-empty string")

        epistemic = record.get("epistemic_label")
        if epistemic not in (TIER1_EPISTEMIC, TIER_HYPOTHESIS_EPISTEMIC):
            raise ValueError("epistemic_label must be 観測・数値検算対象 or 仮説")

        if tier == 1:
            number = record.get("number")
            if isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= 8:
                raise ValueError("tier 1 records must be eq1..eq8")
            if epistemic != TIER1_EPISTEMIC:
                raise ValueError("tier 1 records must use 観測・数値検算対象")
        elif tier == 2:
            number = record.get("number")
            if isinstance(number, bool) or not isinstance(number, int) or not 9 <= number <= 111:
                raise ValueError("tier 2 records must be eq9..eq111")
            if epistemic != TIER_HYPOTHESIS_EPISTEMIC:
                raise ValueError("tier 2 records must be labeled 仮説")
            if record.get("physical_validity") != PHYSICAL_VALIDITY:
                raise ValueError("tier 2 physical_validity must be NOT_VERIFIED")
        elif tier == 3:
            number = record.get("number")
            if isinstance(number, bool) or not isinstance(number, int) or not 112 <= number <= 11111:
                raise ValueError("tier 3 records must be eq112..eq11111")
            if epistemic != TIER_HYPOTHESIS_EPISTEMIC:
                raise ValueError("tier 3 records must be labeled 仮説")
            if record.get("physical_validity") != PHYSICAL_VALIDITY:
                raise ValueError("tier 3 physical_validity must be NOT_VERIFIED")
        else:
            index = record.get("lattice_index")
            if isinstance(index, bool) or not isinstance(index, int):
                raise ValueError("tier 4 records must carry a plain lattice_index")
            if index < 0 or index >= TOTAL_MODES:
                raise ValueError("tier 4 lattice_index is out of range")
            if epistemic != TIER_HYPOTHESIS_EPISTEMIC:
                raise ValueError("tier 4 records must be labeled 仮説")
            if record.get("physical_validity") != PHYSICAL_VALIDITY:
                raise ValueError("tier 4 physical_validity must be NOT_VERIFIED")
            if record.get("materialization_mode") != MATERIALIZATION_MODE:
                raise ValueError("tier 4 materialization_mode must be LAZY_SYMBOLIC_BIGINT_BIJECTION")

        if "value" in record and record["value"] is not None:
            _require_finite_number("value", record["value"])

        return {
            "ok": True,
            "tier": tier,
            "epistemic_label": epistemic,
            "physical_validity": record.get("physical_validity", PHYSICAL_VALIDITY),
            "fail_closed": True,
        }


# ============================================================
# Translation Layer: 宇宙座標 → AIログ
# ============================================================

@dataclass
class UniverseState:
    epoch: int              # 例: 777
    phase: float            # 例: 7/12
    state: str              # 例: "stable_maxima"
    tensor_hash: str        # S_n のハッシュ
    resonance: str          # Φ_n(θ) の表現
    deviation_Q: float      # 偏差量 Q
    note: str               # 補足


def equation_to_universe_state(
    eq_id_or_lattice_index: Any = None,
    *,
    lattice_index: Any = None,
    num_points: int = DEFAULT_NUM_POINTS,
) -> UniverseState:
    """Convert any of the four catalog tiers into a structured UniverseState."""
    resolved = resolve_target(eq_id_or_lattice_index, lattice_index=lattice_index)
    record = load_target_record(resolved, num_points=num_points)
    KindrithiaLogic().verify_equation_record(record)

    structural = _structural_record_payload(record)
    tensor_hash = sha256_hex(canonical_json(structural))
    value = float(record["value"])
    if resolved.tier == 4:
        deviation = abs(float(record["residual"]))
        epoch = int(resolved.lattice_index % 1_000_000_007)  # type: ignore[operator]
        phase = float(sum(record["digits"])) / float(10 * LATTICE_DIMENSION)
        state_name = "lattice_hypothesis"
        resonance = str(record["base11_id"])
    else:
        deviation = abs(value - 1.0) if resolved.equation_number == 8 else abs(value)
        epoch = int(resolved.equation_number or 0)
        phase = float(epoch) / float(CATALOG_11111_COUNT)
        state_name = "selected_input_numerical_check" if resolved.tier == 1 else "hypothesis"
        resonance = str(record["formula"])

    note_payload = {
        "target_id": record["target_id"],
        "tier": resolved.tier,
        "epistemic_label": record["epistemic_label"],
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "computability": record["computability"],
        "materialization_mode": record.get("materialization_mode"),
        "canonical_value": record["canonical_value"],
        "laboratory_version": LABORATORY_VERSION,
        "package_id": PACKAGE_ID,
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "disclaimer": (
            "Finite numerical values are not physical validation, peer review, "
            "or a proof of any Millennium Problem."
        ),
    }
    return UniverseState(
        epoch=epoch,
        phase=phase,
        state=state_name,
        tensor_hash=tensor_hash,
        resonance=resonance,
        deviation_Q=float(deviation),
        note=canonical_json(note_payload),
    )


def build_ai_log(state: UniverseState, *, timestamp: str | None = None) -> Dict:
    if not isinstance(state, UniverseState):
        raise TypeError("state must be a UniverseState")
    _require_plain_int("epoch", state.epoch)
    phase = _require_finite_number("phase", state.phase)
    deviation = _require_finite_number("deviation_Q", state.deviation_Q)
    if not isinstance(state.state, str) or state.state.strip() == "":
        raise ValueError("state.state must be a non-empty string")
    if not isinstance(state.tensor_hash, str) or len(state.tensor_hash) != 64:
        raise ValueError("tensor_hash must be a 64-character SHA-256 hex digest")
    payload = {
        "package_id": AI_LOG_PACKAGE_ID,
        "pipeline_package_id": PACKAGE_ID,
        "laboratory_version": LABORATORY_VERSION,
        "timestamp": _now_timestamp(timestamp) if timestamp is not None else DEFAULT_TIMESTAMP,
        "epoch": state.epoch,
        "phase": phase,
        "canonical_phase": canonical_float(phase),
        "state": state.state,
        "tensor_hash": state.tensor_hash,
        "resonance": state.resonance,
        "deviation_Q": deviation,
        "canonical_deviation_Q": canonical_float(deviation),
        "note": state.note,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
    }
    hashed = {
        "package_id": payload["package_id"],
        "pipeline_package_id": payload["pipeline_package_id"],
        "laboratory_version": payload["laboratory_version"],
        "timestamp": payload["timestamp"],
        "epoch": payload["epoch"],
        "canonical_phase": payload["canonical_phase"],
        "state": payload["state"],
        "tensor_hash": payload["tensor_hash"],
        "resonance": payload["resonance"],
        "canonical_deviation_Q": payload["canonical_deviation_Q"],
        "note": payload["note"],
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
    }
    payload["body_hash"] = sha256_hex(normalize(canonical_json(hashed)))
    return payload


def build_ai_markdown(log: Dict) -> str:
    if not isinstance(log, Mapping):
        raise TypeError("log must be a mapping")
    md = dedent(f"""
    # Kindrithia AI Log (Translated)

    - Package: {log['package_id']}
    - Pipeline: {log.get('pipeline_package_id', PACKAGE_ID)}
    - Laboratory: v{log.get('laboratory_version', LABORATORY_VERSION)}
    - Author: {AUTHOR}
    - Timestamp: {log['timestamp']}
    - Banner: {ANNOTATION_BANNER}

    ## Universe State (Translated)
    - Epoch: {log['epoch']}
    - Phase: {log['phase']}
    - Canonical Phase: `{log.get('canonical_phase', canonical_float(log['phase']))}`
    - State: {log['state']}
    - Tensor Hash: `{log['tensor_hash']}`
    - Resonance: `{log['resonance']}`
    - Deviation Q: {log['deviation_Q']}
    - Canonical Deviation Q: `{log.get('canonical_deviation_Q', canonical_float(log['deviation_Q']))}`

    ## Notes
    {log['note']}

    ## Integrity
    - Body SHA-256: `{log['body_hash']}`
    - SHA-256 is a checksum, not a signature or independent replication.
    - This AI log is a machine-readable translation record. It is not a peer-reviewed paper.

    ## Epistemic boundary
    - Distinguish 観測・推論・仮説・比喩（詩型）.
    - physical_validity remains NOT_VERIFIED for hypothesis tiers.
    - Past record {HISTORY_VALUE} is kept as {HISTORY_STATUS}.
    """)
    text = normalize(md)
    _assert_no_hardcoded_pass_claims(text)
    return text


def save_ai_log(
    state: UniverseState,
    outdir: str = "kindrithia_ai_logs",
    *,
    timestamp: str | None = None,
) -> Dict[str, str]:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)

    log = build_ai_log(state, timestamp=timestamp)
    md = build_ai_markdown(log)

    stamp = sanitize_filename(str(log["timestamp"]), fallback="timestamp")
    phase_token = sanitize_filename(str(log.get("canonical_phase", log["phase"])), fallback="phase")
    stem = f"log_{sanitize_filename(str(log['epoch']), fallback='epoch')}_{phase_token}_{stamp}"
    md_path = out / f"{stem}.md"
    json_path = out / f"{stem}.json"

    md_path.write_text(md + "\n", encoding="utf-8")
    json_path.write_text(json.dumps(log, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return {
        "markdown": str(md_path),
        "json": str(json_path),
        "hash": log["body_hash"],
    }


# ============================================================
# Publication Layer: 論文生成 + 台帳
# ============================================================

def _structural_record_payload(record: Mapping[str, Any]) -> dict[str, Any]:
    payload = {
        "package_id": PACKAGE_ID,
        "laboratory_version": LABORATORY_VERSION,
        "author": AUTHOR,
        "target_id": record["target_id"],
        "tier": record["tier"],
        "kind": record["kind"],
        "id": record.get("id"),
        "number": record.get("number"),
        "name_ja": record.get("name_ja"),
        "name_en": record.get("name_en"),
        "family": record.get("family"),
        "formula": record.get("formula"),
        "epistemic_label": record.get("epistemic_label"),
        "physical_validity": PHYSICAL_VALIDITY,
        "canonical_value": record.get("canonical_value"),
        "computability": record.get("computability"),
        "materialization_mode": record.get("materialization_mode"),
        "lattice_index_str": record.get("lattice_index_str"),
        "base11_id": record.get("base11_id"),
        "family_histogram": record.get("family_histogram"),
        "canonical_residual": record.get("canonical_residual"),
        "history_value": HISTORY_VALUE,
        "history_status": HISTORY_STATUS,
        "banner": ANNOTATION_BANNER,
    }
    return payload


def _plain_language_overview(record: Mapping[str, Any]) -> str:
    tier = int(record["tier"])
    if tier == 1:
        return (
            f"{record['name_ja']}（{record['id']}）は主要8式のひとつであり、"
            "選択した入力についての数値検算対象です。"
            "この注釈は計算手順と検算境界を整理するものであり、"
            "現実の物理法則であること、独立再現、査読済みであることを主張しません。"
            "第8式が 1 に近い場合、それは c_bias = 1/(6*sqrt(3)) による正規化の結果です。"
        )
    if tier == 2:
        return (
            f"{record['name_ja']}（{record['id']}）は主要8式とその構成要素から組み立てた補講仮説です。"
            "ラベルは 仮説 であり、physical_validity は NOT_VERIFIED です。"
            "有限な数値が出ることは、物理法則・証明・独立再現・査読を意味しません。"
        )
    if tier == 3:
        return (
            f"{record['name_ja']}（{record['id']}）は 11 補正族 × 1000 モードの"
            "物質化済み参照スライスに属する補正仮説です。"
            "ラベルは 仮説 であり、physical_validity は NOT_VERIFIED です。"
            "この式は第112〜11111式カタログの決定論的な数値補正であり、確立した物理法則ではありません。"
        )
    return (
        f"この対象は {{0..10}}^111 格子の遅延 BigInt 状態 {record['target_id']} です。"
        f"濃度は厳密に 11**111 = {TOTAL_MODES_STR} であり、全列挙は物理的に不可能です。"
        "評価は O(111) の全単射と有界閉形式評価器によるオンデマンド計算です。"
        "ラベルは 仮説、physical_validity は NOT_VERIFIED、"
        f"materialization_mode は {MATERIALIZATION_MODE} です。"
        "格子状態を物理法則として提示しません。"
    )


def _does_not_claim(record: Mapping[str, Any]) -> str:
    return (
        "本記録は、物理的妥当性の確立、独立した第三者再現、査読、"
        "リーマン予想などミレニアム問題の証明、最終的な物理理論であることを主張しません。"
        f" 過去記録 {HISTORY_VALUE} は入力ミスとして {HISTORY_STATUS} のまま保持します。"
        " SHA-256 は改変検出用のチェックサムであり、署名や本人確認ではありません。"
        f" 対象 {record['target_id']} の有限評価値は、選択した計算条件での数値結果です。"
    )


def _falsifiability_criteria(record: Mapping[str, Any]) -> list[str]:
    items = [
        "公開コードで同じ識別子を再評価し、有限値が得られること。",
        "認識論ラベルと physical_validity が本記録と一致すること。",
        "構造 SHA-256 が、浮動小数点の生の repr ではなく正準化した構造メタデータから再計算できること。",
        "第9式以降および 11^111 格子状態を物理法則として提示していないこと。",
    ]
    if record["tier"] == 1:
        items.append("第1〜8式は選択入力の数値検算対象であり、全入力の無矛盾性は未証明であること。")
    if record["tier"] == 4:
        items.append("11**111 状態の全列挙や完全ダンプを行っていないこと。")
        items.append("materialization_mode が LAZY_SYMBOLIC_BIGINT_BIJECTION であること。")
    return items


def build_annotation_markdown(
    record: Mapping[str, Any],
    *,
    timestamp: str,
    structural_sha256: str,
) -> str:
    tag = _epistemic_tag_for_tier(int(record["tier"]))
    overview = _plain_language_overview(record)
    claims = _does_not_claim(record)
    labels = [
        labelify(
            f"{record['target_id']} の認識論分類は {record['epistemic_label']} である。",
            tag,
            note=f"tier {record['tier']}",
        ),
        labelify(
            "公開実装から有限な評価値が得られた。これは計算結果の記録である。",
            "推論",
            note="finite evaluation is not physical proof",
        ),
        labelify(
            "物理的意味・独立再現・査読は未検証である。",
            "仮説" if record["tier"] > 1 else "推論",
            note="physical_validity: NOT_VERIFIED",
        ),
        labelify(
            "循環・共鳴・宇宙座標といった語は、計算対象を指すための作業用語であり、詩的比喩と物理主張を混同しない。",
            "比喩（詩型）",
            note="metaphor is not a measurement",
        ),
    ]
    coordinates = [
        f"- Target ID: `{record['target_id']}`",
        f"- Tier: {record['tier']}",
        f"- Name (JA): {record.get('name_ja')}",
        f"- Name (EN): {record.get('name_en')}",
        f"- Family: `{record.get('family')}`",
        f"- Formula / symbol: `{record.get('formula')}`",
        f"- Canonical evaluated value: `{record.get('canonical_value')}`",
        f"- Grid points: {record.get('num_points')}",
        f"- Computability: `{record.get('computability')}`",
    ]
    if record["tier"] == 3:
        coordinates.extend([
            f"- Base equation: `{record.get('base_equation')}`",
            f"- Family index: {record.get('family_index')}",
            f"- Mode: {record.get('mode')}",
        ])
    if record["tier"] == 4:
        histogram = record.get("family_histogram") or {}
        hist_lines = ", ".join(f"{key}={histogram[key]}" for key in sorted(histogram))
        coordinates.extend([
            f"- Lattice index: `{record.get('lattice_index_str')}`",
            f"- Base-11 coordinate: `{record.get('base11_id')}`",
            f"- Dominant family: `{record.get('dominant_family')}`",
            f"- Family histogram: {hist_lines}",
            f"- Canonical residual: `{record.get('canonical_residual')}`",
            f"- Embedded eq11111 id: {record.get('embedded_eq11111_id')}",
            f"- materialization_mode: `{record.get('materialization_mode')}`",
            f"- Lattice cardinality: `{TOTAL_MODES_STR}`",
        ])

    falsify = "\n".join(f"- {item}" for item in _falsifiability_criteria(record))
    label_block = "\n".join(f"- {item}" for item in labels)
    coord_block = "\n".join(coordinates)
    physical_badge = (
        "physical_validity: NOT_VERIFIED"
        if record["tier"] >= 2
        else "physical_validity: NOT_VERIFIED (numerical checks do not establish physical law)"
    )

    paper = f"""# {record.get('name_ja')} — 構造化仮説注釈メモ
Author: {AUTHOR}
Date: {timestamp}
Version: v{LABORATORY_VERSION}
Package ID: {PACKAGE_ID}
Epistemic Classification: {record['epistemic_label']}
{physical_badge}

{ANNOTATION_BANNER}

---

## Abstract
{overview}

{claims}

## Plain-Language Overview
{overview}

この文書はホームページや公開リポジトリの読者が、各式・各格子状態について
「何を計算しているか」と「何を主張していないか」を区別できるようにするための
論文調の注釈メモです。査読済み論文ではなく、最終的な物理理論でもありません。

## Mathematical Formulation and Structural Coordinates
{coord_block}

## Epistemic Labeling Breakdown
{label_block}

## Verification Boundary, Falsifiability, and Reproducibility
{falsify}

- Portable structural SHA-256: `{structural_sha256}`
- Digest policy: hash canonical JSON of structural metadata and 10-significant-digit values; do not hash platform-dependent raw float reprs.
- History retained: {HISTORY_VALUE} / {HISTORY_STATUS}
- c_bias = 1/(6*sqrt(3)) remains a normalization chosen so that eq8 = 1; geometric origin unconfirmed.

---
[Certified by Kindrithia Unified Pipeline as a structured annotation record]
[Not a peer-reviewed publication; not a physically proven final theory]
"""
    text = normalize(paper)
    _assert_no_hardcoded_pass_claims(text)
    return text


class KindrithiaPublisher:
    def __init__(self, author: str = AUTHOR):
        if not isinstance(author, str) or author.strip() == "":
            raise ValueError("author must be a non-empty string")
        self.author = author

    def generate_markdown(self, title: str, content: str, *, timestamp: str | None = None) -> str:
        if not isinstance(title, str) or title.strip() == "":
            raise ValueError("title must be a non-empty string")
        if not isinstance(content, str):
            raise TypeError("content must be a string")
        stamp = _now_timestamp(timestamp) if timestamp is not None else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        paper = f"""# {title}
Author: {self.author}
Date: {stamp}

{ANNOTATION_BANNER}

---
{content}

---
[Certified by Kindrithia Unified Pipeline as a structured annotation record]
[Not a peer-reviewed publication; not a physically proven final theory]
"""
        text = normalize(paper)
        _assert_no_hardcoded_pass_claims(text)
        return text

    def register_hash(self, text: str) -> str:
        digest = sha256_hex(normalize(text) if isinstance(text, str) else text)
        print(f"💎 ハッシュ登録完了: {digest}")
        return digest

    def save_paper(
        self,
        title: str,
        content: str,
        outdir: str = "kindrithia_papers",
        *,
        timestamp: str | None = None,
    ) -> Dict[str, str]:
        out = Path(outdir)
        out.mkdir(parents=True, exist_ok=True)

        stamp = _now_timestamp(timestamp) if timestamp is not None else datetime.now().strftime("%Y%m%d_%H%M%S")
        paper_md = self.generate_markdown(title, content, timestamp=stamp)
        paper_hash = self.register_hash(paper_md)

        filename = f"paper_{sanitize_filename(title)}_{sanitize_filename(stamp)}.md"
        md_path = out / filename
        md_path.write_text(paper_md + "\n", encoding="utf-8")

        ledger_path = out / "ledger.json"
        ledger: dict[str, Any]
        if ledger_path.exists():
            loaded = json.loads(ledger_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("entries"), list):
                ledger = loaded
            elif isinstance(loaded, dict):
                ledger = {"entries": [loaded]}
            else:
                raise ValueError("existing ledger.json is not a recognized ledger object")
        else:
            ledger = {"entries": []}
        entry = {
            "title": title,
            "hash": paper_hash,
            "author": self.author,
            "timestamp": stamp,
            "package_id": PACKAGE_ID,
            "laboratory_version": LABORATORY_VERSION,
            "banner": ANNOTATION_BANNER,
            "physical_validity_established": False,
            "peer_reviewed": False,
        }
        ledger["entries"].append(entry)
        ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")

        return {
            "markdown": str(md_path),
            "ledger": str(ledger_path),
            "hash": paper_hash,
        }


def generate_equation_annotation_report(
    target: Any = None,
    *,
    timestamp: str | None = None,
    lattice_index: Any = None,
    num_points: int = DEFAULT_NUM_POINTS,
) -> dict[str, Any]:
    """Generate a deterministic paper-style annotation report for any of the 4 tiers."""
    resolved = resolve_target(target, lattice_index=lattice_index)
    record = load_target_record(resolved, num_points=num_points)
    logic = KindrithiaLogic()
    verification = logic.verify_equation_record(record)
    stamp = _now_timestamp(timestamp) if timestamp is not None else DEFAULT_TIMESTAMP
    structural = _structural_record_payload(record)
    structural_sha256 = sha256_hex(canonical_json(structural))
    markdown = build_annotation_markdown(record, timestamp=stamp, structural_sha256=structural_sha256)
    markdown_sha256 = sha256_hex(markdown)
    universe = equation_to_universe_state(
        resolved.target_id if resolved.kind == "equation" else None,
        lattice_index=resolved.lattice_index,
        num_points=num_points,
    )
    ai_log = build_ai_log(universe, timestamp=stamp)
    ai_markdown = build_ai_markdown(ai_log)
    ledger = {
        "title": f"{record.get('name_ja')} — 構造化仮説注釈メモ",
        "target_id": record["target_id"],
        "tier": record["tier"],
        "hash": structural_sha256,
        "markdown_sha256": markdown_sha256,
        "author": AUTHOR,
        "timestamp": stamp,
        "package_id": PACKAGE_ID,
        "laboratory_version": LABORATORY_VERSION,
        "epistemic_label": record["epistemic_label"],
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "banner": ANNOTATION_BANNER,
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
    }
    report = {
        "title": ledger["title"],
        "author": AUTHOR,
        "version": f"v{LABORATORY_VERSION}",
        "package_id": PACKAGE_ID,
        "timestamp": stamp,
        "target_id": record["target_id"],
        "tier": record["tier"],
        "epistemic_classification": record["epistemic_label"],
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_badge": (
            "physical_validity: NOT_VERIFIED"
            if record["tier"] >= 2
            else "physical_validity: NOT_VERIFIED (numerical checks do not establish physical law)"
        ),
        "banner": ANNOTATION_BANNER,
        "record": {
            key: record[key]
            for key in record
            if key not in {"digits"}
        },
        "markdown": markdown,
        "structural_sha256": structural_sha256,
        "markdown_sha256": markdown_sha256,
        "ledger": ledger,
        "verification": verification,
        "universe_state": asdict(universe),
        "ai_log": ai_log,
        "ai_markdown": ai_markdown,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "disclaimer": _does_not_claim(record),
    }
    if record["tier"] == 4:
        report["record"]["digits"] = list(record["digits"])
        report["family_histogram"] = dict(record["family_histogram"])
        report["base11_id"] = record["base11_id"]
        report["materialization_mode"] = MATERIALIZATION_MODE
    dumped = json.dumps(report, ensure_ascii=False, allow_nan=False, default=str)
    _assert_no_hardcoded_pass_claims(dumped)
    if ANNOTATION_BANNER not in markdown:
        raise RuntimeError("annotation report must carry the structured-record banner")
    return report


def _coerce_conjecture_node(node: Any) -> Any:
    from tetsushi_conjecture_detector import ConjectureNode

    if isinstance(node, ConjectureNode):
        return node
    if not isinstance(node, Mapping) and hasattr(node, "conjecture_id") and hasattr(node, "sample_trajectory"):
        node = {
            "conjecture_id": node.conjecture_id,
            "assigned_class_name": node.assigned_class_name,
            "patron_house": node.patron_house,
            "title": node.title,
            "epistemic_label": node.epistemic_label,
            "non_terminating_type": node.non_terminating_type,
            "affinity_score": node.affinity_score,
            "sample_trajectory": list(node.sample_trajectory),
            "notes": node.notes,
            "is_unknown_slot": getattr(node, "is_unknown_slot", False),
            "physical_validity": getattr(node, "physical_validity", PHYSICAL_VALIDITY),
            "mathematical_proof_status": getattr(
                node, "mathematical_proof_status", "UNPROVEN_THOUGHT_EXPERIMENT"
            ),
            "tier_affinity": getattr(node, "tier_affinity", "named_class"),
            "lattice_family_index": getattr(node, "lattice_family_index", None),
            "max_steps_used": getattr(node, "max_steps_used", 8),
            "lattice_index": getattr(node, "lattice_index", None),
            "materialization_mode": getattr(node, "materialization_mode", None),
            "trajectory_diagnostics": getattr(node, "trajectory_diagnostics", None),
        }
    if isinstance(node, Mapping):
        required = (
            "conjecture_id",
            "assigned_class_name",
            "patron_house",
            "title",
            "epistemic_label",
            "non_terminating_type",
            "affinity_score",
            "sample_trajectory",
            "notes",
        )
        missing = [key for key in required if key not in node]
        if missing:
            raise ValueError(f"conjecture node missing fields: {', '.join(missing)}")
        return ConjectureNode(
            conjecture_id=str(node["conjecture_id"]),
            assigned_class_name=str(node["assigned_class_name"]),
            patron_house=str(node["patron_house"]),
            title=str(node["title"]),
            epistemic_label=str(node["epistemic_label"]),
            non_terminating_type=str(node["non_terminating_type"]),
            affinity_score=float(node["affinity_score"]),
            sample_trajectory=[float(value) for value in node["sample_trajectory"]],
            notes=str(node["notes"]),
            is_unknown_slot=bool(node.get("is_unknown_slot", False)),
            physical_validity=str(node.get("physical_validity", PHYSICAL_VALIDITY)),
            mathematical_proof_status=str(
                node.get("mathematical_proof_status", "UNPROVEN_THOUGHT_EXPERIMENT")
            ),
            tier_affinity=str(node.get("tier_affinity", "named_class")),
            lattice_family_index=node.get("lattice_family_index"),
            max_steps_used=int(node.get("max_steps_used", 8)),
            lattice_index=node.get("lattice_index"),
            materialization_mode=node.get("materialization_mode"),
            trajectory_diagnostics=node.get("trajectory_diagnostics"),
        )
    raise TypeError("node must be a ConjectureNode or mapping")


def _conjecture_label(epistemic_label: str) -> Label:
    if epistemic_label in VALID_LABELS:
        return epistemic_label  # type: ignore[return-value]
    if epistemic_label == TIER1_EPISTEMIC:
        return "観測"
    return "仮説"


def conjecture_to_universe_state(node: Any) -> UniverseState:
    resolved = _coerce_conjecture_node(node)
    from tetsushi_conjecture_detector import canonical_node_sha256, quantize_micro

    tensor_hash = canonical_node_sha256(resolved)
    trajectory = list(resolved.sample_trajectory)
    last_value = float(trajectory[-1]) if trajectory else 0.0
    epoch = int(quantize_micro(resolved.affinity_score))
    phase = float(resolved.max_steps_used) / 10_000.0
    note_payload = {
        "target_id": resolved.conjecture_id,
        "assigned_class_name": resolved.assigned_class_name,
        "epistemic_label": resolved.epistemic_label,
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": resolved.mathematical_proof_status,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "tier_affinity": resolved.tier_affinity,
        "lattice_index_str": None if resolved.lattice_index is None else str(resolved.lattice_index),
        "materialization_mode": resolved.materialization_mode,
        "max_steps_used": resolved.max_steps_used,
        "laboratory_version": LABORATORY_VERSION,
        "package_id": PACKAGE_ID,
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "disclaimer": (
            "Finite-step bounded-orbit samples are thought-experiment models. "
            "They are not proofs of non-termination, physical validity, or peer review."
        ),
    }
    return UniverseState(
        epoch=epoch,
        phase=phase,
        state="bounded_orbit_thought_experiment",
        tensor_hash=tensor_hash,
        resonance=resolved.non_terminating_type,
        deviation_Q=abs(last_value),
        note=canonical_json(note_payload),
    )


def build_conjecture_annotation_report(
    node: Any,
    *,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Structured annotation memo for one Tetsushi Conjecture node."""
    from tetsushi_conjecture_detector import (
        MATHEMATICAL_PROOF_STATUS,
        VERSION as CONJECTURE_VERSION,
        canonical_node_sha256,
        node_hash_payload,
        node_to_public_dict,
        quantize_micro,
    )

    resolved = _coerce_conjecture_node(node)
    if resolved.physical_validity != PHYSICAL_VALIDITY:
        raise ValueError("conjecture physical_validity must be NOT_VERIFIED")
    if resolved.mathematical_proof_status != MATHEMATICAL_PROOF_STATUS:
        raise ValueError("conjecture mathematical_proof_status must be UNPROVEN_THOUGHT_EXPERIMENT")
    if resolved.epistemic_label not in VALID_LABELS:
        raise ValueError("conjecture epistemic_label must be one of 観測, 推論, 仮説, 比喩（詩型）")

    stamp = _now_timestamp(timestamp) if timestamp is not None else DEFAULT_TIMESTAMP
    structural = node_hash_payload(resolved)
    structural_sha256 = canonical_node_sha256(resolved)
    tag = _conjecture_label(resolved.epistemic_label)
    diagnostics = resolved.trajectory_diagnostics or {}
    labels = [
        labelify(
            f"{resolved.conjecture_id} の認識論分類は {resolved.epistemic_label} である。",
            tag,
            note=resolved.assigned_class_name,
        ),
        labelify(
            "有限ステップの軌道サンプルが得られた。これは計算結果の記録である。",
            "推論",
            note="finite-step observation is not a proof of non-termination",
        ),
        labelify(
            "物理的意味・独立再現・査読・非終端性の数学的証明は未検証である。",
            "仮説",
            note="physical_validity: NOT_VERIFIED",
        ),
        labelify(
            "循環・共鳴・余白といった語は作業用語または詩型比喩であり、測定値ではない。",
            "比喩（詩型）",
            note="metaphor is not a measurement",
        ),
    ]
    lattice_lines = []
    if resolved.lattice_index is not None:
        lattice_lines = [
            f"- Lattice index: `{resolved.lattice_index}`",
            f"- Lattice family index: {resolved.lattice_family_index}",
            f"- materialization_mode: `{resolved.materialization_mode}`",
            f"- Lattice cardinality: `{TOTAL_MODES_STR}`",
        ]
    markdown = f"""# {resolved.title} — 構造化仮説注釈メモ
Author: {AUTHOR}
Date: {stamp}
Version: v{LABORATORY_VERSION}
Package ID: {PACKAGE_ID}
Conjecture detector: tetsushi_conjecture_detector.py v{CONJECTURE_VERSION}
Epistemic Classification: {resolved.epistemic_label}
physical_validity: NOT_VERIFIED
mathematical_proof_status: {resolved.mathematical_proof_status}

{ANNOTATION_BANNER}

---

## Abstract
{resolved.title} は、てっちゃん予想 v{CONJECTURE_VERSION} の有界軌道思考実験モデルです。
担当は {resolved.patron_house}、型は `{resolved.non_terminating_type}` です。
有限回の数値サンプルは、非終端性・決定不能性・物理法則・査読の証明ではありません。

本記録は、物理的妥当性の確立、独立した第三者再現、査読、
リーマン予想などミレニアム問題の証明、最終的な物理理論であることを主張しません。
過去記録 {HISTORY_VALUE} は入力ミスとして {HISTORY_STATUS} のまま保持します。
SHA-256 は改変検出用のチェックサムであり、署名や本人確認ではありません。

## Plain-Language Overview
この文書は、有限ステップで打ち切った軌道サンプルについて
「何を計算しているか」と「何を主張していないか」を区別するための注釈メモです。
査読済み論文ではなく、最終的な物理理論でもありません。
11**111 格子へ結合する場合も、遅延 BigInt 全単射で1状態だけを扱い、全列挙はしません。

## Mathematical Formulation and Structural Coordinates
- Conjecture ID: `{resolved.conjecture_id}`
- Class: `{resolved.assigned_class_name}`
- Patron house: {resolved.patron_house}
- Non-terminating type label: `{resolved.non_terminating_type}`
- Affinity score (fixed or input, not a measured probability): {resolved.affinity_score}
- Max steps used: {resolved.max_steps_used}
- Trajectory length: {len(resolved.sample_trajectory)}
- Canonical trajectory micro-units: `{[quantize_micro(v) for v in resolved.sample_trajectory]}`
- Tier affinity: `{resolved.tier_affinity}`
- Notes: {resolved.notes}
{chr(10).join(lattice_lines)}

## Finite-Step Trajectory Diagnostics
- Observation kind: `{diagnostics.get("observation_kind")}`
- Finite step count: {diagnostics.get("finite_step_count")}
- Observed min / max / span: {diagnostics.get("observed_min")} / {diagnostics.get("observed_max")} / {diagnostics.get("observed_span")}
- Fixed-point non-convergence indicator: {diagnostics.get("fixed_point_non_convergence_indicator")}
- Disclaimer: {diagnostics.get("disclaimer")}

## Epistemic Labeling Breakdown
{chr(10).join(f"- {item}" for item in labels)}

## Verification Boundary, Falsifiability, and Reproducibility
- 公開コードで同じ識別子とステップ数を再実行し、有限な軌道が得られること。
- 認識論ラベルと physical_validity が本記録と一致すること。
- 構造 SHA-256 が整数マイクロ単位の正準ペイロードから再計算できること。
- 有限サンプルを非終端性や物理法則の証明として提示していないこと。
- 11**111 状態の全列挙や完全ダンプを行っていないこと。

- Portable structural SHA-256: `{structural_sha256}`
- Digest policy: hash canonical JSON of integer-quantized structural metadata; do not hash platform-dependent raw float reprs.
- History retained: {HISTORY_VALUE} / {HISTORY_STATUS}

---
[Certified by Kindrithia Unified Pipeline as a structured annotation record]
[Not a peer-reviewed publication; not a physically proven final theory]
"""
    markdown = normalize(markdown)
    _assert_no_hardcoded_pass_claims(markdown)
    markdown_sha256 = sha256_hex(markdown)
    universe = conjecture_to_universe_state(resolved)
    ai_log = build_ai_log(universe, timestamp=stamp)
    ai_markdown = build_ai_markdown(ai_log)
    public_node = node_to_public_dict(resolved)
    ledger = {
        "title": f"{resolved.title} — 構造化仮説注釈メモ",
        "target_id": resolved.conjecture_id,
        "hash": structural_sha256,
        "markdown_sha256": markdown_sha256,
        "author": AUTHOR,
        "timestamp": stamp,
        "package_id": PACKAGE_ID,
        "laboratory_version": LABORATORY_VERSION,
        "epistemic_label": resolved.epistemic_label,
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "banner": ANNOTATION_BANNER,
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "conjecture_detector_version": CONJECTURE_VERSION,
    }
    report = {
        "title": ledger["title"],
        "author": AUTHOR,
        "version": f"v{LABORATORY_VERSION}",
        "package_id": PACKAGE_ID,
        "timestamp": stamp,
        "target_id": resolved.conjecture_id,
        "kind": "tetsushi_conjecture",
        "epistemic_classification": resolved.epistemic_label,
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": resolved.mathematical_proof_status,
        "banner": ANNOTATION_BANNER,
        "record": public_node,
        "structural_payload": structural,
        "markdown": markdown,
        "structural_sha256": structural_sha256,
        "markdown_sha256": markdown_sha256,
        "ledger": ledger,
        "universe_state": asdict(universe),
        "ai_log": ai_log,
        "ai_markdown": ai_markdown,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "disclaimer": (
            "Finite-step bounded-orbit samples are thought-experiment models, "
            "not proofs of non-termination, physical laws, or peer review."
        ),
    }
    dumped = json.dumps(report, ensure_ascii=False, allow_nan=False, default=str)
    _assert_no_hardcoded_pass_claims(dumped)
    if ANNOTATION_BANNER not in markdown:
        raise RuntimeError("annotation report must carry the structured-record banner")
    return report


def _resolve_lattice_4x_entry(
    entry_or_index: Any = None,
    *,
    lattice_4x_index: Any = None,
    lattice_mode: Any = None,
    base_class: Any = None,
    max_steps: int = 8,
) -> dict[str, Any]:
    from tetsushi_conjecture_detector import (
        LATTICE_4X_EPISTEMIC_LABEL,
        assign_lattice_4x_by_global_index,
        assign_lattice_4x_conjecture,
    )

    provided = [
        entry_or_index is not None,
        lattice_4x_index is not None,
        lattice_mode is not None or base_class is not None,
    ]
    if sum(bool(flag) for flag in provided) != 1:
        raise ValueError(
            "pass exactly one of a lattice 4x entry, lattice_4x_index, "
            "or lattice_mode with base_class"
        )
    if lattice_4x_index is not None:
        if isinstance(lattice_4x_index, str):
            text = lattice_4x_index.strip()
            if text.lower().startswith("0x") or not text.isdigit():
                raise ValueError("lattice_4x_index must be a decimal integer")
            lattice_4x_index = int(text)
        entry = assign_lattice_4x_by_global_index(lattice_4x_index, max_steps=max_steps)
    elif lattice_mode is not None or base_class is not None:
        if lattice_mode is None or base_class is None:
            raise ValueError("lattice_mode and base_class must be provided together")
        if isinstance(lattice_mode, str):
            text = lattice_mode.strip()
            if text.lower().startswith("0x") or not text.isdigit():
                raise ValueError("lattice_mode must be a decimal integer")
            lattice_mode = int(text)
        entry = assign_lattice_4x_conjecture(lattice_mode, base_class, max_steps=max_steps)
    elif isinstance(entry_or_index, Mapping):
        entry = dict(entry_or_index)
    else:
        raise TypeError("lattice 4x target must be an assignment mapping or index")

    if entry.get("epistemic_label") != LATTICE_4X_EPISTEMIC_LABEL:
        raise ValueError("lattice 4x epistemic_label must always be 仮説")
    if entry.get("physical_validity") != PHYSICAL_VALIDITY:
        raise ValueError("lattice 4x physical_validity must be NOT_VERIFIED")
    if entry.get("mathematical_proof_status") != "UNPROVEN_THOUGHT_EXPERIMENT":
        raise ValueError("lattice 4x mathematical_proof_status must be UNPROVEN_THOUGHT_EXPERIMENT")
    if entry.get("taxonomy_role") != "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING":
        raise ValueError("lattice 4x taxonomy_role must be SYMBOLIC_LATTICE_HYPOTHESIS_NAMING")
    if entry.get("materialization_mode") != MATERIALIZATION_MODE:
        raise ValueError("lattice 4x materialization_mode must be LAZY_SYMBOLIC_BIGINT_BIJECTION")
    if entry.get("exhaustive_materialization") is not False:
        raise ValueError("lattice 4x exhaustive_materialization must be False")
    if not isinstance(entry.get("canonical_sha256"), str) or len(entry["canonical_sha256"]) != 64:
        raise ValueError("lattice 4x entry must carry a portable canonical SHA-256 digest")
    if not isinstance(entry.get("base11_id"), str) or len(entry["base11_id"]) != 111:
        raise ValueError("lattice 4x entry must carry a canonical 111-character base-11 coordinate")
    return entry


def lattice_4x_to_universe_state(entry: Any) -> UniverseState:
    resolved = _resolve_lattice_4x_entry(entry)
    from tetsushi_conjecture_detector import quantize_micro

    trajectory = list(resolved["sample_trajectory"])
    last_value = float(trajectory[-1]) if trajectory else 0.0
    epoch = int(int(resolved["global_index"]) % 1_000_000_007)
    phase = float(resolved["max_steps_used"]) / 10_000.0
    note_payload = {
        "target_id": resolved["conjecture_id"],
        "global_index_str": resolved["global_index_str"],
        "mode_index_str": resolved["mode_index_str"],
        "base_class_idx": resolved["base_class_idx"],
        "base11_id": resolved["base11_id"],
        "assigned_house_class": resolved["assigned_house_class"],
        "epistemic_label": "仮説",
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": resolved["mathematical_proof_status"],
        "taxonomy_role": resolved["taxonomy_role"],
        "materialization_mode": MATERIALIZATION_MODE,
        "exhaustive_materialization": False,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "canonical_sha256": resolved["canonical_sha256"],
        "max_steps_used": resolved["max_steps_used"],
        "affinity_score_micro": quantize_micro(resolved["affinity_score"]),
        "laboratory_version": LABORATORY_VERSION,
        "package_id": PACKAGE_ID,
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "disclaimer": (
            "Lattice 4x names are symbolic hypothesis labels for undefined or "
            "unnamed formulas. They are not proofs of physical validity, "
            "non-termination, peer review, or any Millennium Problem."
        ),
    }
    return UniverseState(
        epoch=epoch,
        phase=phase,
        state="lattice_4x_symbolic_hypothesis",
        tensor_hash=resolved["canonical_sha256"],
        resonance=str(resolved["base11_id"]),
        deviation_Q=abs(last_value),
        note=canonical_json(note_payload),
    )


def build_lattice_4x_annotation_report(
    entry_or_index: Any = None,
    *,
    lattice_4x_index: Any = None,
    lattice_mode: Any = None,
    base_class: Any = None,
    timestamp: str | None = None,
    max_steps: int = 8,
) -> dict[str, Any]:
    """Paper-style hypothesis annotation memo for one 4 * 11**111 coordinate."""
    from tetsushi_conjecture_detector import (
        LATTICE_4X_CARDINALITY_STR,
        VERSION as CONJECTURE_VERSION,
        lattice_4x_entry_to_node,
        quantize_micro,
    )

    resolved = _resolve_lattice_4x_entry(
        entry_or_index,
        lattice_4x_index=lattice_4x_index,
        lattice_mode=lattice_mode,
        base_class=base_class,
        max_steps=max_steps,
    )
    stamp = _now_timestamp(timestamp) if timestamp is not None else DEFAULT_TIMESTAMP
    structural_sha256 = resolved["canonical_sha256"]
    diagnostics = resolved.get("trajectory_diagnostics") or {}
    labels = [
        labelify(
            f"{resolved['conjecture_id']} の認識論分類は 仮説 である。",
            "仮説",
            note=resolved["assigned_house_class"],
        ),
        labelify(
            "有限ステップの軌道サンプルが得られた。これは計算結果の記録である。",
            "推論",
            note="finite-step observation is not a proof of non-termination",
        ),
        labelify(
            "物理的意味・独立再現・査読・非終端性の数学的証明は未検証である。",
            "仮説",
            note="physical_validity: NOT_VERIFIED",
        ),
        labelify(
            "格子フロンティア・共鳴・余白といった語は作業用語または詩型比喩であり、測定値ではない。",
            "比喩（詩型）",
            note="metaphor is not a measurement",
        ),
    ]
    markdown = f"""# {resolved['title_ja']} — 構造化仮説注釈メモ
Author: {AUTHOR}
Date: {stamp}
Version: v{LABORATORY_VERSION}
Package ID: {PACKAGE_ID}
Conjecture detector: tetsushi_conjecture_detector.py v{CONJECTURE_VERSION}
Epistemic Classification: 仮説
physical_validity: NOT_VERIFIED
mathematical_proof_status: {resolved['mathematical_proof_status']}
taxonomy_role: {resolved['taxonomy_role']}
materialization_mode: {resolved['materialization_mode']}
exhaustive_materialization: False

{ANNOTATION_BANNER}

---

## Abstract
{resolved['title_ja']} / {resolved['title_en']} は、
4 * 11**111 記号仮説空間における未定義・未命名式への Valcuria 命名振付です。
担当ハウスクラスは `{resolved['assigned_house_class']}`（{resolved['patron_name']}）です。
この座標の認識論ラベルは常に 仮説 であり、観測 へは上げません。

本記録は、物理的妥当性の確立、独立した第三者再現、査読、
リーマン予想などミレニアム問題の証明、最終的な物理理論であることを主張しません。
過去記録 {HISTORY_VALUE} は入力ミスとして {HISTORY_STATUS} のまま保持します。
SHA-256 は改変検出用のチェックサムであり、署名や本人確認ではありません。

## Plain-Language Overview
この文書は、4 * 11**111 空間の1座標について
「何を命名しているか」と「何を主張していないか」を区別するための注釈メモです。
査読済み論文ではなく、最終的な物理理論でもありません。
空間全体は遅延 BigInt 全単射で1座標だけを扱い、全列挙や完全ダンプはしません。

## Mathematical Formulation and Structural Coordinates
- Conjecture ID: `{resolved['conjecture_id']}`
- Global index: `{resolved['global_index_str']}`
- Mode index: `{resolved['mode_index_str']}`
- Base class index: {resolved['base_class_idx']} (`{resolved['base_class_id']}`)
- Canonical base-11 coordinate: `{resolved['base11_id']}`
- Assigned lattice-frontier house class: `{resolved['assigned_house_class']}`
- Patron: {resolved['patron_name']}
- Role: {resolved['role_ja']} / {resolved['role_en']}
- Named orbit class: `{resolved['assigned_class_name']}`
- Max steps used: {resolved['max_steps_used']}
- Trajectory length: {len(resolved['sample_trajectory'])}
- Canonical trajectory micro-units: `{[quantize_micro(v) for v in resolved['sample_trajectory']]}`
- Lattice 4x cardinality: `{LATTICE_4X_CARDINALITY_STR}`
- materialization_mode: `{resolved['materialization_mode']}`
- exhaustive_materialization: `{resolved['exhaustive_materialization']}`
- Notes: {resolved['notes']}

## Finite-Step Trajectory Diagnostics
- Observation kind: `{diagnostics.get("observation_kind")}`
- Finite step count: {diagnostics.get("finite_step_count")}
- Observed min / max / span: {diagnostics.get("observed_min")} / {diagnostics.get("observed_max")} / {diagnostics.get("observed_span")}
- Fixed-point non-convergence indicator: {diagnostics.get("fixed_point_non_convergence_indicator")}
- Disclaimer: {diagnostics.get("disclaimer")}

## Epistemic Labeling Breakdown
{chr(10).join(f"- {item}" for item in labels)}

## Verification Boundary, Falsifiability, and Reproducibility
- 公開コードで同じ大域指数または (mode_index, base_class_idx) を再実行し、同じ命名が得られること。
- 認識論ラベルが常に 仮説 であり、physical_validity が NOT_VERIFIED であること。
- 構造 SHA-256 が正準ペイロードから再計算できること。
- 4 * 11**111 状態の全列挙や完全ダンプを行っていないこと。
- 命名を物理法則・数学的証明・未解決問題の個数として提示していないこと。

- Portable structural SHA-256: `{structural_sha256}`
- Digest policy: hash canonical JSON of integer-quantized structural metadata and decimal BigInt strings; do not hash platform-dependent raw float reprs.
- History retained: {HISTORY_VALUE} / {HISTORY_STATUS}

---
[Certified by Kindrithia Unified Pipeline as a structured annotation record]
[Not a peer-reviewed publication; not a physically proven final theory]
"""
    markdown = normalize(markdown)
    _assert_no_hardcoded_pass_claims(markdown)
    if "[仮説]" not in markdown:
        raise RuntimeError("lattice 4x annotation report must carry [仮説] tags")
    markdown_sha256 = sha256_hex(markdown)
    universe = lattice_4x_to_universe_state(resolved)
    ai_log = build_ai_log(universe, timestamp=stamp)
    ai_markdown = build_ai_markdown(ai_log)
    node = lattice_4x_entry_to_node(resolved)
    ledger = {
        "title": f"{resolved['title_ja']} — 構造化仮説注釈メモ",
        "target_id": resolved["conjecture_id"],
        "hash": structural_sha256,
        "markdown_sha256": markdown_sha256,
        "author": AUTHOR,
        "timestamp": stamp,
        "package_id": PACKAGE_ID,
        "laboratory_version": LABORATORY_VERSION,
        "epistemic_label": "仮説",
        "physical_validity": PHYSICAL_VALIDITY,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "banner": ANNOTATION_BANNER,
        "history": {"value": HISTORY_VALUE, "status": HISTORY_STATUS},
        "conjecture_detector_version": CONJECTURE_VERSION,
        "global_index_str": resolved["global_index_str"],
        "taxonomy_role": resolved["taxonomy_role"],
        "exhaustive_materialization": False,
    }
    report = {
        "title": ledger["title"],
        "author": AUTHOR,
        "version": f"v{LABORATORY_VERSION}",
        "package_id": PACKAGE_ID,
        "timestamp": stamp,
        "target_id": resolved["conjecture_id"],
        "kind": "lattice_4x_hypothesis",
        "epistemic_classification": "仮説",
        "physical_validity": PHYSICAL_VALIDITY,
        "mathematical_proof_status": resolved["mathematical_proof_status"],
        "taxonomy_role": resolved["taxonomy_role"],
        "materialization_mode": MATERIALIZATION_MODE,
        "exhaustive_materialization": False,
        "banner": ANNOTATION_BANNER,
        "record": resolved,
        "conjecture_node": {
            "conjecture_id": node.conjecture_id,
            "epistemic_label": node.epistemic_label,
            "physical_validity": node.physical_validity,
        },
        "markdown": markdown,
        "structural_sha256": structural_sha256,
        "markdown_sha256": markdown_sha256,
        "ledger": ledger,
        "universe_state": asdict(universe),
        "ai_log": ai_log,
        "ai_markdown": ai_markdown,
        "physical_validity_established": False,
        "independent_replication": False,
        "peer_reviewed": False,
        "disclaimer": (
            "Lattice 4x names are symbolic hypothesis labels for undefined or "
            "unnamed formulas, not proofs of physical laws, peer review, or RH."
        ),
    }
    dumped = json.dumps(report, ensure_ascii=False, allow_nan=False, default=str)
    _assert_no_hardcoded_pass_claims(dumped)
    if ANNOTATION_BANNER not in markdown:
        raise RuntimeError("annotation report must carry the structured-record banner")
    return report


# ============================================================
# Unified Pipeline: A〜D 全包含
# ============================================================

class KindrithiaPipeline:
    """
    A〜Dをすべて内包した統合パイプライン。

    A) 既存構造をベースに再構成
    B) 既存の振る舞いを維持しつつ拡張
    C) 論文生成とAIログ生成を分離可能
    D) 翻訳関数（UniverseState → AIログ）を明示的に提供
    """

    def __init__(self, author: str = AUTHOR):
        self.author = author
        self.logic = KindrithiaLogic()
        self.publisher = KindrithiaPublisher(author=author)

    def execute_paper(
        self,
        title: str,
        content: str,
        formula: str,
        *,
        timestamp: str | None = None,
        outdir: str = "kindrithia_papers",
    ) -> str:
        if self.logic.verify(formula):
            result = self.publisher.save_paper(title, content, outdir=outdir, timestamp=timestamp)
            return (
                f"✨ 論文『{title}』が正本として確定・保存されました！\n"
                f"- Markdown: {result['markdown']}\n"
                f"- Ledger: {result['ledger']}\n"
                f"- SHA-256: {result['hash']}\n"
                f"- Note: structured annotation record; not a peer-reviewed paper."
            )
        return (
            f"⚠️ 論文『{title}』は Kindrithia 公理系の明示パターンを満たさないため保存しませんでした。"
        )

    def execute_ai_log(
        self,
        state: UniverseState,
        *,
        timestamp: str | None = None,
        outdir: str = "kindrithia_ai_logs",
    ) -> Dict[str, str]:
        return save_ai_log(state, outdir=outdir, timestamp=timestamp)

    def generate_equation_annotation_report(
        self,
        target: Any = None,
        *,
        timestamp: str | None = None,
        lattice_index: Any = None,
        num_points: int = DEFAULT_NUM_POINTS,
    ) -> dict[str, Any]:
        return generate_equation_annotation_report(
            target,
            timestamp=timestamp,
            lattice_index=lattice_index,
            num_points=num_points,
        )

    def build_conjecture_annotation_report(
        self,
        node: Any,
        *,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        return build_conjecture_annotation_report(node, timestamp=timestamp)

    def build_lattice_4x_annotation_report(
        self,
        entry_or_index: Any = None,
        *,
        lattice_4x_index: Any = None,
        lattice_mode: Any = None,
        base_class: Any = None,
        timestamp: str | None = None,
        max_steps: int = 8,
    ) -> dict[str, Any]:
        return build_lattice_4x_annotation_report(
            entry_or_index,
            lattice_4x_index=lattice_4x_index,
            lattice_mode=lattice_mode,
            base_class=base_class,
            timestamp=timestamp,
            max_steps=max_steps,
        )


def _cli_timestamp(value: str | None) -> str | None:
    if value is None:
        return None
    return normalize(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eq", type=str, default=None, help="Equation id such as 1, eq8, or 11111")
    parser.add_argument("--lattice-index", type=str, default=None, help="Decimal lattice index in [0, 11**111)")
    parser.add_argument("--lattice-4x-index", type=str, default=None, help="Decimal global index in [0, 4 * 11**111)")
    parser.add_argument("--lattice-mode", type=str, default=None, help="Decimal lattice mode index in [0, 11**111)")
    parser.add_argument("--base-class", type=int, default=None, help="Named conjecture class index in 0..3")
    parser.add_argument("--conjecture", type=str, default=None, help="Named conjecture id such as TC-CIRC-01")
    parser.add_argument("--ai-log", action="store_true", help="Also emit the translated AI log")
    parser.add_argument("--json", action="store_true", help="Print the full JSON report")
    parser.add_argument("--timestamp", type=str, default=None, help="Deterministic timestamp for reproducible hashes")
    parser.add_argument("--points", type=int, default=DEFAULT_NUM_POINTS)
    parser.add_argument("--steps", type=int, default=8, help="Finite conjecture steps, clamped to 1..10000")
    parser.add_argument("--outdir", type=str, default=None, help="Optional directory for Markdown/JSON artifacts")
    parser.add_argument("--formula", type=str, default=None, help="Optional baseline-pattern check string")
    args = parser.parse_args(argv)

    try:
        lattice_4x_requested = (
            args.lattice_4x_index is not None
            or args.lattice_mode is not None
            or args.base_class is not None
        )
        if (
            args.eq is None
            and args.lattice_index is None
            and args.formula is None
            and args.conjecture is None
            and not lattice_4x_requested
        ):
            parser.print_help()
            return 0

        if (
            args.formula is not None
            and args.eq is None
            and args.lattice_index is None
            and args.conjecture is None
            and not lattice_4x_requested
        ):
            ok = KindrithiaLogic().verify(args.formula)
            return 0 if ok else 1

        timestamp = _cli_timestamp(args.timestamp)
        if lattice_4x_requested:
            if args.eq is not None or args.lattice_index is not None or args.conjecture is not None:
                raise ValueError(
                    "pass lattice 4x flags separately from --eq, --lattice-index, or --conjecture"
                )
            if args.lattice_4x_index is not None and (
                args.lattice_mode is not None or args.base_class is not None
            ):
                raise ValueError("pass either --lattice-4x-index or --lattice-mode with --base-class")
            if args.lattice_4x_index is None and (args.lattice_mode is None or args.base_class is None):
                raise ValueError("--lattice-mode requires --base-class, and --base-class requires --lattice-mode")
            report = build_lattice_4x_annotation_report(
                lattice_4x_index=args.lattice_4x_index,
                lattice_mode=args.lattice_mode,
                base_class=args.base_class,
                timestamp=timestamp,
                max_steps=args.steps,
            )
        elif args.conjecture is not None:
            if args.eq is not None or args.lattice_index is not None:
                raise ValueError("pass --conjecture separately from --eq or --lattice-index")
            from tetsushi_conjecture_detector import (
                CouncilGoldenModuloConjecture,
                GOLDEN_ACCEL,
                NegativeWingMarginRefrainConjecture,
                RESONANCE_HZ,
                TetLehneMicroQBalanceConjecture,
                ValResonanceDriftConjecture,
                bind_lattice_conjecture,
                sakagami_delta,
            )

            named = {
                "TC-CIRC-01": lambda: ValResonanceDriftConjecture().build_node(
                    RESONANCE_HZ, sakagami_delta(), max_steps=args.steps
                ),
                "TC-CIRC-02": lambda: CouncilGoldenModuloConjecture().build_node(
                    GOLDEN_ACCEL, sakagami_delta(), max_steps=args.steps
                ),
                "TC-CIRC-03": lambda: TetLehneMicroQBalanceConjecture().build_node(max_steps=args.steps),
                "TC-CIRC-04": lambda: NegativeWingMarginRefrainConjecture().build_node(max_steps=args.steps),
            }
            key = args.conjecture.strip()
            if key in named:
                node = named[key]()
            elif key.startswith("lattice:"):
                node = bind_lattice_conjecture(int(key.split(":", 1)[1]), max_steps=args.steps)
            else:
                raise ValueError("conjecture must be TC-CIRC-01..04 or lattice:<index>")
            report = build_conjecture_annotation_report(node, timestamp=timestamp)
        else:
            report = generate_equation_annotation_report(
                args.eq,
                timestamp=timestamp,
                lattice_index=args.lattice_index,
                num_points=args.points,
            )

        if args.outdir:
            out = Path(args.outdir)
            out.mkdir(parents=True, exist_ok=True)
            stem = sanitize_filename(report["target_id"])
            md_path = out / f"annotation_{stem}.md"
            json_path = out / f"annotation_{stem}.json"
            ledger_path = out / f"ledger_{stem}.json"
            md_path.write_text(report["markdown"] + "\n", encoding="utf-8")
            json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
            ledger_path.write_text(json.dumps(report["ledger"], ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            if args.ai_log:
                ai_md = out / f"ai_log_{stem}.md"
                ai_json = out / f"ai_log_{stem}.json"
                ai_md.write_text(report["ai_markdown"] + "\n", encoding="utf-8")
                ai_json.write_text(json.dumps(report["ai_log"], ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        if args.json:
            payload = report if args.ai_log else {key: report[key] for key in report if key not in {"ai_log", "ai_markdown", "universe_state"}}
            print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str))
        else:
            print(report["markdown"])
            print()
            print(f"structural_sha256={report['structural_sha256']}")
            print(f"markdown_sha256={report['markdown_sha256']}")
            print(f"epistemic_classification={report['epistemic_classification']}")
            print(f"physical_validity={report['physical_validity']}")
            if args.ai_log:
                print()
                print(report["ai_markdown"])
                print(f"ai_log_sha256={report['ai_log']['body_hash']}")
        return 0
    except (ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
