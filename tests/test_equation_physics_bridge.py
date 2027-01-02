"""Bridge metadata, dimensional checks, and correspondences for eq1-eq11111.

These tests check written formulas and selected inputs. They are not a
physical-validity metric. eq9-eq11111 remain hypotheses.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from equation_physics_bridge import (
    BRIDGE_VERSION,
    FAMILY_METADATA,
    MAIN_EQUATIONS,
    PACKAGE_VERSION,
    _family_formula,
    _family_value_at_alpha_zero,
    check_boundary,
    check_correspondence,
    check_dimensions,
    check_finiteness,
    compact_index,
    coverage_counts,
    equation_bridge_record,
    search_index,
    verify_bridge,
)
from sakagami_equations_111 import evaluate_equation as evaluate_equation_111
from sakagami_equations_11111 import EQUATION_COUNT, decode_lattice


ROOT = Path(__file__).resolve().parents[1]


def test_package_version_is_4_100():
    assert PACKAGE_VERSION == BRIDGE_VERSION == "4.106"


def test_main_catalog_has_111_complete_records():
    assert sorted(MAIN_EQUATIONS) == list(range(1, 112))
    required = (
        "symbols",
        "domains",
        "assumptions",
        "si_units",
        "correspondence",
        "falsifiability",
        "boundary_behavior",
        "physical_validity",
    )
    for number, record in MAIN_EQUATIONS.items():
        for field in required:
            assert record[field]
        assert record["physical_validity"] == "NOT_VERIFIED"
        assert record["output_dimensionless"] is True
        assert record["correspondence"]["forced"] is False
        assert record["metadata_kind"]["symbols_domains_units"] is True
        if number <= 8:
            assert record["epistemic_label"] == "観測・数値検算対象"
        else:
            assert record["epistemic_label"] == "仮説"


@pytest.mark.parametrize("number", list(range(1, 112)))
def test_each_main_equation_has_dimension_finiteness_and_boundary_checks(number):
    dim = check_dimensions(number)
    finite = check_finiteness(number)
    boundary = check_boundary(number)
    corr = check_correspondence(number)
    assert dim["ok"] is True
    assert finite["finite"] is True
    assert math.isfinite(finite["value"])
    assert boundary["ok"] is True
    assert corr["passed"] is True
    record = equation_bridge_record(number)
    if not record["correspondence"]["holds"]:
        assert record["correspondence"]["status"] == "NO_CORRESPONDENCE"
        assert "No correspondence" in record["correspondence"]["known_result"] or "no correspondence" in record["correspondence"]["known_result"].lower() or "No correspondence" in record["correspondence"]["known_result"]


def test_named_labels_without_correspondence_are_explicit():
    for number in (9, 10, 11, 63, 71, 73, 78, 80, 84):
        record = equation_bridge_record(number)
        if number == 10:
            # eq10 has a mathematical s=0 identity, not a Riemann-zeta correspondence.
            assert record["correspondence"]["holds"] is True
            assert "Riemann" in record["falsifiability"]["note"]
        else:
            assert record["correspondence"]["holds"] is False
            assert record["correspondence"]["status"] == "NO_CORRESPONDENCE"


def test_correction_records_inherit_family_metadata():
    for number in (112, 1111, 1112, 4112, 6112, 10112, 11111):
        record = equation_bridge_record(number)
        decoded = decode_lattice(number)
        family = FAMILY_METADATA[decoded["family"]]
        assert record["family"] == decoded["family"]
        assert record["base_equation"] == decoded["base_equation"]
        assert record["formula"]
        assert record["symbols"]
        assert record["si_units"]
        assert record["correspondence"]["holds"] is True
        assert record["epistemic_label"] == "仮説"
        assert record["physical_validity"] == "NOT_VERIFIED"
        assert family["output_dimensionless"] is True
        assert check_dimensions(number)["ok"] is True
        assert check_finiteness(number)["finite"] is True
        assert check_boundary(number)["ok"] is True
        assert check_correspondence(number)["passed"] is True


def test_all_11111_records_have_metadata_and_finite_defaults():
    coverage = coverage_counts()
    assert coverage["main_111"]["symbols_domains_units"] == 111
    assert coverage["all_11111"]["symbols_domains_units"] == 11111
    assert coverage["all_11111"]["falsifiability"] == 11111
    holds = 0
    none = 0
    for number in range(1, EQUATION_COUNT + 1):
        record = equation_bridge_record(number)
        assert record["symbols"]
        assert record["domains"]
        assert record["si_units"]
        assert record["falsifiability"]["kind"]
        assert record["physical_validity"] == "NOT_VERIFIED"
        if record["correspondence"]["holds"]:
            holds += 1
        else:
            none += 1
            assert record["correspondence"]["status"] == "NO_CORRESPONDENCE"
    assert holds == coverage["all_11111"]["correspondence_holds"]
    assert none == coverage["all_11111"]["no_correspondence"]
    assert holds + none == 11111


def test_search_finds_cassini_and_equation_numbers():
    hits = search_index("Cassini")
    ids = {row["id"] for row in hits}
    assert "eq13" in ids
    numbered = search_index("eq112")
    assert numbered[0]["id"] == "eq112"
    family = search_index("additive_mode")
    assert any(row["id"] == "additive_mode" for row in family)


def test_compact_index_does_not_dump_11111_rows():
    index = compact_index()
    assert index["full_row_dump"] is False
    assert len(index["main_equations"]) == 111
    assert len(index["correction_families"]) == 11
    assert all(family["epistemic_label"] == "仮説" for family in index["correction_families"])
    assert all(family["physical_validity"] == "NOT_VERIFIED" for family in index["correction_families"])
    assert index["physical_validity"] == "NOT_VERIFIED"
    dumped = json.dumps(index)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert "0.81649658" in dumped


def test_verify_bridge_report_is_ok():
    report = verify_bridge(num_points=500)
    assert report["ok"] is True
    assert report["finite_count"] == 11111
    assert report["physical_validity"] == "NOT_VERIFIED"
    assert report["physical_validity_established"] is False


def test_alpha_zero_evaluates_each_family_formula_and_recovers_the_base():
    representatives = (112, 1112, 2112, 3112, 4112, 5112, 6112, 7112, 8112, 9112, 10112)
    for number in representatives:
        decoded = decode_lattice(number)
        base = evaluate_equation_111(decoded["base_number"])
        recovered = _family_value_at_alpha_zero(decoded["family_index"], decoded["mode"], base)
        written = _family_formula(decoded["family_index"], decoded["mode"], base, 0.0)
        assert recovered == written
        assert math.isclose(recovered, base, rel_tol=1e-12, abs_tol=1e-12)
        assert check_boundary(number)["ok"] is True
        assert check_correspondence(number)["passed"] is True


def test_eq8_correspondence_rejects_a_negative_residual(monkeypatch):
    import equation_physics_bridge as bridge

    monkeypatch.setattr(bridge, "evaluate_equation_111", lambda _number, **_params: 1.0 - 2e-5)
    result = bridge.check_correspondence(8)
    assert result["passed"] is False
    assert result["observed"] < result["expected"]


def test_near_zero_correspondences_reject_a_wrong_sign(monkeypatch):
    import equation_physics_bridge as bridge

    for number in (14, 27, 50, 95):
        monkeypatch.setattr(
            bridge,
            "evaluate_equation_111",
            lambda _number, _n=number, **_params: -1.0e-6,
        )
        result = bridge.check_correspondence(number)
        assert result["passed"] is False, number
        monkeypatch.undo()


def test_broken_family_formula_fails_the_alpha_zero_check(monkeypatch):
    import equation_physics_bridge as bridge

    def broken(family_index, mode, base, amplitude, invariants=None):
        return base + 0.25

    monkeypatch.setattr(bridge, "_family_formula", broken)
    decoded = decode_lattice(112)
    base = evaluate_equation_111(decoded["base_number"])
    recovered = bridge._family_value_at_alpha_zero(decoded["family_index"], decoded["mode"], base)
    assert recovered != base
    assert bridge.check_boundary(112)["ok"] is False
    assert bridge.check_correspondence(112)["passed"] is False


def test_docs_and_index_exist_after_generation():
    md = (ROOT / "docs" / "equation_bridge_catalog.md").read_text(encoding="utf-8")
    html = (ROOT / "docs" / "equation_bridge_catalog.html").read_text(encoding="utf-8")
    index = json.loads((ROOT / "equations_bridge_index.json").read_text(encoding="utf-8"))
    assert "NO_CORRESPONDENCE" in md
    assert "NOT_VERIFIED" in md
    assert "0.81649658" in md
    assert "equation_bridge_catalog.html" in html or "Equation bridge catalog" in html
    assert "NOT_VERIFIED" in html
    assert index["full_row_dump"] is False
    assert len(index["main_equations"]) == 111
