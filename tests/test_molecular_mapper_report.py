import hashlib
import json

import pytest

import molecular_mapper_report as reader


def signed_report():
    data = {
        "version": "2.000",
        "status": "PASS_WITH_WARNINGS",
        "molecule_count": 1,
        "profiles": [{"name": "example"}],
        "derived_axes": [{"molecule": "example", "conjugation_score": None,
                          "reactivity_score": 4.0, "steric_score": 32.5,
                          "polarity_score": 3.5, "confidence": 0.25}],
        "correlation_matrix": [[None] * 4 for _ in range(4)],
        "findings": [{"severity": "WARNING"}],
        "nearest_pairs": [],
        "outlier_scores": [],
        "failure_memory": [],
        "epistemic_status": {"chemical_truth": "UNVERIFIED"},
    }
    return sign(data)


def sign(data):
    body = {key: value for key, value in data.items() if key != "sha256"}
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {**body, "sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest()}


def test_reads_valid_report_and_detects_changes(tmp_path):
    path = tmp_path / "report.json"
    report = signed_report()
    path.write_text(json.dumps(report), encoding="utf-8")
    assert reader.load_report(path)["status"] == "PASS_WITH_WARNINGS"
    report["molecule_count"] = 2
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        reader.load_report(path)


def test_rejects_status_that_contradicts_findings(tmp_path):
    report = signed_report()
    report["status"] = "PASS"
    path = tmp_path / "report.json"
    path.write_text(json.dumps(sign(report)), encoding="utf-8")
    with pytest.raises(ValueError, match="contradicts"):
        reader.load_report(path)


@pytest.mark.parametrize("text", ['{"x": NaN}', '{"x":1,"x":2}'])
def test_rejects_nonstandard_or_ambiguous_json(tmp_path, text):
    path = tmp_path / "report.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        reader.load_report(path)


def test_expected_sha256_rejects_rehashed_tampering(tmp_path):
    path = tmp_path / "report.json"
    original = signed_report()
    path.write_text(json.dumps(original), encoding="utf-8")
    stored = original["sha256"]
    assert reader.load_report(path, expected_sha256=stored)["status"] == "PASS_WITH_WARNINGS"

    tampered = dict(original)
    tampered["derived_axes"] = [dict(original["derived_axes"][0])]
    tampered["derived_axes"][0]["reactivity_score"] = 5.0
    resigned = sign(tampered)
    path.write_text(json.dumps(resigned), encoding="utf-8")
    # 鍵なしハッシュだけなら、中身と sha256 を揃えて作り直すと通る。
    assert reader.load_report(path)["status"] == "PASS_WITH_WARNINGS"
    with pytest.raises(ValueError, match="separately stored expected sha256"):
        reader.load_report(path, expected_sha256=stored)
    with pytest.raises(ValueError, match="separately stored expected sha256"):
        reader.load_report(path, expected_sha256="00" * 32)


def test_expected_sha256_is_case_insensitive_and_rejects_prefix_or_last_digit_mismatch(tmp_path):
    path = tmp_path / "report.json"
    original = signed_report()
    path.write_text(json.dumps(original), encoding="utf-8")
    stored = original["sha256"]
    assert reader.load_report(path, expected_sha256=stored.upper())["status"] == "PASS_WITH_WARNINGS"
    assert reader.load_report(path, expected_sha256=f"  {stored.upper()}  ")["status"] == "PASS_WITH_WARNINGS"

    flipped_last = stored[:-1] + ("0" if stored[-1] != "0" else "1")
    assert flipped_last[:16] == stored[:16]
    assert flipped_last != stored
    with pytest.raises(ValueError, match="separately stored expected sha256"):
        reader.load_report(path, expected_sha256=flipped_last)

    prefix_only = stored[:16] + ("0" * 48)
    if prefix_only == stored:
        prefix_only = stored[:16] + ("1" * 48)
    with pytest.raises(ValueError, match="separately stored expected sha256"):
        reader.load_report(path, expected_sha256=prefix_only)
