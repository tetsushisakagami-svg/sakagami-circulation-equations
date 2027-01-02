import json
from pathlib import Path

import pytest

import kindrithia_canonical_guard_v1_004 as guard


COMMIT = "a" * 40
BODY_TEXT = "canonical body for guard tests\n"


def _generated_anchor(manifest_sha256: str, body_sha256: str) -> str:
    return (
        "KINDRITHIA CANONICAL MANIFEST ANCHOR\n"
        "====================================\n"
        f"Canonical ID : {guard.CANONICAL_ID}\n"
        f"Guard Version: {guard.VERSION}\n"
        "Runner       : 1.005\n"
        f"Source Commit: {COMMIT}\n"
        f"Body SHA-256 : {body_sha256}\n"
        f"Manifest SHA : {manifest_sha256}\n"
        "\n"
        "Scope:\n"
        "- Physical validation: NOT_PERFORMED\n"
        "- Independent replication: NOT_PERFORMED\n"
        "- OpenAI official certification: NONE_CONFIRMED\n"
        "- Guaranteed eternal storage: FALSE\n"
    )


def _pin_fixture(tmp_path: Path) -> tuple[Path, Path, str, str]:
    body = tmp_path / "body.txt"
    body.write_text(BODY_TEXT, encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    assert guard.pin(body, manifest, COMMIT) == 0
    manifest_sha256 = guard.sha256_text(guard.read_limited_text(manifest))
    body_sha256 = guard.sha256_text(guard.normalize_text(BODY_TEXT))
    return body, manifest, manifest_sha256, body_sha256


def test_read_pinned_anchor_accepts_bare_digest(tmp_path):
    digest = "ab" * 32
    path = tmp_path / "anchor.txt"
    path.write_text(digest + "\n", encoding="utf-8")
    assert guard.read_pinned_anchor(path) == digest


def test_read_pinned_anchor_accepts_generated_anchor_file_with_heading(tmp_path):
    manifest_sha256 = "cd" * 32
    body_sha256 = "ef" * 32
    path = tmp_path / "generated_anchor.txt"
    path.write_text(_generated_anchor(manifest_sha256, body_sha256), encoding="utf-8")
    assert guard.read_pinned_anchor(path) == manifest_sha256
    assert guard.read_pinned_anchor(path) != body_sha256


def test_read_pinned_anchor_accepts_labeled_manifest_sha_field(tmp_path):
    digest = "12" * 32
    path = tmp_path / "labeled_anchor.txt"
    path.write_text(f"Manifest SHA : {digest}\n", encoding="utf-8")
    assert guard.read_pinned_anchor(path) == digest


def test_read_pinned_anchor_rejects_manifest_sha_value_with_spaces(tmp_path):
    digest = "12" * 32
    path = tmp_path / "spaced_manifest_sha.txt"
    path.write_text(
        f"Manifest SHA : {digest}\n"
        "Manifest SHA : not a valid digest\n",
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="64 hex SHA-256"):
        guard.read_pinned_anchor(path)

    only_spaced = tmp_path / "only_spaced_manifest_sha.txt"
    only_spaced.write_text("Manifest SHA : not a valid digest\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="64 hex SHA-256"):
        guard.read_pinned_anchor(only_spaced)


def test_read_pinned_anchor_rejects_duplicate_manifest_sha_fields(tmp_path):
    valid = "ab" * 32
    other = "cd" * 32

    valid_then_invalid = tmp_path / "valid_then_invalid.txt"
    valid_then_invalid.write_text(
        f"Manifest SHA : {valid}\n"
        "Manifest SHA : not-a-valid-digest\n",
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="64 hex SHA-256"):
        guard.read_pinned_anchor(valid_then_invalid)

    two_valid = tmp_path / "two_valid.txt"
    two_valid.write_text(
        f"Manifest SHA : {valid}\n"
        f"Manifest SHA : {other}\n",
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="exactly one Manifest SHA-256"):
        guard.read_pinned_anchor(two_valid)


def test_read_pinned_anchor_rejects_malformed_file(tmp_path):
    path = tmp_path / "malformed_anchor.txt"
    path.write_text("KINDRITHIA CANONICAL MANIFEST ANCHOR\nnot-a-sha256\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="64 hex SHA-256"):
        guard.read_pinned_anchor(path)

    empty = tmp_path / "empty_anchor.txt"
    empty.write_text("# only a comment\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="no SHA-256"):
        guard.read_pinned_anchor(empty)

    bad_label = tmp_path / "bad_label.txt"
    bad_label.write_text("Manifest SHA : not-a-valid-digest\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="64 hex SHA-256"):
        guard.read_pinned_anchor(bad_label)


def test_verify_without_pinned_anchor_keeps_default_checks(tmp_path, capsys):
    body, manifest, manifest_sha256, _body_sha256 = _pin_fixture(tmp_path)
    report_path = tmp_path / "report.json"
    capsys.readouterr()

    exit_code = guard.verify(body, manifest, manifest_sha256, report_path)
    captured = capsys.readouterr()
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert exit_code == 0
    assert report["status"] == "CANONICAL_INTEGRITY_CONFIRMED"
    assert "pinned_anchor" not in report["checks"]
    assert all(report["checks"].values())
    assert "pinned_anchor" not in captured.out
    assert "FAIL" not in captured.out
    assert "CANONICAL_INTEGRITY_CONFIRMED" in captured.out


def test_verify_mismatched_pinned_anchor_reports_failed_check(tmp_path, capsys):
    body, manifest, manifest_sha256, body_sha256 = _pin_fixture(tmp_path)
    pin_path = tmp_path / "pinned_anchor.txt"
    pin_path.write_text(_generated_anchor("00" * 32, body_sha256), encoding="utf-8")
    report_path = tmp_path / "report.json"
    capsys.readouterr()

    exit_code = guard.verify(
        body,
        manifest,
        manifest_sha256,
        report_path,
        pin_path,
    )
    captured = capsys.readouterr()
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert exit_code == 1
    assert report["status"] == "FAIL_CLOSED"
    assert report["checks"]["manifest_sha256"] is True
    assert report["checks"]["body_sha256"] is True
    assert report["checks"]["pinned_anchor"] is False
    assert report["pinned_anchor_reason"] == (
        "pinned anchor SHA-256 does not match the expected "
        "and actual manifest SHA-256"
    )
    assert "pinned_anchor" in captured.out
    assert "FAIL" in captured.out
    assert "REASON: pinned anchor SHA-256 does not match" in captured.out
    assert "FAIL_CLOSED" in captured.out
    printed_checks = [
        line for line in captured.out.splitlines() if ": PASS" in line or ": FAIL" in line
    ]
    assert printed_checks
    assert any(line.startswith("pinned_anchor") and line.endswith("FAIL") for line in printed_checks)
    assert not all(line.endswith("PASS") for line in printed_checks)


def test_verify_rehashed_manifest_fails_when_pinned_anchor_kept(tmp_path, capsys):
    body, manifest, original_anchor, body_sha256 = _pin_fixture(tmp_path)
    pin_path = tmp_path / "pinned_anchor.txt"
    pin_path.write_text(original_anchor + "\n", encoding="utf-8")
    body.write_text(BODY_TEXT + "tamper\n", encoding="utf-8")
    rebuilt = guard.build_manifest(body, COMMIT)
    manifest.write_text(guard.manifest_text(rebuilt), encoding="utf-8")
    rebuilt_anchor = guard.sha256_text(guard.read_limited_text(manifest))
    assert rebuilt_anchor != original_anchor
    report_path = tmp_path / "report.json"
    capsys.readouterr()

    # 期待アンカーまで新しい値に置き換えても、別に保管した控えが残っていれば拒否する。
    exit_code = guard.verify(
        body,
        manifest,
        rebuilt_anchor,
        report_path,
        pin_path,
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert exit_code == 1
    assert report["status"] == "FAIL_CLOSED"
    assert report["checks"]["manifest_sha256"] is True
    assert report["checks"]["pinned_anchor"] is False
    assert report["pinned_anchor_sha256"] == original_anchor


def test_verify_pinned_anchor_must_match_expected_and_actual(tmp_path, capsys):
    body, manifest, manifest_sha256, body_sha256 = _pin_fixture(tmp_path)
    pin_path = tmp_path / "pinned_anchor.txt"
    report_path = tmp_path / "report.json"

    # 控えが期待値とだけ一致し、実マニフェストとは食い違う場合。
    pin_path.write_text(manifest_sha256 + "\n", encoding="utf-8")
    body.write_text(BODY_TEXT + "tamper\n", encoding="utf-8")
    rebuilt = guard.build_manifest(body, COMMIT)
    manifest.write_text(guard.manifest_text(rebuilt), encoding="utf-8")
    rebuilt_anchor = guard.sha256_text(guard.read_limited_text(manifest))
    assert rebuilt_anchor != manifest_sha256
    capsys.readouterr()
    exit_code = guard.verify(body, manifest, manifest_sha256, report_path, pin_path)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert exit_code == 1
    assert report["checks"]["pinned_anchor"] is False
    assert report["checks"]["manifest_sha256"] is False

    # 控えが実マニフェストとだけ一致し、期待値とは食い違う場合。
    body.write_text(BODY_TEXT, encoding="utf-8")
    restored = guard.build_manifest(body, COMMIT)
    manifest.write_text(guard.manifest_text(restored), encoding="utf-8")
    manifest_sha256 = guard.sha256_text(guard.read_limited_text(manifest))
    pin_path.write_text(manifest_sha256 + "\n", encoding="utf-8")
    other_expected = "11" * 32
    assert other_expected != manifest_sha256
    capsys.readouterr()
    exit_code = guard.verify(body, manifest, other_expected, report_path, pin_path)
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert exit_code == 1
    assert report["checks"]["manifest_sha256"] is False
    assert report["checks"]["pinned_anchor"] is False
    assert report["pinned_anchor_sha256"] == manifest_sha256
