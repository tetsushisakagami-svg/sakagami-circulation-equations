import numpy as np
import pytest

from sakagami_equations import PHYSICAL_FLOOR
from sakagami_equations_extension import SakagamiExtendedBridge


@pytest.fixture(scope="module")
def m():
    return SakagamiExtendedBridge(num_points=2000)


def test_inherits_eq8_converges(m):
    assert m.eq8_holonomic_recirculation_integral() == pytest.approx(1.0, abs=1e-3)


def test_eq9_deterministic_and_positive(m):
    a = m.eq9_dirac_information_coupling("x")
    assert a == m.eq9_dirac_information_coupling("x") and a > 0
    assert a != m.eq9_dirac_information_coupling("y")


def test_eq10_antisymmetric_input_gives_small_residual(m):
    assert m.eq10_riemann_meaning_shift(0.0) == pytest.approx(PHYSICAL_FLOOR)
    assert m.eq10_riemann_meaning_shift(-0.5) == m.eq10_riemann_meaning_shift(0.5)
    with pytest.raises(ValueError):
        m.eq10_riemann_meaning_shift(float("nan"))


def test_eq11_center_boundary_outside(m):
    assert m.eq11_tokoyo_111m_resonance_field(0.0) == pytest.approx(1.111 * m.phi)
    assert m.eq11_tokoyo_111m_resonance_field(111.0) == pytest.approx(1.111)
    assert m.eq11_tokoyo_111m_resonance_field(200.0) < PHYSICAL_FLOOR
    with pytest.raises(ValueError):
        m.eq11_tokoyo_111m_resonance_field(-1.0)


def test_eq12_correction_bounded_and_rate_near_one(m):
    corr = m.eq12_correction_term()
    assert 0.0 < corr <= PHYSICAL_FLOOR
    base = m.eq8_holonomic_recirculation_integral()
    assert m.eq12_holonomic_soul_unanimity_convergence() == pytest.approx(base - corr)
    assert np.isclose(m.eq12_holonomic_soul_unanimity_convergence(), 1.0, atol=1e-3)
