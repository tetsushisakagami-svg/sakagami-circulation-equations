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


def _llms_link_targets(text: str) -> list[str]:
    return LINK_RE.findall(text)


def _repo_file_for_llms_target(target: str) -> Path | None:
    target = target.split("#", 1)[0]
    pages = "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/"
    if target.startswith(pages):
        relative = target[len(pages) :]
        if relative in ("", "."):
            return ROOT / "docs" / "index.html"
        return ROOT / "docs" / relative
    if target.startswith("https://") or target.startswith("http://"):
        return None
    if target.startswith("/"):
        return None
    return ROOT / target


def test_every_llms_relative_link_and_pages_url_exists_in_the_repo():
    text = (ROOT / "llms.txt").read_text(encoding="utf-8")
    checked = 0
    for target in _llms_link_targets(text):
        path = _repo_file_for_llms_target(target)
        if path is None:
            continue
        checked += 1
        assert path.exists(), target
    assert checked > 20
    mapped = _repo_file_for_llms_target(
        "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/verification.md"
    )
    assert mapped == ROOT / "docs" / "verification.md"
    assert mapped.exists()
    broken = _repo_file_for_llms_target("docs/verification-missing.md")
    assert broken is not None
    assert broken.exists() is False
    # A Pages URL whose file is absent must fail the same existence check.
    missing_pages = _repo_file_for_llms_target(
        "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/verification-missing.md"
    )
    assert missing_pages is not None
    assert missing_pages.exists() is False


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


def test_pages_copies_of_root_citation_files_are_identical():
    pairs = (
        ("equations_11111_manifest.json", "docs/equations_11111_manifest.json"),
        ("equations_11111_hierarchy.json", "docs/equations_11111_hierarchy.json"),
        ("equations_bridge_index.json", "docs/equations_bridge_index.json"),
        ("equations_111_catalog.json", "docs/equations_111_catalog.json"),
        ("CITATION.cff", "docs/CITATION.cff"),
        ("equations_11_pow_111_manifest.json", "docs/equations_11_pow_111_manifest.json"),
    )
    for source, copy in pairs:
        assert (ROOT / source).read_bytes() == (ROOT / copy).read_bytes()


def test_llms_pages_urls_exist_under_docs():
    text = (ROOT / "llms.txt").read_text(encoding="utf-8")
    pages = "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/"
    found = 0
    for target in LINK_RE.findall(text):
        if not target.startswith(pages):
            continue
        relative = target[len(pages) :].split("#", 1)[0]
        if relative in ("", "."):
            path = ROOT / "docs" / "index.html"
        else:
            path = ROOT / "docs" / relative
        assert path.exists(), target
        found += 1
    assert found > 20
    assert "Post-merge link check" in text
    assert "equations_11111_spec.md#additive_mode" in text
    spec = (ROOT / "docs" / "equations_11111_spec.md").read_text(encoding="utf-8")
    for family in (
        "additive_mode",
        "multiplicative_damped",
        "golden_blend",
        "bias_sensitivity",
        "harmonic_mode",
        "eq8_residual",
        "phase_rotation",
        "fibonacci_scale",
        "core_mix",
        "grid_decay",
        "composite_clip",
    ):
        assert f"### {family}" in spec
        assert "expression:" in spec
    jsonl = (ROOT / "verification" / "equations_11111_verification.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(jsonl[0])["id"] == "eq1"
    assert json.loads(jsonl[111])["id"] == "eq112"
    assert json.loads(jsonl[1233])["id"] == "eq1234"
    assert json.loads(jsonl[11110])["id"] == "eq11111"


def test_family_expressions_are_sympy_parsable():
    import sympy

    spec = (ROOT / "docs" / "equations_11111_spec.md").read_text(encoding="utf-8")
    expressions = re.findall(r"- expression: `([^`]+)`", spec)
    assert len(expressions) == 11
    symbols = sympy.symbols("b amplitude phase c_bias t phi eq8 core_mean eq1 eq7 sqrt3 PHYSICAL_FLOOR")
    locals_map = {str(symbol): symbol for symbol in symbols}
    locals_map.update({"sin": sympy.sin, "cos": sympy.cos, "tanh": sympy.tanh, "exp": sympy.exp})
    for expression in expressions:
        parsed = sympy.parse_expr(expression, local_dict=locals_map)
        assert parsed is not None
        recovered = parsed.subs({symbols[1]: 0})
        assert sympy.simplify(recovered - symbols[0]) == 0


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
