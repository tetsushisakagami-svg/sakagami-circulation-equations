import json
import math
import subprocess
import sys
import time
from pathlib import Path

import pytest

from sakagami_equations_111 import evaluate_equation as evaluate_equation_111
from sakagami_equations_11111 import (
    BASE_HYPOTHESIS_COUNT,
    CATALOG_VERSION,
    CORE_EQUATION_COUNT,
    CORRECTION_EQUATION_COUNT,
    DIGEST_FORMAT,
    DIGEST_SIGNIFICANT_DIGITS,
    DIGEST_ZERO_EPS,
    EQUATION_COUNT,
    STRUCTURAL_DIGEST_FIELDS,
    HYPOTHESIS_EQUATION_COUNT,
    HYPOTHESIS_LABEL,
    LABORATORY_VERSION,
    MANIFEST_PATH,
    PHYSICAL_VALIDITY,
    canonical_digest_float,
    catalog_digest,
    runtime_evaluation_digest,
    structural_catalog_records,
    decode_lattice,
    evaluate_all,
    evaluate_equation,
    evaluate_range,
    export_manifest,
    family_breakdown,
    get_equation,
    list_equations,
    summarize_catalog,
)


ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FIELDS = (
    "id",
    "number",
    "name_ja",
    "name_en",
    "family",
    "family_ja",
    "family_en",
    "category",
    "base_equation",
    "formula",
    "epistemic_label",
    "epistemic_label_en",
    "physical_validity",
)


