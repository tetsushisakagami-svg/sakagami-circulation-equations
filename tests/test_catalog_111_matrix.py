"""Parametrized structural, epistemic, and numerical checks for eq1..eq111."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from sakagami_equations import SakagamiEquationsBridge
from sakagami_equations_111 import (
    CATALOG_PATH,
    CORE_LABEL,
    EQUATION_COUNT,
    FAMILY_INFO,
    HYPOTHESIS_LABEL,
    PHYSICAL_VALIDITY,
    evaluate_equation,
    get_equation,
)


ROOT = Path(__file__).resolve().parents[1]
EQ_IDS = tuple(f"eq{number}" for number in range(1, EQUATION_COUNT + 1))
REQUIRED_FIELDS = (
    "id",
    "number",
    "name_ja",
    "name_en",
    "family",
    "family_ja",
    "family_en",
    "category",
    "formula",
    "epistemic_label",
    "epistemic_label_en",
    "physical_validity",
    "parameters",
    "source",
)
FORBIDDEN_CLAIM_MARKERS = (
    "ALL_GREEN",
    "111%",
    "physically verified law",
    "proof of the Riemann",
    "PROVEN_PHYSICAL",
)
IDENTITY_TARGETS = {
    "eq6": 1.0,
    "eq7": math.sqrt(3.0),
    "eq8": 1.0,
    "eq13": 0.0,
    "eq14": 0.0,
    "eq15": 0.0,
    "eq18": 0.0,
    "eq19": 0.0,
    "eq22": 0.0,
    "eq23": 0.0,
    "eq24": 0.0,
    "eq47": 0.0,
    "eq48": 0.0,
    "eq49": 1.0 / (6.0 * math.sqrt(3.0)),
    "eq50": 0.0,
    "eq51": 1.0,
    "eq52": 0.0,
    "eq54": 0.0,
    "eq55": 1.0,
    "eq56": 1.0 / 6.0,
    "eq58": 0.0,
    "eq59": 1.0 / (6.0 * math.sqrt(3.0)),
}
IDENTITY_ATOL = {
    "eq8": 1.0e-9,
    "eq51": 1.0e-9,
    "eq17": 1.0e-7,
}


def _catalog_json_records() -> dict[str, dict]:
    payload = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    return {record["id"]: record for record in payload["equations"]}


CATALOG_JSON = _catalog_json_records()


@pytest.mark.parametrize("eq_id", EQ_IDS)
def test_catalog_schema_completeness_for_each_equation(eq_id):
    record = get_equation(eq_id)
    disk = CATALOG_JSON[eq_id]
    number = record["number"]
    assert record["id"] == eq_id == f"eq{number}"
    assert 1 <= number <= EQUATION_COUNT
    for field in REQUIRED_FIELDS:
        assert field in record
        assert record[field] not in (None, "")
        assert disk[field] == record[field]
    assert isinstance(record["formula"], str) and record["formula"].strip()
    assert isinstance(record["name_ja"], str) and record["name_ja"].strip()
    assert isinstance(record["name_en"], str) and record["name_en"].strip()
    assert isinstance(record["family_ja"], str) and record["family_ja"].strip()
    assert isinstance(record["family_en"], str) and record["family_en"].strip()
    assert record["family"] in FAMILY_INFO
    family = FAMILY_INFO[record["family"]]
    low, high = family["range"]
    assert low <= number <= high
    assert record["family_ja"] == family["name_ja"]
    assert record["family_en"] == family["name_en"]
    assert record["category"] == record["family"]
    assert isinstance(record["parameters"], list)
    source = ROOT / record["source"]
    assert source.is_file()
    dumped = json.dumps(record, ensure_ascii=False)
    for marker in FORBIDDEN_CLAIM_MARKERS:
        assert marker not in dumped


@pytest.mark.parametrize("eq_id", EQ_IDS)
def test_catalog_epistemic_labeling_for_each_equation(eq_id):
    record = get_equation(eq_id)
    disk = CATALOG_JSON[eq_id]
    number = record["number"]
    assert record["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert disk["physical_validity"] == "NOT_VERIFIED"
    if number <= 8:
        assert record["epistemic_label"] == CORE_LABEL == "観測・数値検算対象"
        assert record["epistemic_label_en"] == "SELECTED_INPUT_NUMERICAL_CHECK"
        assert record["epistemic_label"] != HYPOTHESIS_LABEL
        assert record["source"] == "sakagami_equations.py"
    else:
        assert record["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
        assert record["epistemic_label_en"] == "HYPOTHESIS"
        assert record["source"] in {
            "sakagami_equations_extension.py",
            "sakagami_equations_111.py",
        }
    combined = " ".join(
        str(record[field])
        for field in ("name_ja", "name_en", "formula", "epistemic_label", "family_en")
    )
    lowered = combined.lower()
    assert "physically verified" not in lowered
    assert "peer-reviewed law" not in lowered
    assert "proof of rh" not in lowered
    assert "ALL_GREEN" not in combined
    assert "111%" not in combined


@pytest.mark.parametrize("eq_id", EQ_IDS)
def test_catalog_numerical_evaluation_invariants_for_each_equation(eq_id, catalog_eval_bundle):
    record = catalog_eval_bundle["records"][eq_id]
    first = catalog_eval_bundle["first"][eq_id]
    second = catalog_eval_bundle["second"][eq_id]
    live = evaluate_equation(eq_id, num_points=catalog_eval_bundle["num_points"])
    assert math.isfinite(first)
    assert math.isfinite(second)
    assert math.isfinite(live)
    assert first == second
    assert first == live
    if eq_id in IDENTITY_TARGETS:
        target = IDENTITY_TARGETS[eq_id]
        atol = IDENTITY_ATOL.get(eq_id, 1.0e-12)
        assert abs(first - target) <= atol
    if eq_id == "eq1":
        assert first >= 1.0e-9
    if eq_id == "eq4":
        expected = float(SakagamiEquationsBridge(num_points=catalog_eval_bundle["num_points"]).eq4_sakagami_matrix_det(5))
        assert first == expected
        assert abs(first) == 1.0
    if eq_id == "eq16":
        phi = (1.0 + math.sqrt(5.0)) / 2.0
        assert abs(first - phi ** (-6)) <= 1.0e-12
    if eq_id == "eq20":
        phi = (1.0 + math.sqrt(5.0)) / 2.0
        expected = sum(phi ** (-k) for k in range(1, 7))
        assert abs(first - expected) <= 1.0e-12
    if record["family"] == "conservation_gap":
        assert abs(first) <= 1.0e-6
    dumped = json.dumps({"id": eq_id, "value": first, "label": record["epistemic_label"]})
    assert "NaN" not in dumped
    assert "Infinity" not in dumped
    assert record["physical_validity"] == "NOT_VERIFIED"
