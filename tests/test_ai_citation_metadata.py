"""Lock citation surfaces used by crawlers and retrieval tools."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PAGES = "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations"
GITHUB = "https://github.com/tetsushisakagami-svg/sakagami-circulation-equations"
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(
    r"(?:\+\d[\d\s().-]{7,}\d)|(?:\b0\d{1,4}-\d{1,4}-\d{3,4}\b)"
)


def _json_ld_objects(html: str) -> list[dict]:
    blocks = re.findall(
        r'<script type="application/ld\+json">\s*(.*?)\s*</script>',
        html,
        flags=re.S,
    )
    assert blocks
    parsed = [json.loads(block) for block in blocks]
    objects: list[dict] = []
    for item in parsed:
        if isinstance(item, dict) and "@graph" in item:
            objects.extend(item["@graph"])
        elif isinstance(item, dict):
            objects.append(item)
        else:
            raise AssertionError("JSON-LD root must be an object")
    return objects


def _resolve_llms_target(target: str) -> Path | None:
    target = target.split("#", 1)[0]
    if target.startswith(PAGES + "/"):
        rel = target[len(PAGES) + 1 :]
        return ROOT / "docs" / rel
    if target.rstrip("/") == PAGES:
        return ROOT / "docs" / "index.html"
    blob_prefix = GITHUB + "/blob/main/"
    if target.startswith(blob_prefix):
        return ROOT / target[len(blob_prefix) :]
    raw_prefix = "https://raw.githubusercontent.com/tetsushisakagami-svg/sakagami-circulation-equations/main/"
    if target.startswith(raw_prefix):
        return ROOT / target[len(raw_prefix) :]
    if target.startswith("https://") or target.startswith("http://"):
        allowed = {
            GITHUB,
            GITHUB + "/",
            PAGES,
            PAGES + "/",
            "https://circulation-equations.apps.grok.bot",
            "https://circulation-equations.apps.grok.bot/",
            "https://github.com/tetsushisakagami-svg",
        }
        assert target in allowed, target
        return None
    return ROOT / target


def test_index_json_ld_parses_and_states_honest_limits():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    objects = _json_ld_objects(html)
    types = {item.get("@type") for item in objects}
    assert "SoftwareSourceCode" in types
    software = next(item for item in objects if item.get("@type") == "SoftwareSourceCode")
    assert software["name"]
    assert software["author"]["name"] == "Tetsushi Sakagami"
    assert software["codeRepository"] == GITHUB
    assert software["version"] == "4.106"
    assert "MIT" in software["license"]
    assert "NOT_VERIFIED" in software["description"]
    assert "unverified" in software["description"]
    dataset = next(item for item in objects if item.get("@type") == "Dataset")
    assert dataset["version"] == "4.106"
    assert dataset["creator"]["name"] == "Tetsushi Sakagami"
    assert "NOT_VERIFIED" in dataset["description"]
    dumped = json.dumps(objects, ensure_ascii=False)
    assert "ALL_GREEN" not in dumped
    assert "physical_validity_established" not in dumped


def test_citation_cff_has_required_keys_and_no_contact_fields():
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    for key in (
        "cff-version:",
        "title:",
        "message:",
        "type:",
        "authors:",
        "family-names:",
        "given-names:",
        "repository-code:",
        "license:",
        "version:",
    ):
        assert key in text
    assert "Sakagami" in text
    assert "Tetsushi" in text
    assert "MIT" in text
    assert "version: 4.106" in text
    assert GITHUB in text
    assert "email:" not in text
    assert "orcid:" not in text


def test_llms_links_resolve_to_repo_files_or_known_public_urls():
    for name in ("llms.txt", "docs/llms.txt", "llms-full.txt", "docs/llms-full.txt"):
        text = (ROOT / name).read_text(encoding="utf-8")
        links = LINK_RE.findall(text)
        if name.endswith("llms.txt"):
            assert links
        for _label, target in links:
            resolved = _resolve_llms_target(target)
            if resolved is not None:
                assert resolved.exists(), f"{name} -> {target}"
        for raw in re.findall(r"https://[^\s)]+", text):
            url = raw.rstrip(".,;")
            parsed = urlparse(url)
            assert parsed.scheme == "https"
            if parsed.netloc == "tetsushisakagami-svg.github.io":
                resolved = _resolve_llms_target(url)
                if resolved is not None:
                    assert resolved.exists(), f"{name} -> {url}"


def test_both_llms_copies_link_mutation_record_in_neighbour_style():
    root = (ROOT / "llms.txt").read_text(encoding="utf-8")
    docs = (ROOT / "docs" / "llms.txt").read_text(encoding="utf-8")
    assert root == docs
    link = (
        "[docs/mutation_testing_2027-01-01.md]"
        "(https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/mutation_testing_2027-01-01.md)"
    )
    assert link in root
    assert (ROOT / "docs" / "mutation_testing_2027-01-01.md").exists()
    assert "Current public laboratory version: 4.106." in root
    assert "NOT_VERIFIED" in root
    assert "観測" in root and "推論" in root and "仮説" in root and "比喩" in root


def test_citation_surfaces_have_no_personal_data_patterns():
    files = [
        ROOT / "CITATION.cff",
        ROOT / "llms.txt",
        ROOT / "docs" / "llms.txt",
        ROOT / "llms-full.txt",
        ROOT / "docs" / "llms-full.txt",
        ROOT / "machine_readable.json",
        ROOT / "docs" / "machine_readable.json",
        ROOT / "docs" / "index.html",
        ROOT / "docs" / "robots.txt",
        ROOT / "docs" / "sitemap.xml",
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert EMAIL_RE.findall(text) == [], path
        assert PHONE_RE.findall(text) == [], path
        lowered = text.lower()
        assert "mailto:" not in lowered
        assert "tel:" not in lowered


def test_robots_and_sitemap_allow_public_docs_and_current_version():
    robots = (ROOT / "docs" / "robots.txt").read_text(encoding="utf-8")
    sitemap = (ROOT / "docs" / "sitemap.xml").read_text(encoding="utf-8")
    assert "Allow: /" in robots
    assert "Disallow:" not in robots
    assert "Sitemap: https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/sitemap.xml" in robots
    assert "Verification Laboratory v4.106" in sitemap
    assert "2027-01-02" in sitemap
    assert "mutation_testing_2027-01-01.html" in sitemap
    assert "llms-full.txt" in sitemap
    data = json.loads((ROOT / "machine_readable.json").read_text(encoding="utf-8"))
    assert data["laboratory_version"] == "4.106"
    assert data["license"] == "MIT"
    assert data["verification"]["physical_validity_established"] is False
    assert data["verification"]["epistemic_labels"] == ["観測", "推論", "仮説", "比喩"]
    assert data["entrypoints"]["llms_txt"] == "llms.txt"
    assert data["entrypoints"]["citation_cff"] == "CITATION.cff"
    assert (ROOT / "docs" / "machine_readable.json").read_text(encoding="utf-8") == (
        ROOT / "machine_readable.json"
    ).read_text(encoding="utf-8")
