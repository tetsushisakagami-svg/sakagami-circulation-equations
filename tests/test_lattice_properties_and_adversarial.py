"""Lattice bijection, adversarial guards, and public epistemic regressions."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from earth_1l_special_bridge import (
    BRIDGE_IDS,
    C_LIGHT,
    em_coulomb_field_bridged,
    evaluate_bridge,
    gr_schwarzschild_redshift_bridged,
    quantum_min_momentum_bridged,
    sr_doppler_bridged,
    sr_lorentz_gamma_bridged,
    sr_velocity_addition_bridged,
    thermo_clausius_entropy_bridged,
)
from sakagami_equations_11_pow_111 import (
    TOTAL_MODES,
    evaluate_lattice_mode,
    index_to_base11_str,
    index_to_mode_tuple,
    mode_tuple_to_index,
)
from tetsushi_conjecture_detector import (
    LATTICE_4X_CARDINALITY,
    LATTICE_TAXONOMY_ROLE,
    MATHEMATICAL_PROOF_STATUS,
    NAMED_CLASS_NAMES,
    PHYSICAL_VALIDITY,
    assign_lattice_4x_by_global_index,
    assign_lattice_4x_conjecture,
    lattice_4x_compose_global_index,
    lattice_4x_decompose_global_index,
)


ROOT = Path(__file__).resolve().parents[1]
LATTICE_CLASSES = (
    ("TetsushiSakagami", 2, NAMED_CLASS_NAMES[2]),
    ("Valcuria System", 0, NAMED_CLASS_NAMES[0]),
    ("エイレナチア評議会", 1, NAMED_CLASS_NAMES[1]),
    ("ネガティブエイレナチア双翼", 3, NAMED_CLASS_NAMES[3]),
)
MODE_BOUNDARIES = (0, 1, 10, 11, 11**10, 11**55, TOTAL_MODES - 1)
CLASS_SAMPLE_INDICES = MODE_BOUNDARIES + (LATTICE_4X_CARDINALITY - 1,)
PUBLIC_ARTIFACTS = (
    "README.md",
    "MATH_SPEC.md",
    "llms.txt",
    "machine_readable.json",
    "docs/index.html",
)
FORBIDDEN_AFFIRMATIVE_CLAIMS = (
    "physical_validity_established\": true",
    "physical_validity_established: true",
    "hpc_fugaku_executed\": true",
    "peer_reviewed\": true",
    "independent_replication\": true",
)
NONFINITE_VALUES = (float("nan"), float("inf"), float("-inf"))


def _sample_assignment(class_idx: int, sample_index: int) -> dict:
    if sample_index == LATTICE_4X_CARDINALITY - 1:
        payload = assign_lattice_4x_by_global_index(sample_index)
        mode_index, base_class_idx = lattice_4x_decompose_global_index(sample_index)
        assert payload["global_index"] == sample_index
        assert mode_index == TOTAL_MODES - 1
        assert base_class_idx == 3
        return payload
    return assign_lattice_4x_conjecture(sample_index, class_idx)


@pytest.mark.parametrize("class_label, class_idx, class_name", LATTICE_CLASSES)
@pytest.mark.parametrize("sample_index", CLASS_SAMPLE_INDICES)
def test_lattice_4x_bijective_roundtrip_without_enumeration(class_label, class_idx, class_name, sample_index):
    if sample_index < TOTAL_MODES:
        digits = index_to_mode_tuple(sample_index)
        assert len(digits) == 111
        assert all(0 <= digit <= 10 for digit in digits)
        assert mode_tuple_to_index(digits) == sample_index
        encoded = index_to_base11_str(sample_index)
        assert len(encoded) == 111
        global_index = lattice_4x_compose_global_index(sample_index, class_idx)
        recovered_mode, recovered_class = lattice_4x_decompose_global_index(global_index)
        assert recovered_mode == sample_index
        assert recovered_class == class_idx
        payload = assign_lattice_4x_conjecture(sample_index, class_idx)
        assert payload["mode_index"] == sample_index
        assert payload["base_class_idx"] == class_idx
        assert payload["base_class_name"] == class_name
        assert payload["global_index"] == global_index
    else:
        payload = assign_lattice_4x_by_global_index(sample_index)
        mode_index, base_class_idx = lattice_4x_decompose_global_index(sample_index)
        assert lattice_4x_compose_global_index(mode_index, base_class_idx) == sample_index
        assert payload["global_index"] == sample_index
        digits = index_to_mode_tuple(mode_index)
        assert mode_tuple_to_index(digits) == mode_index
    assert class_label
    assert payload["base11_id"]
    assert payload["exhaustive_materialization"] is False


@pytest.mark.parametrize("class_label, class_idx, class_name", LATTICE_CLASSES)
@pytest.mark.parametrize("sample_index", CLASS_SAMPLE_INDICES)
def test_lattice_4x_sampled_nodes_keep_hypothesis_guardrails(class_label, class_idx, class_name, sample_index):
    payload = _sample_assignment(class_idx, sample_index)
    assert payload["epistemic_label"] == "仮説"
    assert payload["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert payload["mathematical_proof_status"] == MATHEMATICAL_PROOF_STATUS == "UNPROVEN_THOUGHT_EXPERIMENT"
    assert payload["taxonomy_role"] == LATTICE_TAXONOMY_ROLE == "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING"
    assert payload["materialization_mode"] == "LAZY_SYMBOLIC_BIGINT_BIJECTION"
    assert payload["exhaustive_materialization"] is False
    assert payload["physical_validity_established"] is False
    assert payload["independent_replication"] is False
    assert payload["peer_reviewed"] is False
    if sample_index < TOTAL_MODES:
        assert payload["base_class_name"] == class_name
        lattice_row = evaluate_lattice_mode(sample_index, {"num_points": 32})
        assert lattice_row["epistemic_label"] == "仮説"
        assert lattice_row["physical_validity"] == "NOT_VERIFIED"
        assert lattice_row["finite"] is True
        assert math.isfinite(lattice_row["value"])
        assert abs(lattice_row["residual"]) <= lattice_row["residual_abs_bound"]
    dumped = json.dumps(payload, ensure_ascii=False)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert class_label


@pytest.mark.parametrize(
    "bad_mode",
    (-1, TOTAL_MODES, TOTAL_MODES + 1, 11**111),
)
def test_lattice_mode_out_of_range_indices_are_rejected(bad_mode):
    with pytest.raises(ValueError):
        index_to_mode_tuple(bad_mode)
    with pytest.raises(ValueError):
        evaluate_lattice_mode(bad_mode)
    with pytest.raises(ValueError):
        assign_lattice_4x_conjecture(bad_mode, 0)


@pytest.mark.parametrize(
    "bad_global",
    (-1, LATTICE_4X_CARDINALITY, LATTICE_4X_CARDINALITY + 1, 4 * 11**111),
)
def test_lattice_4x_out_of_range_global_indices_are_rejected(bad_global):
    with pytest.raises(ValueError):
        lattice_4x_decompose_global_index(bad_global)
    with pytest.raises(ValueError):
        assign_lattice_4x_by_global_index(bad_global)


@pytest.mark.parametrize("bad_class", (-1, 4, 5, 11))
def test_lattice_4x_invalid_base_class_is_rejected(bad_class):
    with pytest.raises(ValueError):
        assign_lattice_4x_conjecture(0, bad_class)
    with pytest.raises(ValueError):
        lattice_4x_compose_global_index(0, bad_class)


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
@pytest.mark.parametrize("bad", NONFINITE_VALUES)
def test_nonfinite_lambda_is_rejected(bridge_id, bad):
    with pytest.raises(ValueError):
        evaluate_bridge(bridge_id, lambda_coupling=bad)


@pytest.mark.parametrize("bridge_id", BRIDGE_IDS)
def test_negative_lambda_is_rejected(bridge_id):
    with pytest.raises(ValueError):
        evaluate_bridge(bridge_id, lambda_coupling=-1.0e-12)


@pytest.mark.parametrize("speed", (C_LIGHT, -C_LIGHT, 1.01 * C_LIGHT, -1.01 * C_LIGHT))
def test_superluminal_or_lightlike_standard_lorentz_chart_is_guarded(speed):
    if abs(speed) > C_LIGHT:
        with pytest.raises(ValueError):
            sr_lorentz_gamma_bridged(speed, C_LIGHT, 0.0)
        with pytest.raises(ValueError):
            sr_velocity_addition_bridged(speed, 0.1 * C_LIGHT, C_LIGHT, 1.0e-3)
        with pytest.raises(ValueError):
            sr_doppler_bridged(speed / C_LIGHT, 0.0)
    else:
        # |v| = c is the closed-chart endpoint: λ = 0 returns a non-finite
        # standard value rather than a silent finite substitute.
        gamma = sr_lorentz_gamma_bridged(speed, C_LIGHT, 0.0)
        assert not math.isfinite(gamma)


@pytest.mark.parametrize("bad", NONFINITE_VALUES)
def test_nonfinite_physical_inputs_are_rejected(bad):
    with pytest.raises(ValueError):
        sr_lorentz_gamma_bridged(bad, C_LIGHT, 0.0)
    with pytest.raises(ValueError):
        sr_doppler_bridged(bad, 0.0)
    with pytest.raises(ValueError):
        thermo_clausius_entropy_bridged(1.0, bad, 0.0)
    with pytest.raises(ValueError):
        quantum_min_momentum_bridged(bad, lambda_coupling=0.0)
    with pytest.raises(ValueError):
        em_coulomb_field_bridged(1.0e-9, bad, lambda_coupling=0.0)
    with pytest.raises(ValueError):
        gr_schwarzschild_redshift_bridged(bad, 5.972e24, C_LIGHT, 0.0)


def test_disallowed_negative_mass_temperature_and_coupling_are_rejected():
    with pytest.raises(ValueError):
        thermo_clausius_entropy_bridged(1.0, -0.01, 0.0)
    with pytest.raises(ValueError):
        gr_schwarzschild_redshift_bridged(10_000.0, -5.972e24, C_LIGHT, 0.0)
    with pytest.raises(ValueError):
        quantum_min_momentum_bridged(-1.0e-12, lambda_coupling=0.0)
    with pytest.raises(ValueError):
        em_coulomb_field_bridged(1.0e-9, -0.05, lambda_coupling=0.0)
    with pytest.raises(ValueError):
        sr_lorentz_gamma_bridged(0.1 * C_LIGHT, C_LIGHT, -0.1)
    with pytest.raises(ValueError):
        evaluate_bridge("sr_energy_momentum", inputs={"p": 0.0, "m": -1.0, "c": C_LIGHT})


@pytest.mark.parametrize("artifact", PUBLIC_ARTIFACTS)
def test_public_artifacts_keep_epistemic_guardrails(artifact):
    text = (ROOT / artifact).read_text(encoding="utf-8")
    assert "NOT_VERIFIED" in text or "未検証" in text
    assert "仮説" in text
    assert "0.81649658" in text
    assert "RESOLVED_INPUT_ERROR" in text
    assert "c_bias" in text or "1/(6" in text
    lowered = text.lower()
    assert "unconfirmed" in lowered or "未確認" in text
    for marker in FORBIDDEN_AFFIRMATIVE_CLAIMS:
        assert marker not in text
    if "ALL_GREEN" in text:
        assert "not live measurements" in text.lower() or "表示しません" in text or "固定表示は廃止" in text
    if "111%" in text:
        assert "not live measurements" in text.lower() or "指標ではありません" in text
    assert "11**111" in text or "11^111" in text or "11^{111}" in text or "11\\^111" in text
    if artifact == "machine_readable.json":
        payload = json.loads(text)
        assert payload["verification"]["physical_validity_established"] is False
        assert payload["verification"]["independent_replication"] is False
        assert payload["verification"]["peer_reviewed"] is False
        assert payload["verification"]["hpc_fugaku_executed"] is False
        assert payload["history"][0]["status"] == "RESOLVED_INPUT_ERROR"
        assert payload["constants"]["c_bias_origin"].endswith("unconfirmed")
