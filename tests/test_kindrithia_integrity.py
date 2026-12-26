import hashlib
import unicodedata
from pathlib import Path

import kindrithia_charter_practical_v1_003 as charter
import kindrithia_system_status_report_v1_0 as status
from kindrithia_public_validation_pipeline_v1_0 import extract_manifest_sha256
from kindrithia_repository_repair_patch_v1_1 import _extract_anchor_sha256


ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "KINDRITHIA_CHARTER_PRACTICAL_1_003.txt"


def test_charter_compiler_reads_canonical_txt():
    txt = CANONICAL.read_text(encoding="utf-8")
    assert charter.normalize(charter.BODY) == charter.normalize(txt)
    digest = charter.sha256(charter.normalize(txt))
    assert digest == "3f8ee2c55500cc5b8d8f2e209900e63f5ca47c1b973ea70003a9ef310559c105"
    result = charter.integrity_check(txt)
    assert result["compatible_with_previous"] is True
    assert "1.003" in result["matched_versions"]
    assert result["status"] == "HASH_MATCHED"
    assert result["physical_validation"] == "NOT_PERFORMED"


def test_unknown_placeholder_is_not_treated_as_hash_match():
    result = charter.integrity_check("not the canonical body")
    assert result["compatible_with_previous"] is False
    assert result["matched_versions"] == []


def test_anchor_parser_accepts_finalize_document():
    digest = "a" * 64
    document = (
        "KINDRITHIA CANONICAL MANIFEST ANCHOR\n"
        f"Body SHA-256 : {'b' * 64}\n"
        f"Manifest SHA : {digest}\n"
    )
    assert extract_manifest_sha256(digest) == digest
    assert extract_manifest_sha256(document) == digest
    assert _extract_anchor_sha256(document) == digest


def test_status_report_inspects_files_and_keeps_history():
    report = status.generate_status_report()
    assert report["version"] == "1.1"
    assert report["research_stance"]["physical_validity"] == "NOT_PERFORMED"
    assert report["research_stance"]["peer_reviewed"] is False
    past = report["scientific_integrity_declarations"]["past_observations"][0]
    assert past["value"] == 0.81649658
    assert past["status"] == "RESOLVED_INPUT_ERROR"
    license_row = next(item for item in report["observed_files"]["public"] if item["file"] == "LICENSE")
    assert license_row["present"] is True
    dumped = str(report)
    assert "87 checks" not in dumped
    assert "MATHEMATICAL_CORE_CONSISTENT" not in dumped


def test_canonical_txt_hash_is_stable_under_nfc():
    raw = CANONICAL.read_text(encoding="utf-8")
    normalized = unicodedata.normalize("NFC", raw).replace("\r\n", "\n").replace("\r", "\n")
    assert hashlib.sha256(normalized.encode("utf-8")).hexdigest() == (
        "3f8ee2c55500cc5b8d8f2e209900e63f5ca47c1b973ea70003a9ef310559c105"
    )
