import json
import math
from pathlib import Path

import pytest

from sakagami_equations import CORE_VERSION, SakagamiEquationsBridge
from sakagami_equations_extension import SakagamiExtendedBridge
from sakagami_equations_111 import (
    CATALOG_PATH,
    CORE_LABEL,
    EQUATION_COUNT,
    HYPOTHESIS_LABEL,
    LABORATORY_VERSION,
    PHYSICAL_VALIDITY,
    evaluate_all,
    evaluate_equation,
    export_catalog,
    family_breakdown,
    get_equation,
    list_equations,
)
import sakagami_equations_extension as extension


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FIELDS = (
    "id",
    "number",
    "name_ja",
    "name_en",
    "family",
    "category",
    "formula",
    "epistemic_label",
    "physical_validity",
)


def test_catalog_has_exactly_111_unique_equations():
    records = list_equations()
    assert EQUATION_COUNT == 111
    assert len(records) == 111
    assert [record["id"] for record in records] == [f"eq{i}" for i in range(1, 112)]
    assert [record["number"] for record in records] == list(range(1, 112))
    assert len({record["id"] for record in records}) == 111
    for record in records:
        for field in REQUIRED_FIELDS:
            assert record[field] not in (None, "")
        assert record["physical_validity"] == PHYSICAL_VALIDITY
        assert "\\" in record["formula"] or record["formula"]


def test_hypothesis_labels_and_core_distinction():
    for record in list_equations():
        if record["number"] <= 8:
            assert record["epistemic_label"] == CORE_LABEL
            assert record["epistemic_label"] != HYPOTHESIS_LABEL
        else:
            assert record["epistemic_label"] == HYPOTHESIS_LABEL
            assert record["epistemic_label_en"] == "HYPOTHESIS"
        assert record["physical_validity"] == "NOT_VERIFIED"


def test_family_breakdown_sums_to_111():
    counts = family_breakdown()
    assert sum(counts.values()) == 111
    assert counts["core"] == 8
    assert counts["existing_supplement"] == 4
    assert counts["composite_hypothesis"] == 3
    for family in (
        "fibonacci_golden",
        "harmonic_trig",
        "matrix_spectral",
        "bias_normalization",
        "damping_fatigue",
        "coupled_modes",
        "grid_refinement",
        "conservation_gap",
    ):
        assert counts[family] == 12


def test_all_equations_evaluate_to_finite_deterministic_values():
    first = evaluate_all(num_points=500)
    second = evaluate_all(num_points=500)
    assert first["equation_count"] == 111
    assert first["finite_count"] == 111
    assert first["hypothesis_count"] == 103
    assert first["physical_validity"] == "NOT_VERIFIED"
    assert first["physical_validity_established"] is False
    assert first["laboratory_version"] == LABORATORY_VERSION == "2.300"
    dumped = json.dumps(first)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    for left, right in zip(first["results"], second["results"]):
        assert left["id"] == right["id"]
        assert left["value"] == right["value"]
        assert math.isfinite(left["value"])
        assert left["finite"] is True


def test_core_and_legacy_extension_values_are_preserved():
    core = SakagamiEquationsBridge(num_points=2000)
    extended = SakagamiExtendedBridge(num_points=2000)
    assert evaluate_equation("eq1", num_points=2000) == core.eq1_quantum_zero()
    assert evaluate_equation("eq2", num_points=2000) == core.eq2_lagrangian_perturbation(math.pi / 4)
    assert evaluate_equation("eq4", num_points=2000) == float(core.eq4_sakagami_matrix_det(5))
    assert evaluate_equation("eq8", num_points=2000) == core.eq8_holonomic_recirculation_integral()
    assert evaluate_equation("eq9", num_points=2000) == extended.eq9_dirac_information_coupling()
    assert evaluate_equation("eq10", num_points=2000) == extended.eq10_riemann_meaning_shift(-0.5)
    assert evaluate_equation("eq11", num_points=2000) == extended.eq11_tokoyo_111m_resonance_field(50.0)
    assert evaluate_equation("eq12", num_points=2000) == extended.eq12_holonomic_soul_unanimity_convergence()
    assert CORE_VERSION == "2.300"


def test_extension_module_reexports_catalog_apis():
    assert extension.EQUATION_COUNT == 111
    assert extension.list_equations()[0]["id"] == "eq1"
    assert math.isfinite(extension.evaluate_equation("eq14"))


@pytest.mark.parametrize(
    "eq_id, kwargs",
    [
        ("eq2", {"theta_val": float("nan")}),
        ("eq2", {"epsilon": float("inf")}),
        ("eq6", {"val": float("nan")}),
        ("eq10", {"sentiment_val": float("nan")}),
        ("eq10", {"sentiment_val": float("inf")}),
        ("eq11", {"radius_m": float("nan")}),
        ("eq11", {"radius_m": -1.0}),
        ("eq4", {"n": -1}),
        ("eq13", {"n": 0}),
        ("eq53", {"scale": 0.0}),
        ("eq57", {"delta": -1.0}),
        ("eq61", {"fatigue": 1.5}),
        ("eq61", {"fatigue": float("nan")}),
        ("eq9", {"input_text": ""}),
        ("eq2", {"unknown": 1.0}),
    ],
)
def test_invalid_inputs_are_rejected(eq_id, kwargs):
    with pytest.raises(ValueError):
        evaluate_equation(eq_id, num_points=200, **kwargs)


@pytest.mark.parametrize("bad", ["eq0", "eq112", "nope", True, 0, 112])
def test_unknown_equation_ids_are_rejected(bad):
    with pytest.raises(ValueError):
        get_equation(bad)
    with pytest.raises(ValueError):
        evaluate_equation(bad)


def test_machine_readable_catalog_matches_python_export():
    on_disk = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    exported = export_catalog()
    assert on_disk["equation_count"] == 111
    assert on_disk["laboratory_version"] == "2.300"
    assert on_disk["physical_validity"] == "NOT_VERIFIED"
    assert on_disk["physical_validity_established"] is False
    assert on_disk["equations"] == exported["equations"]
    assert on_disk["history"][0]["value"] == 0.81649658
    assert on_disk["history"][0]["status"] == "RESOLVED_INPUT_ERROR"
    homepage_fields = {"id", "name_ja", "name_en", "formula", "epistemic_label", "family"}
    for record in on_disk["equations"]:
        assert homepage_fields <= set(record)


def test_docs_keep_hypothesis_and_history_language():
    combined = "\n".join(
        (ROOT / name).read_text(encoding="utf-8")
        for name in ("README.md", "llms.txt", "VERSIONS.md", "docs/equations_111.md")
    )
    assert "仮説" in combined
    assert "111" in combined
    assert "0.81649658" in combined
    assert "RESOLVED_INPUT_ERROR" in combined
    assert "2.300" in combined
