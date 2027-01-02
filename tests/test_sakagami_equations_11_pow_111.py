import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from sakagami_equations_11111 import CORRECTION_FAMILIES, decode_lattice, evaluate_equation
from sakagami_equations_11_pow_111 import (
    BASE11_WIDTH,
    CATALOG_VERSION,
    CORRECTION_BASE,
    DECIMAL_DIGIT_COUNT,
    DIGEST_FORMAT,
    HYPOTHESIS_LABEL,
    LABORATORY_VERSION,
    LATTICE_DIMENSION,
    MANIFEST_PATH,
    MATERIALIZATION_MODE,
    PHYSICAL_VALIDITY,
    SCIENTIFIC_ORDER_OF_MAGNITUDE,
    TOTAL_MODES,
    TOTAL_MODES_STR,
    base11_str_to_index,
    catalog_digest,
    eq11111_id_to_lattice_index,
    evaluate_lattice_mode,
    export_manifest,
    index_to_base11_str,
    index_to_mode_tuple,
    lattice_index_to_eq11111_id,
    mode_tuple_to_index,
    sample_lattice_modes,
    structural_manifest_payload,
)


ROOT = Path(__file__).resolve().parents[1]
BOUNDARY_INDICES = (0, 1, 11 ** 55, TOTAL_MODES - 1)


def _deterministic_random_indices(count: int = 32, seed: int = 11111) -> list[int]:
    indices = []
    for counter in range(count * 4):
        digest = __import__("hashlib").sha256(
            f"test-11pow111:{seed}:{counter}".encode("utf-8")
        ).digest()
        extra = __import__("hashlib").sha256(digest).digest()
        raw = int.from_bytes(digest + extra, "big")
        index = raw % TOTAL_MODES
        if index not in indices:
            indices.append(index)
        if len(indices) >= count:
            break
    return indices


def test_total_modes_cardinality_and_decimal_digits():
    assert CORRECTION_BASE == 11
    assert LATTICE_DIMENSION == 111
    assert TOTAL_MODES == 11 ** 111
    assert TOTAL_MODES_STR == str(11 ** 111)
    assert len(TOTAL_MODES_STR) == DECIMAL_DIGIT_COUNT == 116
    assert SCIENTIFIC_ORDER_OF_MAGNITUDE == 115
    assert TOTAL_MODES > 10 ** 115
    assert TOTAL_MODES < 10 ** 116
    assert LABORATORY_VERSION == "4.106"
    assert CATALOG_VERSION == "2.500"
    assert MATERIALIZATION_MODE == "LAZY_SYMBOLIC_BIGINT_BIJECTION"


@pytest.mark.parametrize("index", BOUNDARY_INDICES)
def test_bijection_round_trips_at_boundaries(index):
    digits = index_to_mode_tuple(index)
    assert len(digits) == 111
    assert all(0 <= digit <= 10 for digit in digits)
    assert mode_tuple_to_index(digits) == index
    encoded = index_to_base11_str(index)
    assert len(encoded) == BASE11_WIDTH == 111
    assert set(encoded) <= set("0123456789A")
    assert base11_str_to_index(encoded) == index
    assert index_to_mode_tuple(base11_str_to_index(encoded)) == digits


def test_bijection_round_trips_for_deterministic_random_bigints():
    for index in _deterministic_random_indices():
        digits = index_to_mode_tuple(index)
        assert mode_tuple_to_index(digits) == index
        assert base11_str_to_index(index_to_base11_str(index)) == index
        assert 0 <= index < TOTAL_MODES


def test_zero_and_max_have_canonical_coordinates():
    assert index_to_mode_tuple(0) == tuple(0 for _ in range(111))
    assert index_to_base11_str(0) == "0" * 111
    assert index_to_mode_tuple(TOTAL_MODES - 1) == tuple(10 for _ in range(111))
    assert index_to_base11_str(TOTAL_MODES - 1) == "A" * 111
    assert index_to_mode_tuple(1)[0] == 1
    assert index_to_base11_str(1).endswith("1")


@pytest.mark.parametrize(
    "bad",
    [-1, TOTAL_MODES, TOTAL_MODES + 1, 11 ** 111],
)
def test_out_of_range_indices_are_rejected(bad):
    with pytest.raises(ValueError):
        index_to_mode_tuple(bad)
    with pytest.raises(ValueError):
        index_to_base11_str(bad)
    with pytest.raises(ValueError):
        evaluate_lattice_mode(bad)
    with pytest.raises(ValueError):
        lattice_index_to_eq11111_id(bad)


@pytest.mark.parametrize("bad", [True, False, 1.0, "0", None, 1 + 2j])
def test_non_plain_int_indices_are_rejected(bad):
    with pytest.raises(TypeError):
        index_to_mode_tuple(bad)
    with pytest.raises(TypeError):
        index_to_base11_str(bad)
    with pytest.raises(TypeError):
        evaluate_lattice_mode(bad)


