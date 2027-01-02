import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import reference_check as rc  # noqa: E402


class ReferenceCheckTests(unittest.TestCase):
    def test_no_mismatch_and_log_written(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "ref.jsonl"
            s = rc.run_reference_check(log_file=log)
            self.assertEqual(s["mismatch"], 0)
            self.assertEqual(len(log.read_text(encoding="utf-8").splitlines()), len(rc.CHECKS))

    def test_unverified_is_not_counted_as_match(self):
        with tempfile.TemporaryDirectory() as d:
            s = rc.run_reference_check(log_file=Path(d) / "r.jsonl")
            self.assertGreaterEqual(s["unverified"], 1)
            self.assertEqual(s["match"] + s["unverified"] + s["mismatch"], len(rc.CHECKS))

    def test_eq3_reference_detects_incorrect_field(self):
        model = rc.SakagamiEquationsBridge(num_points=101)
        self.assertTrue(rc.check_eq3_analytic_field(model)["passed"])
        model.eq3_field_E_k = lambda k: np.zeros_like(model.theta)
        self.assertFalse(rc.check_eq3_analytic_field(model)["passed"])

    def test_eq3_reference_rejects_nonfinite_or_wrong_shape(self):
        model = rc.SakagamiEquationsBridge(num_points=101)
        for value in (np.full_like(model.theta, np.nan), np.zeros(2)):
            model.eq3_field_E_k = lambda k: value
            self.assertFalse(rc.check_eq3_analytic_field(model)["passed"])

    def test_odd_function_requires_true_not_truthy_values(self):
        # 2027-01-01 変異試験: True 以外の真値（2, -1, 1.001, NaN）を不合格にする。
        model = rc.SakagamiEquationsBridge(num_points=101)
        self.assertTrue(rc.check_odd_function(model)["passed"])
        for bad in (2, -1, 1.001, float("nan")):
            model.eq6_time_reversal_symmetry = lambda _v, value=bad: value
            self.assertFalse(
                rc.check_odd_function(model)["passed"],
                msg=f"check_odd_function accepted {bad!r} instead of True",
            )

    def test_eq8_and_eq7_reject_offset_sign_flip_and_nan(self):
        model = rc.SakagamiEquationsBridge(num_points=101)
        self.assertTrue(rc.check_eq8_by_construction(model)["passed"])
        self.assertTrue(rc.check_pythagorean_tensor(model)["passed"])
        original_eq8 = model.eq8_holonomic_recirculation_integral
        original_eq7 = model.eq7_tensor_T7_norm
        eq8_value = original_eq8()
        eq7_norms = original_eq7()
        mutations = (
            lambda value: value + 1,
            lambda value: value - 1,
            lambda value: value + 0.001,
            lambda value: float("nan"),
            lambda value: -value,
        )
        for mutate in mutations:
            model.eq8_holonomic_recirculation_integral = (
                lambda mutate=mutate: mutate(eq8_value)
            )
            self.assertFalse(rc.check_eq8_by_construction(model)["passed"])
            model.eq7_tensor_T7_norm = lambda mutate=mutate: mutate(eq7_norms)
            self.assertFalse(rc.check_pythagorean_tensor(model)["passed"])
        model.eq8_holonomic_recirculation_integral = original_eq8
        model.eq7_tensor_T7_norm = original_eq7


if __name__ == "__main__":
    unittest.main()
