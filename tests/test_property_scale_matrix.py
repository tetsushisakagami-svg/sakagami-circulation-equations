"""Parametrized property-scale checks for matrix, orbit, fatigue, and hashes."""

from __future__ import annotations

import math

import pytest

from property_scale_harness import (
    FATIGUE_REST_THRESHOLD,
    SYMMETRY_ATOL,
    VALID_LABELS,
    TestCaseSeed,
    evaluate_bounded_circulation_orbit,
    evaluate_fatigue_safety_guard,
    evaluate_hash_integrity,
    evaluate_sakagami_matrix_symmetry,
    generate_large_scale_seeds,
    sakagami_matrix_entry,
)


SEEDS = generate_large_scale_seeds(3000, base_seed=21555)


@pytest.mark.parametrize("seed", SEEDS, ids=lambda seed: seed.key())
def test_property_scale_matrix_orbit_fatigue_and_hash(seed: TestCaseSeed):
    matrix = evaluate_sakagami_matrix_symmetry(seed)
    orbit = evaluate_bounded_circulation_orbit(seed)
    fatigue = evaluate_fatigue_safety_guard(seed)
    hashed = evaluate_hash_integrity(seed)

    assert matrix["ok"] is True
    assert matrix["symmetric"] is True
    assert matrix["bounded"] is True
    assert matrix["max_asymmetry"] <= SYMMETRY_ATOL
    assert math.isfinite(matrix["max_abs_entry"])
    assert matrix["max_abs_entry"] <= matrix["entry_bound"]
    assert matrix["computed_entries"] >= 8

    i = seed.seed % seed.dim
    j = (seed.seed // 7) % seed.dim
    sij = sakagami_matrix_entry(i, j, seed)
    sji = sakagami_matrix_entry(j, i, seed)
    assert math.isfinite(sij) and math.isfinite(sji)
    assert abs(sij - sji) <= SYMMETRY_ATOL

    assert orbit["ok"] is True
    assert orbit["finite"] is True
    assert orbit["bounded"] is True
    assert orbit["energy_nonincreasing"] is True
    assert orbit["max_abs"] < orbit["bound"]
    assert math.isfinite(orbit["final_x"])
    assert orbit["final_energy"] <= orbit["initial_energy"] + 1.0e-12

    assert fatigue["ok"] is True
    assert seed.label in VALID_LABELS
    assert fatigue["label"] == seed.label
    if seed.fatigue >= FATIGUE_REST_THRESHOLD:
        assert fatigue["state"] == "REST_GUARD_ACTIVE"
        assert fatigue["rest_guard_active"] is True
        assert fatigue["rest_margin"] >= 0.0
    else:
        assert fatigue["state"] == "ACTIVE_VERIFICATION"
        assert fatigue["rest_guard_active"] is False
        assert fatigue["rest_margin"] < 0.0
    assert 0.0 < fatigue["damping_factor"] <= 1.0
    assert 0.0 < fatigue["residual_capacity"] <= 1.0

    assert hashed["ok"] is True
    assert hashed["key"] == seed.key() == hashed["recomputed"]
    assert len(seed.key()) == 16
