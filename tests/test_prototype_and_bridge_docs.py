"""Documentation checks for prototype-run records and the equation bridge catalog."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_iphone_final_record_has_header_and_corrected_wording():
    md = (ROOT / "docs" / "iphone_challenge_2026-12-31.md").read_text(encoding="utf-8")
    html = (ROOT / "docs" / "iphone_challenge_2026-12-31.html").read_text(encoding="utf-8")
    for text in (md, html):
        assert "区分" in text
        assert "観測" in text
        assert "目的" in text
        assert "前提" in text
        assert "一文要約" in text
        assert "現実への直接適用を意図しない" in text
        assert "試作プログラム（版1.005）が pytest を動かしました" in text
        assert "2,130,000,000" in text
        assert "426,000" in text
        assert "8,004" in text
        assert "266,117" in text
        assert "2,110,000,000" in text
        assert "7,920" in text
        assert "91,728,969" in text
        assert "NOT_VERIFIED" in text
        assert "pytestから動かしました" not in text
        assert "ALL_GREEN" not in text


def test_later_prototype_runs_are_separate_and_linked():
    md = (ROOT / "docs" / "prototype_verification_runs_2026-12-31.md").read_text(encoding="utf-8")
    html = (ROOT / "docs" / "prototype_verification_runs_2026-12-31.html").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    index = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    for text in (md, html):
        assert "現実への直接適用を意図しない" in text
        assert "10,015,000,000" in text
        assert "10,035,000,000" in text
        assert "ANOMALY" in text
        assert "1.008 の方が100億ケース到達まで長くかかっています" in text
        assert "NOT_VERIFIED" in text
        assert "ALL_GREEN" not in text
    assert "prototype_verification_runs_2026-12-31.md" in readme
    assert "prototype_verification_runs_2026-12-31.html" in index
    assert "equation_bridge_catalog.html" in index


def test_bridge_docs_state_limits():
    md = (ROOT / "docs" / "equation_bridge_catalog.md").read_text(encoding="utf-8")
    html = (ROOT / "docs" / "equation_bridge_catalog.html").read_text(encoding="utf-8")
    assert "NO_CORRESPONDENCE" in md
    assert "NOT_VERIFIED" in md and "NOT_VERIFIED" in html
    assert "0.81649658" in md


def test_mutation_testing_record_is_linked_and_states_limits():
    md = (ROOT / "docs" / "mutation_testing_2027-01-01.md").read_text(encoding="utf-8")
    html = (ROOT / "docs" / "mutation_testing_2027-01-01.html").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    index = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    sitemap = (ROOT / "docs" / "sitemap.xml").read_text(encoding="utf-8")
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    for text in (md, html):
        assert "NOT_VERIFIED" in text
        assert "EQUIVALENT-by-tolerance" in text
        assert "17/18" in text
        assert "30/35" in text
        assert "38/58" in text
        assert "24/24" in text
        assert "ALL_GREEN" not in text
        assert "観測" in text
        assert "推論" in text
    assert "mutation_testing_2027-01-01.md" in readme
    assert "mutation_testing_2027-01-01.html" in index
    assert "mutation_testing_2027-01-01.html" in sitemap
    docs_llms = (ROOT / "docs" / "llms.txt").read_text(encoding="utf-8")
    mutation_link = (
        "[docs/mutation_testing_2027-01-01.md]"
        "(https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/mutation_testing_2027-01-01.md)"
    )
    assert mutation_link in llms
    assert mutation_link in docs_llms
    assert llms == docs_llms
    assert "table-wrap" in html
    assert "overflow-x: auto" in html
