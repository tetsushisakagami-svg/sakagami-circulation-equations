"""Hierarchy coverage for the 11,111-equation catalog.

Every equation must map to exactly one structural place. Counts must add
up. Hypothesis labels stay in place. This is catalog addressing, not a
physical-validity claim.
"""

from __future__ import annotations

import json
from pathlib import Path

from sakagami_equations_111 import FAMILY_INFO
from sakagami_equations_11111 import (
    BASE_EQUATION_COUNT,
    BASE_HYPOTHESIS_COUNT,
    CORE_EQUATION_COUNT,
    CORRECTION_EQUATION_COUNT,
    CORRECTION_FAMILIES,
    CORRECTION_START,
    EQUATION_COUNT,
    FAMILY_COUNT,
    HIERARCHY_INDEX_PATH,
    HYPOTHESIS_EQUATION_COUNT,
    HYPOTHESIS_LABEL,
    MODES_PER_FAMILY,
    PHYSICAL_VALIDITY,
    hierarchy_index,
    locate_equation,
)


ROOT = Path(__file__).resolve().parents[1]


def test_hierarchy_index_counts_and_labels():
    index = hierarchy_index()
    assert index["equation_count"] == 11111
    assert index["counts"]["core"] == 8
    assert index["counts"]["base_hypotheses"] == 103
    assert index["counts"]["correction_families"] == 11
    assert index["counts"]["modes_per_family"] == 1000
    assert index["counts"]["correction_hypotheses"] == 11000
    assert index["counts"]["total"] == 8 + 103 + 11 * 1000 == 11111
    assert index["full_row_dump"] is False
    assert index["layers"][0]["epistemic_label"] == "観測・数値検算対象"
    assert index["layers"][1]["epistemic_label"] == HYPOTHESIS_LABEL
    assert index["layers"][2]["epistemic_label"] == HYPOTHESIS_LABEL
    assert index["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    family_counts = [row["count"] for row in index["layers"][0]["families"]]
    family_counts += [row["count"] for row in index["layers"][1]["families"]]
    family_counts += [row["count"] for row in index["layers"][2]["families"]]
    assert sum(family_counts) == 11111
    assert [row["id"] for row in index["layers"][1]["families"]] == [
        key for key in FAMILY_INFO if key != "core"
    ]
    assert [row["id"] for row in index["layers"][2]["families"]] == [
        family["id"] for family in CORRECTION_FAMILIES
    ]


def test_every_equation_maps_to_exactly_one_place():
    seen_paths: set[str] = set()
    layer_counts = {"core": 0, "base_hypothesis": 0, "correction_hypothesis": 0}
    family_counts: dict[str, int] = {}
    for number in range(1, EQUATION_COUNT + 1):
        place = locate_equation(number)
        assert place["number"] == number
        assert place["id"] == f"eq{number}"
        assert place["path"] not in seen_paths
        seen_paths.add(place["path"])
        layer_counts[place["layer"]] += 1
        family_counts[place["family"]] = family_counts.get(place["family"], 0) + 1
        start, end = place["family_range"]
        assert start <= number <= end
        layer_start, layer_end = place["layer_range"]
        assert layer_start <= number <= layer_end
        assert place["physical_validity"] == "NOT_VERIFIED"
        if number <= CORE_EQUATION_COUNT:
            assert place["layer"] == "core"
            assert place["epistemic_label"] == "観測・数値検算対象"
            assert place["mode"] is None
        elif number <= BASE_EQUATION_COUNT:
            assert place["layer"] == "base_hypothesis"
            assert place["epistemic_label"] == HYPOTHESIS_LABEL
            family = FAMILY_INFO[place["family"]]
            assert family["range"][0] <= number <= family["range"][1]
        else:
            offset = number - CORRECTION_START
            assert place["layer"] == "correction_hypothesis"
            assert place["epistemic_label"] == HYPOTHESIS_LABEL
            assert place["family_index"] == offset // MODES_PER_FAMILY
            assert place["mode"] == offset % MODES_PER_FAMILY
            assert place["family"] == CORRECTION_FAMILIES[place["family_index"]]["id"]
            assert 0 <= place["mode"] < MODES_PER_FAMILY
    assert len(seen_paths) == EQUATION_COUNT
    assert layer_counts == {
        "core": CORE_EQUATION_COUNT,
        "base_hypothesis": BASE_HYPOTHESIS_COUNT,
        "correction_hypothesis": CORRECTION_EQUATION_COUNT,
    }
    assert family_counts["core"] == 8
    assert sum(family_counts[family["id"]] for family in CORRECTION_FAMILIES) == 11000
    assert FAMILY_COUNT * MODES_PER_FAMILY == CORRECTION_EQUATION_COUNT
    assert HYPOTHESIS_EQUATION_COUNT == 11103


def test_committed_hierarchy_index_matches_generated_code():
    on_disk = json.loads(HIERARCHY_INDEX_PATH.read_text(encoding="utf-8"))
    live = hierarchy_index()
    assert on_disk == live
    text = (ROOT / "docs" / "equations_11111_hierarchy.md").read_text(encoding="utf-8")
    assert "11111 = 8 core + 103 base hypotheses + 11 correction families × 1000 modes" in text
    assert "仮説" in text
    assert "NOT_VERIFIED" in text
    assert "0.81649658" in text
    assert "RESOLVED_INPUT_ERROR" in text
    html = (ROOT / "docs" / "equations_11111_hierarchy.html").read_text(encoding="utf-8")
    assert "11111" in html
    assert "NOT_VERIFIED" in html
    assert "仮説" in html