def test_catalog_has_exactly_11111_unique_equations():
    records = list_equations()
    assert EQUATION_COUNT == 11111
    assert len(records) == 11111
    assert [record["id"] for record in records] == [f"eq{i}" for i in range(1, 11112)]
    assert [record["number"] for record in records] == list(range(1, 11112))
    assert len({record["id"] for record in records}) == 11111
    core = 0
    hypotheses = 0
    for record in records:
        for field in REQUIRED_FIELDS:
            assert record[field] not in (None, "")
        assert record["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
        if record["number"] <= 8:
            core += 1
            assert record["epistemic_label"] == "観測・数値検算対象"
            assert record["epistemic_label_en"] == "SELECTED_INPUT_NUMERICAL_CHECK"
        else:
            hypotheses += 1
            assert record["epistemic_label"] == HYPOTHESIS_LABEL == "仮説"
            assert record["epistemic_label_en"] == "HYPOTHESIS"
    assert core == CORE_EQUATION_COUNT == 8
    assert hypotheses == HYPOTHESIS_EQUATION_COUNT == 11103
    assert BASE_HYPOTHESIS_COUNT == 103
    assert CORRECTION_EQUATION_COUNT == 11000
    assert 8 + 103 + 11000 == 11111


def test_lattice_bijection_covers_correction_range():
    seen = set()
    for number in range(112, 11112):
        decoded = decode_lattice(number)
        key = (decoded["family_index"], decoded["mode"])
        assert key not in seen
        seen.add(key)
        assert decoded["base_equation"] == get_equation(number)["base_equation"]
        assert 1 <= decoded["base_number"] <= 111
    assert len(seen) == 11000
    assert decode_lattice(112) == {
        **decode_lattice("eq112"),
    }
    first = decode_lattice(112)
    last = decode_lattice(11111)
    assert first["family_index"] == 0 and first["mode"] == 0
    assert last["family_index"] == 10 and last["mode"] == 999
    counts = family_breakdown()
    assert sum(counts.values()) == 11111
    for family in (
        "additive_mode",
        "multiplicative_damped",
        "golden_blend",
        "bias_sensitivity",
        "harmonic_mode",
        "eq8_residual",
        "phase_rotation",
        "fibonacci_scale",
        "core_mix",
        "grid_decay",
        "composite_clip",
    ):
        assert counts[family] == 1000


def test_eq1_to_eq111_match_existing_catalog_exactly():
    for number in range(1, 112):
        left = evaluate_equation(number, num_points=500)
        right = evaluate_equation_111(number, num_points=500)
        assert left == right
        assert math.isfinite(left)


def test_all_11111_equations_evaluate_to_finite_deterministic_values():
    started = time.perf_counter()
    first = evaluate_all(num_points=500)
    second = evaluate_all(num_points=500)
    elapsed = time.perf_counter() - started
    assert elapsed < 8.0
    assert first["equation_count"] == 11111
    assert first["finite_count"] == 11111
    assert first["hypothesis_count"] == 11103
    assert first["core_check_count"] == 8
    assert first["physical_validity"] == "NOT_VERIFIED"
    assert first["physical_validity_established"] is False
    assert first["independent_replication"] is False
    assert first["peer_reviewed"] is False
    assert first["laboratory_version"] == LABORATORY_VERSION == "4.101"
    dumped = json.dumps(first)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    for left, right in zip(first["results"], second["results"]):
        assert left["id"] == right["id"]
        assert math.isfinite(left["value"])
        assert math.isfinite(right["value"])
        assert math.isclose(left["value"], right["value"], rel_tol=1e-12, abs_tol=1e-12)
        assert left["finite"] is True


def _shift_ulps(value: float, steps: int) -> float:
    shifted = float(value)
    direction = math.inf if steps > 0 else -math.inf
    for _ in range(abs(steps)):
        shifted = math.nextafter(shifted, direction)
    return shifted


def test_canonical_digest_float_is_stable_under_ulp_noise():
    result = evaluate_all(num_points=500)
    assert DIGEST_SIGNIFICANT_DIGITS == 10
    assert DIGEST_ZERO_EPS == 1e-12
    for row in result["results"]:
        formatted = canonical_digest_float(row["value"])
        assert "0x" not in formatted
        if abs(row["value"]) < DIGEST_ZERO_EPS:
            assert formatted == "0.000000000e+00"
            continue
        assert abs(row["value"]) >= DIGEST_ZERO_EPS * 1.0000001
        assert formatted == canonical_digest_float(_shift_ulps(row["value"], 64))
        assert formatted == canonical_digest_float(_shift_ulps(row["value"], -64))


def test_structural_digest_is_independent_of_numeric_evaluation():
    records = structural_catalog_records()
    assert len(records) == 11111
    assert [record["id"] for record in records] == [f"eq{i}" for i in range(1, 11112)]
    for record in records:
        assert tuple(record) == STRUCTURAL_DIGEST_FIELDS or set(record) == set(STRUCTURAL_DIGEST_FIELDS)
        for field in STRUCTURAL_DIGEST_FIELDS:
            assert isinstance(record[field], (str, int))
            assert not isinstance(record[field], bool)
    digest_a = catalog_digest()
    digest_b = catalog_digest(num_points=500)
    assert digest_a == digest_b
    assert len(digest_a) == 64
    blob = json.dumps(records, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    assert digest_a == __import__("hashlib").sha256(blob.encode("utf-8")).hexdigest()


def test_digest_is_deterministic_and_range_helper_works():
    digest_a = catalog_digest()
    digest_b = catalog_digest()
    assert digest_a == digest_b
    assert len(digest_a) == 64
    runtime_a = runtime_evaluation_digest(num_points=500)
    runtime_b = runtime_evaluation_digest(num_points=500)
    assert runtime_a == runtime_b
    rows = evaluate_range(112, 130, num_points=500)
    assert [row["id"] for row in rows] == [f"eq{i}" for i in range(112, 131)]
    assert all(math.isfinite(row["value"]) for row in rows)
    summary = summarize_catalog(num_points=500, include_digest=True)
    assert summary["equation_count"] == 11111
    assert summary["finite_count"] == 11111
    assert summary["catalog_digest_sha256"] == digest_a
    assert summary["runtime_evaluation_digest_sha256"] == runtime_a
    dumped = json.dumps(summary)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped


@pytest.mark.parametrize(
    "eq_id, kwargs",
    [
        ("eq2", {"theta_val": float("nan")}),
        ("eq11111", {"scale": 1.0}),
        ("eq112", {"unknown": 1.0}),
    ],
)
def test_invalid_inputs_are_rejected(eq_id, kwargs):
    with pytest.raises(ValueError):
        evaluate_equation(eq_id, num_points=200, **kwargs)


@pytest.mark.parametrize("bad", ["eq0", "eq11112", "nope", True, 0, 11112])
def test_unknown_equation_ids_are_rejected(bad):
    with pytest.raises(ValueError):
        get_equation(bad)
    with pytest.raises(ValueError):
        evaluate_equation(bad)


def test_manifest_matches_live_module_metadata_and_digest():
    on_disk = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    live = export_manifest()
    assert on_disk["equation_count"] == 11111
    assert on_disk["laboratory_version"] == "4.101"
    assert on_disk["catalog_version"] == CATALOG_VERSION
    assert on_disk["physical_validity"] == "NOT_VERIFIED"
    assert on_disk["physical_validity_established"] is False
    assert on_disk["counts"]["identity"] == (
        "11111 = 8 core + 103 base hypotheses + 11000 correction hypotheses"
    )
    assert on_disk["catalog_digest_sha256"] == live["catalog_digest_sha256"]
    assert on_disk["catalog_digest_sha256"] == catalog_digest()
    assert on_disk["digest_format"] == live["digest_format"] == DIGEST_FORMAT
    assert on_disk["digest_fields"] == list(STRUCTURAL_DIGEST_FIELDS)
    assert "runtime_evaluation_digest_sha256" not in on_disk
    assert on_disk["lattice"] == live["lattice"]
    assert on_disk["families"] == live["families"]
    assert on_disk["history"][0]["value"] == 0.81649658
    assert on_disk["history"][0]["status"] == "RESOLVED_INPUT_ERROR"
    assert on_disk["c_bias"] == "1/(6*sqrt(3))"
    assert [sample["id"] for sample in on_disk["samples"]] == [
        sample["id"] for sample in live["samples"]
    ]
    for sample in on_disk["samples"]:
        assert sample["physical_validity"] == "NOT_VERIFIED"
        assert math.isfinite(sample["value"])


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "sakagami_equations_11111.py"), *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )


