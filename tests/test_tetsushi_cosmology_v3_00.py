import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tetsushi_cosmology_v3_00 as cosmo  # noqa: E402
from sakagami_equations import SakagamiEquationsBridge  # noqa: E402


def _run(**kw):
    model = cosmo.TetsushiCosmologyV300(cosmo.CosmologyV300Governance(), num_points=kw.pop("num_points", 1000))
    return model, model.run_simulation(
        [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], None, None, 1.0e24, 1.0e7, kw.pop("ternary_phase", 0)
    )


class BridgeTests(unittest.TestCase):
    def test_hyp3_matches_eq3_exactly(self):
        model, _ = _run()
        ref = SakagamiEquationsBridge(num_points=1000).eq3_field_E_k(3)
        np.testing.assert_array_equal(model.phi_ternary(k=3, ternary_phase=0), ref)

    def test_ternary_phase_is_constant_offset(self):
        model, _ = _run()
        diff = model.phi_ternary(3, 1) - model.phi_ternary(3, 0)
        np.testing.assert_allclose(diff, cosmo.TERNARY_ETA_0, atol=1e-15)

    def test_eq8_circulation_rate_recorded(self):
        _, report = _run(num_points=10000)
        self.assertAlmostEqual(report["sakagami_bridge"]["eq8_circulation_rate"], 1.0, places=5)
        self.assertEqual(report["sakagami_bridge"]["eq3_vs_hyp3_max_abs_diff"], 0.0)


class ReportTests(unittest.TestCase):
    def test_digest_is_reproducible(self):
        _, a = _run()
        _, b = _run()
        self.assertEqual(cosmo.content_digest(a), cosmo.content_digest(b))

    def test_harmony_check_has_reason(self):
        audit = cosmo.CosmologyV300Governance(harmony=0.3).audit_safety()
        self.assertEqual(audit["status_code"], "HARMONY_CHECK")
        self.assertTrue(audit["trip_reasons"])

    def test_invalid_ternary_phase_rejected(self):
        model, _ = _run()
        with self.assertRaises(ValueError):
            model.phi_ternary(3, 2)

    def test_reference_has_si_units_and_explicit_inward_direction(self):
        _, report = _run()
        reference = report["physical_reference"]["newtonian_point_mass"]
        self.assertEqual(reference["coordinate_convention"], "outward_positive")
        self.assertAlmostEqual(reference["radial_acceleration_m_s2"], -0.66743)
        self.assertEqual(reference["mass_kg"], 1.0e24)
        self.assertEqual(reference["radius_m"], 1.0e7)
        self.assertIn("not an observational result", report["physical_reference"]["legacy_antimatter_metric"])

    def test_negative_mass_is_rejected(self):
        model, _ = _run()
        with self.assertRaises(ValueError):
            model.antimatter_repulsive_gravity(-1, 1)


if __name__ == "__main__":
    unittest.main()
