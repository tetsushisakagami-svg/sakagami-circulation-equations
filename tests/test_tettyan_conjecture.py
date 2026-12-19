import hashlib
import json
import math
from pathlib import Path
import runpy
import subprocess
import sys

import pytest


ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "てっちゃん予想").is_file())
SCRIPT = ROOT / "てっちゃん予想"


def test_cli_output_and_digest():
    result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    digest = data.pop("sha256")
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert digest == hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    assert data["total_count"] == 5
    assert [node["conjecture_id"] for node in data["conjectures"]] == [
        "TC-CIRC-01", "TC-CIRC-02", "TC-CIRC-03", "TC-CIRC-04", "TC-UNK-01"
    ]
    assert all(len(node["sample_trajectory"]) == 9 for node in data["conjectures"])
    assert data["conjectures"][-1]["is_unknown_slot"]


def test_unknown_assignment_is_deterministic_and_callback_is_executed():
    namespace = runpy.run_path(str(SCRIPT))
    run_detection = namespace["run_detection"]
    item = [("custom", "title", lambda t, x: x + t, 0.0)]
    first = run_detection(item)
    second = run_detection(item)
    assert first == second
    node = first["conjectures"][-1]
    assert node["conjecture_id"] == "custom"
    assert node["sample_trajectory"] == [0, 1, 3, 6, 10, 15, 21, 28, 36]


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_non_finite_inputs_are_rejected(value):
    namespace = runpy.run_path(str(SCRIPT))
    runner = namespace["_BoundedRunner"]()
    with pytest.raises(ValueError, match="Initial value must be finite"):
        runner.run(lambda t, x: x, value)
    with pytest.raises(ValueError, match="step 1"):
        runner.run(lambda t, x: value, 0)
    with pytest.raises(ValueError, match="Affinity score must be finite"):
        namespace["UnknownConjectureNamingAssigner"]().assign("id", "title", lambda t, x: x, affinity_score=value)


def test_max_steps_is_capped():
    runner = runpy.run_path(str(SCRIPT))["_BoundedRunner"]()
    trajectory = runner.run(lambda t, x: x + 1, 0, max_steps=10001)
    assert len(trajectory) == 10001
    assert trajectory[-1] == 10000
