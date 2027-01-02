#!/usr/bin/env python3
"""Build the machine-readable reference bundle and equation Markdown.

Stdlib only. The catalog version stays the catalog's own version.
The laboratory version comes from pyproject.toml.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "equations_111_catalog.json"
PAGES = "https://tetsushisakagami-svg.github.io/sakagami-circulation-equations"
GITHUB = "https://github.com/tetsushisakagami-svg/sakagami-circulation-equations"
RAW = "https://raw.githubusercontent.com/tetsushisakagami-svg/sakagami-circulation-equations/main"
INTERACTIVE = "https://circulation-equations.apps.grok.bot"


def laboratory_version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'(?m)^version = "([^"]+)"', text)
    if not match:
        raise SystemExit("pyproject.toml has no project version")
    return match.group(1)


def load_catalog() -> dict:
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def equation_record(item: dict) -> dict:
    number = int(item["number"])
    core = number <= 8
    return {
        "id": item["id"],
        "number": number,
        "name_ja": item["name_ja"],
        "name_en": item["name_en"],
        "formula": item["formula"],
        "epistemic_label": item["epistemic_label"],
        "epistemic_label_en": item.get("epistemic_label_en"),
        "physical_validity": "NOT_VERIFIED",
        "status": "selected-input numerical check" if core else "hypothesis",
        "domain": item.get("family_en") or item.get("family"),
        "anchor": item["id"],
    }


def build_bundle() -> dict:
    catalog = load_catalog()
    equations = [equation_record(item) for item in catalog["equations"]]
    payload = {
        "laboratory_version": laboratory_version(),
        "catalog_version": catalog.get("catalog_version"),
        "catalog_laboratory_version": catalog.get("laboratory_version"),
        "catalog_version_note": (
            "equations_111_catalog.json keeps its own laboratory_version "
            f"{catalog.get('laboratory_version')}; that field is the catalog version, "
            "not the public laboratory version."
        ),
        "physical_law_proven": False,
        "independent_reproduction": False,
        "peer_reviewed": False,
        "physical_validity": "NOT_VERIFIED",
        "sources": {
            "repository": GITHUB,
            "canonical_pages": PAGES + "/",
            "interactive_homepage": INTERACTIVE + "/",
            "interactive_homepage_canonical": False,
            "interactive_homepage_indexing": "x-robots-tag: noindex is sent platform-wide by the host",
            "verification_bundle": PAGES + "/verification/equations_11111_verification.jsonl",
            "verification_manifest": PAGES + "/verification/manifest.json",
            "verification_notes": PAGES + "/verification.md",
            "equations_11111_spec": PAGES + "/equations_11111_spec.md",
            "catalog_11111_manifest": PAGES + "/equations_11111_manifest.json",
        },
        "equation_count": len(equations),
        "scope": "eq1-eq111 only",
        "scope_note": (
            "This reference bundle covers the 111-equation catalog only. "
            "The 11,111-equation verification rows are published separately."
        ),
        "equations": equations,
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    payload["sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return payload


def render_equations_markdown(bundle: dict) -> str:
    lines = [
        "# 阪上循環方程式群 111式カタログ / Equations eq1–eq111",
        "",
        "Verification Laboratory catalog description. The catalog's own version is `2.300`.",
        f"Public laboratory version: {bundle['laboratory_version']}.",
        "",
        "eq1–eq8 are selected-input numerical checks (`観測・数値検算対象`).",
        "eq9–eq111 are hypotheses (`仮説`). Physical validity is `NOT_VERIFIED`.",
        "Names are implementation labels, not established physical laws.",
        "",
        f"Catalog version field: `{bundle['catalog_laboratory_version']}`. "
        "That field is the catalog's own version, not the public laboratory version.",
        "",
    ]
    for item in bundle["equations"]:
        lines.extend(
            [
                f'<a id="{item["anchor"]}"></a>',
                f"## {item['id']}: {item['name_ja']} / {item['name_en']}",
                "",
                f"- Label: `{item['epistemic_label']}`",
                f"- Status: {item['status']}",
                f"- Domain: {item['domain']}",
                f"- Physical validity: `{item['physical_validity']}`",
                f"- Formula: `{item['formula']}`",
                "",
            ]
        )
    lines.extend(
        [
            "## Catalog notes",
            "",
            "同じ formula 文字列の組が 4 組あります。eq14 と eq42、eq31 と eq98、eq32 と eq97、eq77 と eq90 です。",
            "重複を除いた formula 文字列は 107 です。111 はカタログ項目数であり、互いに異なる式の個数ではありません。",
            "過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持します。",
            "第9〜111式を物理法則として提示しないでください。",
            "",
        ]
    )
    return "\n".join(lines)


def render_llms_equation_section(bundle: dict) -> str:
    lines = [
        "## Core equations",
        "",
        "eq1–eq8 are selected-input numerical checks. Physical validity is NOT_VERIFIED.",
        "eq9–eq111 are hypotheses (`仮説` / `HYPOTHESIS`) listed with stable anchors in the equation page.",
        "",
    ]
    for item in bundle["equations"][:8]:
        lines.append(
            f"- [{item['id']}]({PAGES}/equations_111.md#{item['anchor']}): "
            f"{item['name_ja']} / {item['name_en']}. `{item['formula']}`. "
            f"{item['epistemic_label']}. NOT_VERIFIED."
        )
    lines.append(
        f"- [eq1–eq111]({PAGES}/equations_111.md): all 111 catalog equations with one anchor per equation."
    )
    lines.append("")
    return "\n".join(lines)


def replace_generated_section(text: str, section: str) -> str:
    begin = "<!-- BEGIN GENERATED EQUATIONS -->"
    end = "<!-- END GENERATED EQUATIONS -->"
    block = f"{begin}\n{section}{end}\n"
    if begin in text and end in text:
        pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end) + r"\n?", re.S)
        return pattern.sub(lambda _match: block, text)
    marker = "## Key files\n"
    if marker not in text:
        raise SystemExit("llms.txt has no Key files section")
    return text.replace(marker, block + "\n" + marker, 1)


def write_outputs() -> None:
    bundle = build_bundle()
    encoded = json.dumps(bundle, ensure_ascii=False, indent=2) + "\n"
    (ROOT / "reference_bundle.json").write_text(encoded, encoding="utf-8")
    (ROOT / "docs" / "reference_bundle.json").write_text(encoded, encoding="utf-8")
    markdown = render_equations_markdown(bundle)
    (ROOT / "docs" / "equations_111.md").write_text(markdown, encoding="utf-8")
    section = render_llms_equation_section(bundle)
    for name in ("llms.txt", "docs/llms.txt"):
        path = ROOT / name
        path.write_text(replace_generated_section(path.read_text(encoding="utf-8"), section), encoding="utf-8")


if __name__ == "__main__":
    write_outputs()
