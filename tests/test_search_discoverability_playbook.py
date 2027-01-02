import json
import os
import subprocess
import sys
from pathlib import Path

from search_discoverability_playbook import PLAYBOOK, PLAYBOOK_VERSION, inspect_local_repo


ROOT = Path(__file__).resolve().parents[1]
GITHUB_URL = "https://github.com/tetsushisakagami-svg/sakagami-circulation-equations"
HOMEPAGE_URL = "https://circulation-equations.apps.grok.bot"
GITHUB_PAGES_URL = "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/"
BOOLEAN_CHECKS = (
    "readme_md",
    "mentions_japanese_name",
    "mentions_english_name",
    "llms_txt",
    "machine_readable_json",
    "versions_md",
    "html_has_title",
    "html_has_meta_description",
    "html_has_canonical",
    "github_pages_index",
    "github_pages_nojekyll",
    "github_pages_robots",
    "github_pages_sitemap",
    "index_has_robots_index_follow",
    "index_canonical_github_pages",
    "index_has_json_ld",
    "metadata_mentions_github_pages",
)
AUDIT_SCORE = f"{len(BOOLEAN_CHECKS)}/{len(BOOLEAN_CHECKS)}"


def test_playbook_has_seo_01_through_seo_07():
    item_ids = [item.item_id for item in PLAYBOOK]
    assert item_ids == [f"SEO-0{index}" for index in range(1, 8)]
    assert len(PLAYBOOK) == 7
    assert {item.priority for item in PLAYBOOK} <= {"HIGH", "MEDIUM", "LOW"}
    assert PLAYBOOK_VERSION == "1.100"
    combined_actions = " ".join(item.action for item in PLAYBOOK)
    assert GITHUB_PAGES_URL.rstrip("/") in combined_actions


def test_inspect_local_repo_scores_current_tree():
    previous = Path.cwd()
    try:
        os.chdir(ROOT)
        audit = inspect_local_repo(Path("."))
    finally:
        os.chdir(previous)

    assert audit["exists"] is True
    assert audit["score"] == AUDIT_SCORE
    checks = audit["checks"]
    for key in BOOLEAN_CHECKS:
        assert checks[key] is True
    assert checks["html_pages_found"] >= 2


def test_inspect_local_repo_missing_directory_is_safe(tmp_path):
    missing = tmp_path / "does-not-exist"
    audit = inspect_local_repo(missing)
    assert audit["exists"] is False
    assert audit["path"] == str(missing)
    assert audit["checks"] == {}