def test_cli_json_equation_range_and_export(tmp_path):
    json_run = _run_cli("--json", "--points", "500")
    assert json_run.returncode == 0, json_run.stderr
    payload = json.loads(json_run.stdout)
    assert payload["equation_count"] == 11111
    assert payload["finite_count"] == 11111
    assert payload["hypothesis_equations"] == 11103
    assert payload["physical_validity"] == "NOT_VERIFIED"
    assert len(payload["catalog_digest_sha256"]) == 64
    assert payload["catalog_digest_sha256"] == catalog_digest()
    assert len(payload["runtime_evaluation_digest_sha256"]) == 64
    assert "results" not in payload
    assert "ALL_GREEN" not in json_run.stdout
    assert "111%" not in json_run.stdout

    equation_run = _run_cli("--equation", "eq11111", "--json", "--points", "500")
    assert equation_run.returncode == 0, equation_run.stderr
    equation = json.loads(equation_run.stdout)
    assert equation["id"] == "eq11111"
    assert equation["epistemic_label"] == "仮説"
    assert math.isfinite(equation["value"])

    range_run = _run_cli("--range", "112", "130", "--json", "--points", "500")
    assert range_run.returncode == 0, range_run.stderr
    rows = json.loads(range_run.stdout)
    assert len(rows) == 19
    assert rows[0]["id"] == "eq112"
    assert rows[-1]["id"] == "eq130"

    export_path = tmp_path / "equations_11111.json"
    export_run = _run_cli("--export-json", str(export_path), "--points", "500")
    assert export_run.returncode == 0, export_run.stderr
    exported = json.loads(export_path.read_text(encoding="utf-8"))
    assert exported["equation_count"] == 11111
    assert len(exported["equations"]) == 11111
    assert exported["equations"][0]["id"] == "eq1"
    assert exported["equations"][-1]["id"] == "eq11111"
    assert exported["physical_validity"] == "NOT_VERIFIED"


def test_docs_keep_hypothesis_history_and_v2400_language():
    combined = "\n".join(
        (ROOT / name).read_text(encoding="utf-8")
        for name in (
            "README.md",
            "llms.txt",
            "VERSIONS.md",
            "docs/equations_11111.md",
            "machine_readable.json",
        )
    )
    assert "仮説" in combined
    assert "11111" in combined
    assert "0.81649658" in combined
    assert "RESOLVED_INPUT_ERROR" in combined
    assert "2.400" in combined
    assert "NOT_VERIFIED" in combined
    assert "1/(6" in combined or "1/(6*sqrt(3))" in combined
