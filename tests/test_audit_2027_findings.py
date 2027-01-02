"""Checks for the 2027-01-02 public-audit wording and label fixes."""

from __future__ import annotations

import json
import re
from pathlib import Path

from molecular_mapper_report import load_report
import kindrithia_canonical_guard_v1_004 as guard


ROOT = Path(__file__).resolve().parents[1]
PAGES = "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/"
INTERACTIVE = "https://circulation-equations.apps.grok.bot/"


def test_search_canonical_is_github_pages():
    data = json.loads((ROOT / "machine_readable.json").read_text(encoding="utf-8"))
    assert data["canonical_homepage"] == PAGES
    assert data["search_canonical_url"] == PAGES
    assert data["interactive_homepage"] == INTERACTIVE
    assert data["interactive_homepage_sends_noindex"] is True
    assert "currently sends" in data["interactive_homepage_note"]
    assert "2027-01-02" in data["interactive_homepage_note"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    index = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for text in (readme, llms, index):
        assert "noindex" in text
        assert "tetsushisakagami-svg.github.io/sakagami-circulation-equations" in text
    assert "対話型の公式ホームページ" in readme
    assert 'hreflang="en"' not in index
    sitemap = (ROOT / "docs" / "sitemap.xml").read_text(encoding="utf-8")
    assert "index.html" not in sitemap
    assert "<lastmod>2027-01-02</lastmod>" in sitemap
    assert "<lastmod>2027-01-01</lastmod>" not in sitemap


def test_prototype_ledger_claims_are_screen_only():
    paths = [
        ROOT / "docs" / "iphone_challenge_2026-12-31.md",
        ROOT / "docs" / "iphone_challenge_2026-12-31.html",
        ROOT / "docs" / "prototype_verification_runs_2026-12-31.md",
        ROOT / "docs" / "prototype_verification_runs_2026-12-31.html",
    ]
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert "第三者未検証" in text
        assert "改ざんなし" not in text
        assert "現実への直接適用を意図しない" in text


def test_guard_label_does_not_claim_separate_storage():
    source = (ROOT / "kindrithia_canonical_guard_v1_004.py").read_text(encoding="utf-8")
    assert '"PINNED_FILE_GIVEN"' in source
    assert '"NO_PINNED_FILE_GIVEN"' in source
    assert '"SEPARATE_PINNED_FILE"' not in source
    assert '"NOT_PINNED_SEPARATELY"' not in source
    assert "古い記録" in source
    assert "NOT_PINNED_SEPARATELY" in source
    assert guard.VERSION == "1.004"
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "NOT_PINNED_SEPARATELY" in changelog
    assert "older records" in changelog
    assert "c198fc8" in changelog
    assert "5093654" in changelog
    assert "2221180" in changelog
    assert "32e82d9" in changelog


def test_mapper_help_says_canonical_json_hash():
    text = (ROOT / "molecular_mapper_report.py").read_text(encoding="utf-8")
    assert "canonical JSON" in text
    assert "raw" in text
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "正規化 JSON" in readme


def test_catalog_notes_repeated_formulas():
    text = (ROOT / "docs" / "equations_111.md").read_text(encoding="utf-8")
    assert "eq14 と eq42" in text
    assert "107" in text
    catalog = json.loads((ROOT / "equations_111_catalog.json").read_text(encoding="utf-8"))
    formulas = [row["formula"] for row in catalog["equations"]]
    assert len(formulas) == 111
    assert len(set(formulas)) == 107


def test_reference_log_keeps_history_and_includes_eq3():
    rows = [
        json.loads(line)
        for line in (ROOT / "logs" / "reference_check.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert rows[0]["timestamp"].startswith("2026-11-01")
    assert any(row["check"] == "check_eq3_analytic_field" for row in rows)
    note = (ROOT / "logs" / "README.md").read_text(encoding="utf-8")
    assert "2026-11-01" in note


def test_readme_status_and_retention_wording():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "数値検算は選択した入力について実施。物理的意味は未検証" in readme
    assert "本リポジトリのコードはすべて GitHub 上で読める" in readme
    assert "永遠に保存" not in readme
    assert "記録を保持しています" in readme
    email_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    allowed_suffixes = ("@users.noreply.github.com",)
    unexpected = [
        item
        for item in email_re.findall(readme)
        if not item.endswith(allowed_suffixes)
    ]
    assert unexpected == []
    assert "0.81649658" in readme
    assert "RESOLVED_INPUT_ERROR" in readme


def test_pages_copies_and_citation_exist():
    assert (ROOT / "docs" / "llms.txt").read_text(encoding="utf-8") == (
        ROOT / "llms.txt"
    ).read_text(encoding="utf-8")
    assert (ROOT / "docs" / "machine_readable.json").read_text(encoding="utf-8") == (
        ROOT / "machine_readable.json"
    ).read_text(encoding="utf-8")
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert "Tetsushi" in citation
    assert "github.io/sakagami-circulation-equations" in citation
    history = "Laboratory v4.100 adds equation-bridge metadata"
    misattributed = "Laboratory v4.101 adds equation-bridge metadata"
    misattributed_later = "Laboratory v4.102 adds equation-bridge metadata"
    for path in (
        ROOT / "MATH_SPEC.md",
        ROOT / "llms.txt",
        ROOT / "docs" / "llms.txt",
    ):
        text = path.read_text(encoding="utf-8")
        assert history in text
        assert misattributed not in text
        assert misattributed_later not in text
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## v4.101 — 2027-01-02" in changelog
    assert "2027-01-02 audit-fix patch" in changelog
    versions = (ROOT / "VERSIONS.md").read_text(encoding="utf-8")
    assert "この v3.900 の行は、過去の記録をそのまま残すため重複したまま保持しています" in versions


def test_mobile_tables_have_overflow_wrappers():
    for name in ("equation_bridge_catalog.html", "equations_11111_hierarchy.html"):
        html = (ROOT / "docs" / name).read_text(encoding="utf-8")
        assert "overflow-x: auto" in html
        assert "table-wrap" in html
        assert "box-sizing: border-box" in html
        assert "-webkit-overflow-scrolling: touch" in html


def test_published_pytest_count_matches_collection():
    import subprocess
    import sys

    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=600,
    )
    last = [line for line in collected.stdout.splitlines() if "collected" in line][-1]
    count = int(last.split()[0])
    data = json.loads((ROOT / "machine_readable.json").read_text(encoding="utf-8"))
    assert data["entrypoints"]["test_count"] == count
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert str(count) in readme
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert str(count) in changelog
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    assert str(count) in llms
