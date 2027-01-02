"""Discoverability checks for links, versions, and the generated reference bundle."""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from pathlib import Path

from sakagami_equations import SakagamiEquationsBridge

ROOT = Path(__file__).resolve().parents[1]
PAGES = "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations"
RAW = "https://raw.githubusercontent.com/tetsushisakagami-svg/sakagami-circulation-equations/main"
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def _project_version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'(?m)^version = "([^"]+)"', text)
    assert match
    return match.group(1)


def _resolve(target: str, source: Path) -> Path | None:
    target = target.split("#", 1)[0]
    if target.startswith(RAW + "/"):
        return ROOT / target[len(RAW) + 1 :]
    if target.startswith(PAGES + "/"):
        return ROOT / "docs" / target[len(PAGES) + 1 :]
    if target.startswith("https://") or target.startswith("http://"):
        return None
    if target.startswith("../"):
        return (source.parent / target).resolve()
    if source.parent == ROOT / "docs":
        pages_candidate = ROOT / "docs" / target
        if pages_candidate.exists():
            return pages_candidate
    return (source.parent / target).resolve()


HREF_RE = re.compile(r"""(?:href|src)=["']([^"']+)["']""")


def test_llms_and_docs_links_resolve_inside_the_repo():
    sources = [ROOT / "llms.txt", ROOT / "docs" / "llms.txt"]
    sources.extend(sorted((ROOT / "docs").glob("*.md")))
    sources.extend(sorted((ROOT / "docs").glob("*.html")))
    checked = 0
    for source in sources:
        text = source.read_text(encoding="utf-8")
        targets = LINK_RE.findall(text) + HREF_RE.findall(text)
        for target in targets:
            if target.startswith("#") or target.startswith("mailto:"):
                continue
            assert target.startswith("https://") or target.startswith("http://"), (
                f"{source.name} has a relative link: {target}"
            )
            resolved = _resolve(target, source)
            if resolved is None:
                continue
            checked += 1
            assert resolved.exists(), f"{source.name} -> {target}"
    assert checked > 50


def test_public_version_markers_agree():
    version = _project_version()
    assert f'version: {version}' in (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    for name in ("machine_readable.json", "docs/machine_readable.json"):
        data = json.loads((ROOT / name).read_text(encoding="utf-8"))
        assert data["laboratory_version"] == version
    for name in ("llms.txt", "docs/llms.txt"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert f"Current public laboratory version: {version}." in text
        counts = re.findall(r"public pytest collection count: (\d+) collected tests", text)
        assert len(counts) == 1
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert f"Verification Laboratory v{version}" in html
    assert f'"version": "{version}"' in html
    assert "v3.100–v4.101" not in html
    catalog = json.loads((ROOT / "equations_111_catalog.json").read_text(encoding="utf-8"))
    assert catalog["laboratory_version"] == "2.300"
    assert catalog["catalog_version"] == "2.300"
    assert catalog["laboratory_version"] != version


def test_generated_reference_bundle_matches_generator():
    subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_reference_bundle.py")],
        cwd=ROOT,
        check=True,
        timeout=30,
    )
    bundle = json.loads((ROOT / "reference_bundle.json").read_text(encoding="utf-8"))
    assert bundle["physical_law_proven"] is False
    assert bundle["independent_reproduction"] is False
    assert bundle["peer_reviewed"] is False
    assert bundle["physical_validity"] == "NOT_VERIFIED"
    assert bundle["sources"]["interactive_homepage_canonical"] is False
    assert len(bundle["equations"]) == 111
    page = (ROOT / "docs" / "equations_111.md").read_text(encoding="utf-8")
    for index in range(1, 112):
        assert f'id="eq{index}"' in page
    assert (ROOT / "reference_bundle.json").read_bytes() == (
        ROOT / "docs" / "reference_bundle.json"
    ).read_bytes()


def test_eq8_module_value_is_near_one_with_explicit_tolerance():
    value = SakagamiEquationsBridge(num_points=1000).eq8_holonomic_recirculation_integral()
    assert math.isclose(value, 1.0, rel_tol=1e-6, abs_tol=1e-6)


def test_entry_pages_include_core_eight_and_not_verified():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    catalog = json.loads((ROOT / "equations_111_catalog.json").read_text(encoding="utf-8"))
    for item in catalog["equations"][:8]:
        assert item["name_ja"] in readme
        assert item["name_en"] in readme
        assert item["id"] in html
        assert item["name_ja"] in html
    assert "NOT_VERIFIED" in readme
    assert "NOT_VERIFIED" in html
    warp = (ROOT / "実際問題ワープに足りないアレコレ").read_text(encoding="utf-8")
    assert "NOT_VERIFIED" in warp.splitlines()[3]