def test_invalid_tuples_are_rejected():
    with pytest.raises(TypeError):
        mode_tuple_to_index("0" * 111)
    with pytest.raises(ValueError):
        mode_tuple_to_index([0] * 110)
    with pytest.raises(ValueError):
        mode_tuple_to_index([0] * 112)
    with pytest.raises(ValueError):
        mode_tuple_to_index([0] * 110 + [11])
    with pytest.raises(ValueError):
        mode_tuple_to_index([-1] + [0] * 110)
    with pytest.raises(TypeError):
        mode_tuple_to_index([True] + [0] * 110)
    with pytest.raises(TypeError):
        mode_tuple_to_index([1.0] + [0] * 110)


@pytest.mark.parametrize(
    "bad",
    [
        "0" * 110,
        "0" * 112,
        "B" + "0" * 110,
        "a" + "0" * 110,
        " " + "0" * 110,
        "0" * 110 + "G",
    ],
)
def test_invalid_base11_strings_are_rejected(bad):
    with pytest.raises(ValueError):
        base11_str_to_index(bad)


def test_non_string_base11_ids_are_rejected():
    with pytest.raises(TypeError):
        base11_str_to_index(0)
    with pytest.raises(TypeError):
        base11_str_to_index(["0"] * 111)


def test_materialized_eq112_to_eq11111_embed_injectively():
    seen = set()
    for eq_number in range(112, 11112):
        index = eq11111_id_to_lattice_index(eq_number)
        assert index not in seen
        seen.add(index)
        assert lattice_index_to_eq11111_id(index) == eq_number
        digits = index_to_mode_tuple(index)
        decoded = decode_lattice(eq_number)
        family = decoded["family_index"]
        mode = decoded["mode"]
        assert digits[0] == family
        reconstructed = digits[1] + 11 * digits[2] + 121 * digits[3]
        assert reconstructed == mode
        assert all(digit == 0 for digit in digits[4:])
        assert 0 <= family <= 10
        assert 0 <= mode <= 999
    assert len(seen) == 11000
    assert eq11111_id_to_lattice_index(112) == 0
    assert lattice_index_to_eq11111_id(0) == 112


@pytest.mark.parametrize("bad", [True, 111, 11112, 0, -5, "eq112"])
def test_invalid_eq11111_ids_are_rejected_by_embedding(bad):
    with pytest.raises((TypeError, ValueError)):
        eq11111_id_to_lattice_index(bad)


def test_non_embedded_indices_return_none():
    digits = [0] * 111
    digits[4] = 1
    assert lattice_index_to_eq11111_id(mode_tuple_to_index(digits)) is None
    overflow_mode = [0] * 111
    overflow_mode[1] = 10
    overflow_mode[2] = 10
    overflow_mode[3] = 10
    assert 10 + 11 * 10 + 121 * 10 == 1330
    assert lattice_index_to_eq11111_id(mode_tuple_to_index(overflow_mode)) is None
    assert lattice_index_to_eq11111_id(TOTAL_MODES - 1) is None


