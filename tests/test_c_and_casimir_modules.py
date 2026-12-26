import subprocess
import sys
from pathlib import Path

import pytest

from sakagami_repulsive_gradient_casimir_simulator import (
    RepulsiveGradientCasimirModel,
    SIMULATOR_VERSION,
)


ROOT = Path(__file__).resolve().parents[1]


def test_casimir_density_is_negative_and_versioned():
    assert SIMULATOR_VERSION == "1.001"
    density = RepulsiveGradientCasimirModel(plate_separation_m=1.0e-8).compute_gradient_density()
    assert density < 0


@pytest.mark.skipif(sys.platform != "linux", reason="gcc compile check is Linux CI")
def test_warp_note_compiles_and_runs(tmp_path):
    source = ROOT / "実際問題ワープに足りないアレコレ"
    binary = tmp_path / "warp_check"
    subprocess.run(
        ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
         "-x", "c", str(source), "-lm", "-o", str(binary)],
        check=True,
    )
    result = subprocess.run([str(binary)], check=True, capture_output=True, text=True)
    assert "v1.006" in result.stdout
    assert "物理的に肯定するものではなく" in result.stdout
