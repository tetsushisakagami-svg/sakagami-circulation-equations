import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from sakagami_equations import PHYSICAL_FLOOR
from sakagami_equations_extension import SakagamiExtendedBridge
from sakagami_equations_v3_01 import GovernanceState, SakagamiEquationsV301


@pytest.mark.parametrize("points", [101, 1111, 10000])
def test_v301_reuses_existing_equations(points):
    model = SakagamiEquationsV301(points)
    original = SakagamiExtendedBridge(points)
    result = model.run_all()
    assert result["eq1"] == original.eq1_quantum_zero() == PHYSICAL_FLOOR
    assert result["eq2"] == original.eq2_lagrangian_perturbation(np.pi / 4)
    np.testing.assert_array_equal(model.eq3_field_E_k(3), original.eq3_field_E_k(3))
    assert result["eq4"] == original.eq4_sakagami_matrix_det(5)
    assert result["eq5"] == original.eq5_phase_stability_div()
    assert result["eq6"] == original.eq6_time_reversal_symmetry(np.pi / 3)
    np.testing.assert_array_equal(model.eq7_tensor_T7_norm(), original.eq7_tensor_T7_norm())
    assert result["eq8"] == original.eq8_holonomic_recirculation_integral()
    assert result["eq9"] == original.eq9_dirac_information_coupling("Kindrithia_OSeirunessa_2026")
    assert result["eq10"] == original.eq10_riemann_meaning_shift(-0.777)
    assert result["eq11"] == original.eq11_tokoyo_111m_resonance_field(11.1)
    assert result["eq12"] == original.eq12_holonomic_soul_unanimity_convergence()
    assert result["diagnostics"]["eq11_at_111m"] == pytest.approx(1.111)
    assert result["diagnostics"]["eq11_just_above_111m"] == pytest.approx(PHYSICAL_FLOOR)
    assert result["diagnostics"]["eq12_correction"] == original.eq12_correction_term()
    assert set(result["labels"]) == {f"eq{i}" for i in range(1, 13)}


@pytest.mark.parametrize("fatigue, status", [(0.2, "ALL_GREEN"), (0.6, "CAUTION"), (0.8, "REST_REQUIRED")])
def test_governance_fatigue_status(fatigue, status):
    report = SakagamiEquationsV301(fatigue=fatigue).run_all()["governance"]
    assert report["status"] == status
    assert report["safety_trip"] == (fatigue >= 0.8)


@pytest.mark.parametrize("field", ["transparency", "reversibility", "harmony", "minority_protection"])
def test_safety_trip_never_reports_all_green(field):
    model = SakagamiEquationsV301()
    setattr(model.gov, field, 0.2)
    report = model.run_all()["governance"]
    assert report["safety_trip"]
    assert report["status"] == "SAFETY_GUARD_ACTIVE"
    assert report["safety_reasons"]


@pytest.mark.parametrize("value", [-0.1, 1.1, float("nan"), float("inf"), True])
def test_invalid_governance_input_rejected(value):
    with pytest.raises(ValueError):
        GovernanceState(fatigue=value)


def test_safety_inputs_and_mutations_are_validated():
    state = GovernanceState()
    for args in [(False, 1.0, 0.0), (True, 1.0, 0.5)]:
        assert state.safety_trip(*args)[0]
    with pytest.raises(ValueError):
        state.safety_trip(True, float("nan"), 0.0)
    with pytest.raises(ValueError):
        state.safety_trip(True, 1.0, -0.1)
    state.fatigue = float("nan")
    with pytest.raises(ValueError):
        state.status


@pytest.mark.parametrize("points", [0, 2, 1.5, True])
def test_invalid_grid_rejected(points):
    with pytest.raises(ValueError):
        SakagamiEquationsV301(points)


def test_cli_json_and_invalid_input():
    script = Path(__file__).resolve().parents[1] / "sakagami_equations_v3_01.py"
    result = subprocess.run(
        [sys.executable, str(script), "--points", "111", "--json"], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["meta"]["version"] == "3.01-TetsushiWeb"
    bad = subprocess.run(
        [sys.executable, str(script), "--fatigue", "nan", "--json"], capture_output=True, text=True
    )
    assert bad.returncode != 0
    assert "ERROR" in bad.stderr
