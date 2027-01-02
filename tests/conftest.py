"""Session fixtures for the v4.105 verification matrix.

The C99 kernel is compiled once per pytest session. Catalog evaluations and
high-precision bridge caches are likewise reused so that parametrized cases
stay substantive without repeating expensive setup.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from precision_and_interval_audit import GCC_FLAGS, KERNEL_SOURCE, gcc_available
from sakagami_equations_111 import _EvalContext, evaluate_equation, list_equations


ROOT = Path(__file__).resolve().parents[1]
CATALOG_NUM_POINTS = 400
REGIME_LAMBDAS = (0.0, 1.0e-12, 1.0e-9, 1.0e-6, 1.0e-4, 1.0e-2)


@pytest.fixture(scope="session")
def catalog_eval_bundle():
    """Evaluate eq1..eq111 once on a shared grid and keep a second pass."""
    context = _EvalContext(num_points=CATALOG_NUM_POINTS)
    first = {}
    second = {}
    for record in list_equations():
        eq_id = record["id"]
        first[eq_id] = evaluate_equation(eq_id, context=context)
        second[eq_id] = evaluate_equation(eq_id, context=context)
    return {
        "num_points": CATALOG_NUM_POINTS,
        "first": first,
        "second": second,
        "records": {record["id"]: record for record in list_equations()},
    }


@pytest.fixture(scope="session")
def compiled_c_kernel():
    """Compile kernels/sakagami_kernel.c once for the whole session."""
    if not gcc_available() or not KERNEL_SOURCE.is_file():
        pytest.skip("gcc and kernels/sakagami_kernel.c are required for C parity")
    tmpdir = tempfile.mkdtemp(prefix="sakagami-kernel-")
    binary = Path(tmpdir) / "sakagami_kernel"
    completed = subprocess.run(
        ["gcc", *GCC_FLAGS, str(KERNEL_SOURCE), "-lm", "-o", str(binary)],
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise RuntimeError(completed.stderr or completed.stdout or "C99 kernel compile failed")
    yield str(binary)
    shutil.rmtree(tmpdir, ignore_errors=True)


@pytest.fixture(scope="session")
def c_kernel_payloads(compiled_c_kernel):
    """Run the compiled kernel once per regime lambda."""
    payloads = {}
    for lam in REGIME_LAMBDAS:
        completed = subprocess.run(
            [compiled_c_kernel, "--verify", "--lambda", repr(lam)],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr or completed.stdout or "C kernel --verify failed")
        payloads[lam] = json.loads(completed.stdout)
    return payloads