def test_cli_json_includes_playbook_and_local_audit():
    completed = subprocess.run(
        [
            sys.executable,
            str(ROOT / "search_discoverability_playbook.py"),
            "--repo-dir",
            ".",
            "--json",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(completed.stdout)
    assert "playbook" in payload
    assert "local_audit" in payload
    assert payload["playbook_version"] == "1.100"
    assert payload["github_pages_url"] == GITHUB_PAGES_URL
    assert [item["item_id"] for item in payload["playbook"]] == [
        f"SEO-0{index}" for index in range(1, 8)
    ]
    assert payload["local_audit"]["exists"] is True
    assert payload["local_audit"]["score"] == AUDIT_SCORE


def test_public_metadata_keeps_version_and_canonical_urls():
    texts = {
        name: (ROOT / name).read_text(encoding="utf-8")
        for name in ("README.md", "llms.txt", "machine_readable.json", "VERSIONS.md")
    }
    combined = "\n".join(texts.values())
    for name, text in texts.items():
        assert "3.900" in text, name
        assert "hpc_supercomputer_bridge.py" in text, name
        assert "symbolic_verification.py" in text, name
        assert "falsification_benchmark.py" in text, name
        assert "precision_and_interval_audit.py" in text, name
        assert "earth_1l_special_bridge.py" in text, name
        assert "tetsushi_conjecture_detector.py" in text, name
        assert "2.100" in text, name
        assert "search_discoverability_playbook.py" in text, name
        assert GITHUB_URL in text, name
        assert HOMEPAGE_URL in text, name
        assert GITHUB_PAGES_URL.rstrip("/") in text, name
        assert "0.81649658" in text, name
        assert "RESOLVED_INPUT_ERROR" in text, name

    readme = texts["README.md"]
    heading = readme.splitlines()[0]
    opening = "\n".join(readme.splitlines()[:12])
    assert heading.startswith("# ")
    assert "阪上循環方程式群" in heading
    assert "Sakagami Circulation Equations" in heading
    assert "阪上循環方程式群" in opening
    assert "Sakagami Circulation Equations" in opening
    assert "tetsushisakagami-svg" in opening
    assert "観測・推論・仮説・比喩" in readme
    assert "search_discoverability_playbook.py" in readme
    assert "Deploy from a branch" in readme
    assert "/docs" in readme

    data = json.loads(texts["machine_readable.json"])
    assert data["laboratory_version"] == "4.106"
    assert data["github_owner"] == "tetsushisakagami-svg"
    assert data["repository_url"] == GITHUB_URL
    assert data["homepage_url"] == HOMEPAGE_URL
    assert data["github_pages_url"] == GITHUB_PAGES_URL
    assert data["modules"]["tetsushi_conjecture_detector"]["version"] == "2.100"
    assert data["modules"]["search_discoverability_playbook"]["file"] == (
        "search_discoverability_playbook.py"
    )
    assert data["modules"]["search_discoverability_playbook"]["version"] == "1.100"
    assert data["verification"]["physical_validity_established"] is False
    assert data["verification"]["independent_replication"] is False
    assert data["verification"]["peer_reviewed"] is False

    html = (ROOT / "docs" / "discoverability.html").read_text(encoding="utf-8")
    assert "<title>" in html and "</title>" in html
    assert '<meta name="description"' in html
    assert '<meta name="robots" content="index, follow">' in html
    assert (
        '<link rel="canonical" href="https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/discoverability.html">'
        in html
    )
    assert 'property="og:title"' in html
    assert "application/ld+json" in html
    assert GITHUB_URL in html
    assert HOMEPAGE_URL in html
    assert GITHUB_PAGES_URL in html
    assert "NOT_VERIFIED" in combined or "未検証" in combined
    assert "physical_validity_established\": false" in texts["machine_readable.json"]
    assert "査読" in readme
    assert "ALL_GREEN" not in html
    assert "111%" not in html


def test_github_pages_landing_page_has_search_metadata():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "<title>" in html and "</title>" in html
    assert "阪上循環方程式群" in html
    assert "Sakagami Circulation Equations" in html
    assert '<meta name="description"' in html
    assert '<meta name="robots" content="index, follow">' in html
    assert f'<link rel="canonical" href="{GITHUB_PAGES_URL}">' in html
    assert 'property="og:title"' in html
    assert 'property="og:url"' in html
    assert 'name="twitter:card"' in html
    assert "application/ld+json" in html
    assert '"version": "4.106"' in html
    assert "Verification Laboratory v4.106" in html
    assert "earth_1l_special_bridge.py" in html
    assert "hpc_supercomputer_bridge.py" in html
    assert "symbolic_verification.py" in html
    assert "falsification_benchmark.py" in html
    assert "precision_and_interval_audit.py" in html
    assert "66/66" in html
    assert "32/32" in html
    assert "HYPOTHESIS_BRIDGE" in html
    assert "UNPROVEN_THOUGHT_EXPERIMENT" in html
    assert "Fugaku" in html or "富岳" in html
    assert GITHUB_URL in html
    assert HOMEPAGE_URL in html
    assert "llms.txt" in html
    assert "machine_readable.json" in html
    assert "VERSIONS.md" in html
    assert "仮説" in html
    assert "NOT_VERIFIED" in html
    assert "研究・検証中" in html
    assert "観測" in html and "推論" in html and "比喩" in html
    assert "0.81649658" in html
    assert "RESOLVED_INPUT_ERROR" in html
    assert "viewport" in html
    assert "ALL_GREEN" not in html
    assert "111%" not in html
    assert (ROOT / "docs" / ".nojekyll").exists()

    robots = (ROOT / "docs" / "robots.txt").read_text(encoding="utf-8")
    assert "Allow: /" in robots
    assert f"Sitemap: {GITHUB_PAGES_URL}sitemap.xml" in robots

    sitemap = (ROOT / "docs" / "sitemap.xml").read_text(encoding="utf-8")
    assert GITHUB_PAGES_URL in sitemap
    assert f"{GITHUB_PAGES_URL}discoverability.html" in sitemap
    assert "urlset" in sitemap
