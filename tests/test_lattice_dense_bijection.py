"""Lazy 4 x 11^111 bijection samples spanning 1 to 117 decimal digits."""

from __future__ import annotations

import hashlib

import pytest

from sakagami_equations_11_pow_111 import (
    TOTAL_MODES,
    index_to_base11_str,
    index_to_mode_tuple,
    mode_tuple_to_index,
)
from tetsushi_conjecture_detector import (
    LATTICE_4X_CARDINALITY,
    LATTICE_TAXONOMY_ROLE,
    MATHEMATICAL_PROOF_STATUS,
    NAMED_CLASS_NAMES,
    PHYSICAL_VALIDITY,
    assign_lattice_4x_by_global_index,
    assign_lattice_4x_conjecture,
    lattice_4x_compose_global_index,
    lattice_4x_decompose_global_index,
)


CLASS_INDEXES = (0, 1, 2, 3)
SAMPLE_COUNT = 250


def generate_lattice_sample_indices(count: int = SAMPLE_COUNT) -> tuple[int, ...]:
    cardinality = LATTICE_4X_CARDINALITY
    indices: list[int] = []
    seen: set[int] = set()

    def _add(value: int) -> None:
        if 0 <= value < cardinality and value not in seen:
            indices.append(value)
            seen.add(value)

    _add(0)
    _add(1)
    _add(cardinality - 1)
    for digits in range(1, 118):
        candidate = 10 ** (digits - 1)
        if candidate >= cardinality:
            candidate = cardinality - 1
        _add(candidate)
        _add(min(cardinality - 1, candidate + digits))
    power = 1
    for _ in range(0, 112):
        _add(power if power < cardinality else cardinality - 1)
        if power < TOTAL_MODES:
            _add(min(TOTAL_MODES - 1, power))
        power *= 11
        if len(indices) >= count:
            break
    nonce = 0
    while len(indices) < count:
        digest = hashlib.sha256(f"lattice-dense-{nonce}".encode("utf-8")).hexdigest()
        _add(int(digest, 16) % cardinality)
        nonce += 1
        if nonce > 10_000:
            raise RuntimeError("failed to generate unique lattice sample indices")
    return tuple(indices[:count])


SAMPLE_INDICES = generate_lattice_sample_indices()


@pytest.mark.parametrize("class_idx", CLASS_INDEXES)
@pytest.mark.parametrize("sample_index", SAMPLE_INDICES)
def test_lattice_dense_encode_decode_bijection_and_hypothesis_labels(class_idx, sample_index):
    mode_index, decoded_class = lattice_4x_decompose_global_index(sample_index)
    recomposed = lattice_4x_compose_global_index(mode_index, decoded_class)
    assert recomposed == sample_index
    assert 0 <= mode_index < TOTAL_MODES
    assert decoded_class in CLASS_INDEXES

    digits = index_to_mode_tuple(mode_index)
    assert len(digits) == 111
    assert all(0 <= digit <= 10 for digit in digits)
    assert mode_tuple_to_index(digits) == mode_index
    encoded = index_to_base11_str(mode_index)
    assert len(encoded) == 111
    recovered_digits = index_to_mode_tuple(mode_index)
    assert mode_tuple_to_index(recovered_digits) == mode_index

    class_global = lattice_4x_compose_global_index(mode_index, class_idx)
    recovered_mode, recovered_class = lattice_4x_decompose_global_index(class_global)
    assert recovered_mode == mode_index
    assert recovered_class == class_idx

    payload = assign_lattice_4x_conjecture(mode_index, class_idx)
    by_global = assign_lattice_4x_by_global_index(class_global)
    assert payload["mode_index"] == mode_index
    assert payload["base_class_idx"] == class_idx
    assert payload["base_class_name"] == NAMED_CLASS_NAMES[class_idx]
    assert payload["global_index"] == class_global
    assert by_global["global_index"] == class_global
    assert payload["epistemic_label"] == "仮説"
    assert by_global["epistemic_label"] == "仮説"
    assert payload["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert payload["mathematical_proof_status"] == MATHEMATICAL_PROOF_STATUS
    assert payload["mathematical_proof_status"] == "UNPROVEN_THOUGHT_EXPERIMENT"
    assert payload["taxonomy_role"] == LATTICE_TAXONOMY_ROLE
    assert payload["materialization_mode"] == "LAZY_SYMBOLIC_BIGINT_BIJECTION"
    assert payload["exhaustive_materialization"] is False
    assert payload["physical_validity_established"] is False
    assert payload["independent_replication"] is False
    assert payload["peer_reviewed"] is False
    digit_length = len(str(sample_index))
    assert 1 <= digit_length <= 117
    dumped = str(payload)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
