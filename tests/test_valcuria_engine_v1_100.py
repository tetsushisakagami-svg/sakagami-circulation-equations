import numpy as np
import pytest

mp = pytest.importorskip("mpmath")

import valcuria_engine_v1_100 as ve

ZEROS = ["14.134725141734693790", "21.022039638771554993", "25.010857580145688763"]


def _run(tmp_path, name, extra=()):
    out = tmp_path / name
    argv = ["--t-min", "10", "--t-max", "30", "--n-points", "60", "--dps", "20",
            "--monte-carlo-runs", "5", "--steps", "6", "--time-budget", "120",
            "--output", str(out), *extra]
    assert ve.main(argv) == 0
    import json
    return json.loads(out.read_text(encoding="utf-8"))


def test_scan_finds_known_riemann_zeros(tmp_path):
    rep = _run(tmp_path, "a.json")
    found = [mp.mpf(r["t"]) for r in rep["roots"]]
    for z in ZEROS:
        assert min(abs(f - mp.mpf(z)) for f in found) < 1e-8


def test_report_is_labeled_not_a_proof(tmp_path):
    rep = _run(tmp_path, "a.json")
    assert "NOT_A_PROOF" in rep["classification"]
    assert any("Riemann Hypothesis" in s for s in rep["epistemic_assessment"]["unverified_or_open"])
    assert "not verifiable" in rep["validation"]["target_horizon"]


def test_content_digest_reproducible(tmp_path):
    a = _run(tmp_path, "a.json")
    b = _run(tmp_path, "b.json")
    assert ve.content_digest(a) == ve.content_digest(b)


def test_right_hand_orthogonality_and_tetra_geometry():
    eng = ve.PolyhedralAxisEngine()
    st = eng.compute_right_hand_and_fleming([1, 2, 3], [-2, 0.5, 4])
    assert st.time_orthogonal_to_l_and_g and st.fleming_orthogonal_to_i_and_b
    v = eng.tetrahedron_vertices(np.zeros(3), 2.0)
    edges = {round(float(np.linalg.norm(v[i] - v[j])), 9) for i in range(4) for j in range(i + 1, 4)}
    assert len(edges) == 1
    assert np.allclose(v.mean(axis=0), 0)


def test_bad_inputs_rejected(tmp_path):
    assert ve.main(["--t-min", "5", "--t-max", "1", "--output", str(tmp_path / "x.json")]) == 1
    assert ve.main(["--target-index", "0", "--output", str(tmp_path / "x.json")]) == 1


def test_target_index_mode(tmp_path):
    out = tmp_path / "t.json"
    assert ve.main(["--target-index", "1000", "--output", str(out)]) == 0
    h, _ = ve.ZetaExplorer.estimate_height_and_spacing(1000)
    assert 1400 < float(h) < 1500  # 実際の第1000零点は約1419.4
