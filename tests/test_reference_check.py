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


if __name__ == "__main__":
    unittest.main()