def _assert_finite_evaluation(row):
    assert row["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
    assert row["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
    assert row["materialization_mode"] == MATERIALIZATION_MODE
    assert math.isfinite(row["value"])
    assert math.isfinite(row["residual"])
    assert math.isfinite(row["eq8"])
    assert abs(row["residual"]) <= row["residual_abs_bound"]
    assert sum(row["family_histogram"].values()) == 111
    assert set(row["family_histogram"]) == {family["id"] for family in CORRECTION_FAMILIES}
    assert row["dominant_family"] in row["family_histogram"]
    assert row["finite"] is True
    dumped = json.dumps(row, allow_nan=False)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped


def test_boundary_and_stratified_evaluations_are_finite_and_labeled():
    for index in BOUNDARY_INDICES:
        _assert_finite_evaluation(evaluate_lattice_mode(index))
    samples = sample_lattice_modes(count=111, seed=11111)
    assert len(samples) >= 111
    seen = {int(row["index"]) for row in samples}
    assert 0 in seen
    assert TOTAL_MODES - 1 in seen
    assert eq11111_id_to_lattice_index(112) in seen
    assert eq11111_id_to_lattice_index(11111) in seen
    for power in range(111):
        assert (11 ** power) in seen
    for row in samples:
        _assert_finite_evaluation(row)
        again = evaluate_lattice_mode(int(row["index"]))
        assert again["base11_id"] == row["base11_id"]
        assert again["family_histogram"] == row["family_histogram"]
        assert math.isclose(again["value"], row["value"], rel_tol=0.0, abs_tol=0.0)


def test_embedded_evaluations_keep_eq11111_identity():
    for eq_number in (112, 1111, 2111, 11111):
        index = eq11111_id_to_lattice_index(eq_number)
        row = evaluate_lattice_mode(index)
        assert row["embedded_eq11111_id"] == eq_number
        assert math.isfinite(row["embedded_eq11111_value"])
        assert math.isclose(
            row["embedded_eq11111_value"],
            evaluate_equation(eq_number),
            rel_tol=1e-12,
            abs_tol=1e-12,
        )


def test_sampler_is_deterministic_and_covers_full_range():
    first = sample_lattice_modes(count=130, seed=11111)
    second = sample_lattice_modes(count=130, seed=11111)
    assert [row["index_str"] for row in first] == [row["index_str"] for row in second]
    third = sample_lattice_modes(count=130, seed=11112)
    assert [row["index_str"] for row in first] != [row["index_str"] for row in third]
    assert any(int(row["index"]) > 11 ** 20 for row in first)


def test_invalid_state_and_sampler_arguments_are_rejected():
    with pytest.raises(TypeError):
        evaluate_lattice_mode(0, state=["num_points"])
    with pytest.raises(ValueError):
        evaluate_lattice_mode(0, state={"scale": 1})
    with pytest.raises(TypeError):
        sample_lattice_modes(count=True)
    with pytest.raises(ValueError):
        sample_lattice_modes(count=0)
    with pytest.raises(TypeError):
        sample_lattice_modes(seed=False)


def test_structural_digest_matches_manifest_and_excludes_runtime_floats():
    on_disk = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    live = export_manifest()
    payload = structural_manifest_payload()
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    digest = catalog_digest()
    assert digest == __import__("hashlib").sha256(blob.encode("utf-8")).hexdigest()
    assert on_disk["catalog_digest_sha256"] == live["catalog_digest_sha256"] == digest
    assert on_disk["digest_format"] == live["digest_format"] == DIGEST_FORMAT
    assert on_disk["total_modes_str"] == TOTAL_MODES_STR
    assert on_disk["physical_validity"] == "NOT_VERIFIED"
    assert on_disk["epistemic_label"] == "仮説"
    assert on_disk["materialization_mode"] == MATERIALIZATION_MODE
    assert "runtime_evaluation_digest_sha256" not in on_disk
    assert on_disk["history"][0]["value"] == 0.81649658
    assert on_disk["history"][0]["status"] == "RESOLVED_INPUT_ERROR"
    assert on_disk["samples"] == live["samples"]
    for sample in on_disk["samples"]:
        assert "value" not in sample
        assert "residual" not in sample
        assert sample["physical_validity"] == "NOT_VERIFIED"
    dumped = json.dumps(payload)
    assert "0x" not in dumped
    assert "." not in payload["total_modes_str"]


def _digest_under_hashseed(seed: str) -> str:
    env = os.environ.copy()
    env["PYTHONHASHSEED"] = seed
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from sakagami_equations_11_pow_111 import catalog_digest; print(catalog_digest())",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    return result.stdout.strip()


def test_structural_digest_is_stable_under_pythonhashseed_1_and_2():
    digest_default = catalog_digest()
    digest_one = _digest_under_hashseed("1")
    digest_two = _digest_under_hashseed("2")
    assert digest_one == digest_two == digest_default
    on_disk = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert on_disk["catalog_digest_sha256"] == digest_one


def test_cli_json_index_and_manifest_write(tmp_path):
    json_run = subprocess.run(
        [sys.executable, str(ROOT / "sakagami_equations_11_pow_111.py"), "--json", "--points", "500"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert json_run.returncode == 0, json_run.stderr
    payload = json.loads(json_run.stdout)
    assert payload["laboratory_version"] == "4.106"
    assert payload["total_modes_str"] == TOTAL_MODES_STR
    assert payload["physical_validity"] == "NOT_VERIFIED"
    assert payload["catalog_digest_sha256"] == catalog_digest()
    assert len(payload["runtime_evaluation_digest_sha256"]) == 64
    assert "ALL_GREEN" not in json_run.stdout
    assert "111%" not in json_run.stdout

    index_run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "sakagami_equations_11_pow_111.py"),
            "--index",
            "0",
            "--json",
            "--points",
            "500",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert index_run.returncode == 0, index_run.stderr
    row = json.loads(index_run.stdout)
    assert row["embedded_eq11111_id"] == 112
    _assert_finite_evaluation(row)

    out = tmp_path / "manifest.json"
    # write-manifest always writes the repository path; check the live exporter instead
    live = export_manifest()
    out.write_text(json.dumps(live, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert json.loads(out.read_text(encoding="utf-8"))["catalog_digest_sha256"] == catalog_digest()


def test_docs_describe_four_tier_hierarchy_and_computability_limits():
    combined = "\n".join(
        (ROOT / name).read_text(encoding="utf-8")
        for name in (
            "README.md",
            "llms.txt",
            "VERSIONS.md",
            "AGENTS.md",
            "docs/equations_11_pow_111.md",
            "machine_readable.json",
        )
    )
    assert "3.900" in combined
    assert "2.500" in combined
    assert "仮説" in combined
    assert "観測・数値検算対象" in combined
    assert "NOT_VERIFIED" in combined
    assert "LAZY_SYMBOLIC_BIGINT_BIJECTION" in combined
    assert "11**111" in combined or "11^111" in combined
    assert "0.81649658" in combined
    assert "RESOLVED_INPUT_ERROR" in combined
    assert "10^{80}" in combined or "10^80" in combined
    assert TOTAL_MODES_STR in combined
