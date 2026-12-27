import numpy as np
import pytest

from sakagami_equations import CORE_VERSION, SakagamiEquationsBridge


def test_core_version():
    assert CORE_VERSION == "2.300"


@pytest.mark.parametrize("n, expected", [(0, 1), (1, -1), (2, 1), (5, -1), (6, 1)])
def test_eq4_computes_integer_matrix_determinant(n, expected):
    model = SakagamiEquationsBridge(num_points=101)
    assert model.eq4_sakagami_matrix_det(n) == expected
    assert model.eq4_sakagami_matrix_det(n) == (-1) ** n


@pytest.mark.parametrize("bad", [-1, 1.5, True, "5"])
def test_eq4_rejects_invalid_n(bad):
    model = SakagamiEquationsBridge(num_points=101)
    with pytest.raises(ValueError):
        model.eq4_sakagami_matrix_det(bad)


@pytest.mark.parametrize("bad", [0, 1, 2, 1.5, True])
def test_core_rejects_invalid_grid(bad):
    with pytest.raises(ValueError):
        SakagamiEquationsBridge(num_points=bad)


def test_eq8_still_near_one_on_selected_grid():
    value = SakagamiEquationsBridge(num_points=2000).eq8_holonomic_recirculation_integral()
    assert value == pytest.approx(1.0, abs=1e-6)
    assert np.isfinite(value)
