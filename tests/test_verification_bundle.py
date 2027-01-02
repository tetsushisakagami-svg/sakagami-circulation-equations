"""Compact 11,111-equation verification bundle checks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JSONL = ROOT / "verification" / "equations_11111_verification.jsonl"
MANIFEST = ROOT / "verification" / "manifest.json"
DOCS_JSONL = ROOT / "docs" / "verification" / "equations_11111_verification.jsonl"


def _rows():
    rows = []
    with JSONL.open(encoding="utf-8") as handle:
        for line in handle:
            rows.append(json.loads(line))
    return rows


def test_bundle_has_each_equation_once_with_manifest_labels():
    rows = _rows()
    ids = [row["id"] for row in rows]
    assert ids == [f"eq{number}" for number in range(1, 11112)]
    assert len(set(ids)) == 11111
    manifest = json.loads((ROOT / "equations_11111_manifest.json").read_text(encoding="utf-8"))
    assert manifest["equation_count"] == 11111
    for row in rows:
        number = int(row["id"][2:])
        assert row["physical_validity"] == "NOT_VERIFIED"
        assert row["fixed_input"]["num_points"] == 2000
        assert "formula" not in row
        if number <= 8:
            assert row["epistemic_label"] == "観測・数値検算対象"
            assert row["layer"] == "core"
        else:
            assert row["epistemic_label"] == "仮説"
    assert JSONL.read_bytes() == DOCS_JSONL.read_bytes()
    assert (ROOT / "docs" / "equations_11111_manifest.json").read_bytes() == (
        ROOT / "equations_11111_manifest.json"
    ).read_bytes()


def test_family_boundaries_are_contiguous_and_aligned():
    from sakagami_equations_11111 import get_equation

    families = []
    current = None
    start = 1
    for number in range(1, 11112):
        family = get_equation(number)["family"]
        if current is None:
            current = family
            start = number
        elif family != current:
            families.append((current, start, number - 1))
            current = family
            start = number
    families.append((current, start, 11111))
    assert families[0] == ("core", 1, 8)
    assert families[-1][2] == 11111
    covered = []
    for _family, start, end in families:
        covered.extend(range(start, end + 1))
    assert covered == list(range(1, 11112))
    boundaries = []
    for _family, start, end in families:
        boundaries.extend((start, end))
    assert len(boundaries) == 2 * len(families)
    assert len(families) == 22


def test_generator_reproduces_committed_jsonl_byte_for_byte(tmp_path):
    before = JSONL.read_bytes()
    subprocess.run(
        [sys.executable, str(ROOT / "tools" / "build_verification_bundle.py")],
        cwd=ROOT,
        check=True,
        timeout=60,
    )
    assert JSONL.read_bytes() == before
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    import hashlib

    assert manifest["files"][0]["sha256"] == hashlib.sha256(before).hexdigest()
    assert manifest["equation_count"] == 11111
    assert manifest["physical_validity"] == "NOT_VERIFIED"


def test_full_verify_reproduces_every_row_and_detects_a_tampered_line():
    completed = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "verify_equation.py"), "--all"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stdout[-500:] + completed.stderr
    assert "checked=11111" in completed.stdout
    assert "REPRODUCED=11111" in completed.stdout
    assert "MISMATCH=0" in completed.stdout
    assert "exact=" in completed.stdout
    assert "within_tolerance=" in completed.stdout
    assert "exceeds_tolerance=0" in completed.stdout
    assert "within tolerance means floating-point reproducibility only" in completed.stdout
    assert "REPRODUCED means numerical reproducibility only" in completed.stdout

    original = JSONL.read_text(encoding="utf-8")
    lines = original.splitlines()
    row = json.loads(lines[8])
    row["expected_value"] = "1.0"
    lines[8] = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    JSONL.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        tampered = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "verify_equation.py"), "eq9"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert tampered.returncode != 0
        assert "MISMATCH" in tampered.stdout
    finally:
        JSONL.write_text(original, encoding="utf-8")
        (ROOT / "docs" / "verification" / "equations_11111_verification.jsonl").write_text(
            original, encoding="utf-8"
        )


def test_spot_vectors_and_numeric_digests_match_n2000():
    import hashlib
    from sakagami_equations_11111 import (
        canonical_digest_float,
        evaluate_equation,
        runtime_evaluation_digest,
        _EvalContext,
    )

    vectors = json.loads((ROOT / "tests" / "fixtures" / "equation_spot_vectors.json").read_text(encoding="utf-8"))
    assert len(vectors) == 48
    ctx = _EvalContext(num_points=2000)
    for row in vectors:
        value = evaluate_equation(row["id"], context=ctx)
        assert canonical_digest_float(value) == row["canonical"]
        assert row["num_points"] == 2000
        assert row["physical_validity"] == "NOT_VERIFIED"
        assert float(row["value_repr"]) == value or abs(float(row["value_repr"]) - value) <= 1e-15

    pinned = json.loads((ROOT / "verification" / "numeric_digests_n2000.json").read_text(encoding="utf-8"))
    assert pinned["num_points"] == 2000
    sys.path.insert(0, str(ROOT / "tools"))
    from verification_lib import canonical_digest_value, digest_payload, digest_sha256

    def digest_range(start, end):
        expected = [
            {
                "id": f"eq{number}",
                "canonical": canonical_digest_value(evaluate_equation(number, context=ctx)),
            }
            for number in range(start, end + 1)
        ]
        payload = digest_payload(expected)
        assert "observed" not in payload
        assert "status" not in payload
        assert payload["spec"]["mode_t"] == "(mode+1)/1000"
        assert payload["spec"]["quadrature"] == "trapezoid"
        return digest_sha256(expected)

    assert pinned["whole_set"]["digest"] == digest_range(1, 11111)
    assert pinned["spec"]["significant_digits"] == 10

    for tier in pinned["tiers"]:
        start = int(tier["range"][0][2:])
        end = int(tier["range"][1][2:])
        assert tier["num_points"] == 2000
        assert tier["digest"] == digest_range(start, end)
    assert len(pinned["families"]) == 11
    for family in pinned["families"]:
        start = int(family["range"][0][2:])
        end = int(family["range"][1][2:])
        assert family["digest"] == digest_range(start, end)

    base = json.loads((ROOT / "verification" / "base_equations_n2000.json").read_text(encoding="utf-8"))
    assert len(base) == 111
    assert base[8]["id"] == "eq9"
    assert base[8]["value_full_precision"] == repr(evaluate_equation(9, context=ctx))


def test_negative_zero_and_nonfinite_values_are_handled():
    import math
    import sys

    sys.path.insert(0, str(ROOT / "tools"))
    from verification_lib import canonical_digest_value, canonical_json, normalize_zero

    assert normalize_zero(-0.0) == 0.0
    assert canonical_digest_value(-0.0) == "0.000000000e+00"
    assert canonical_digest_value(0.0) == "0.000000000e+00"
    try:
        canonical_digest_value(math.nan)
        raise AssertionError("NaN was accepted")
    except ValueError:
        pass
    try:
        canonical_json({"value": math.inf})
        raise AssertionError("inf was serialized")
    except ValueError:
        pass


def test_reference_bundle_states_eq1_eq111_scope():
    bundle = json.loads((ROOT / "reference_bundle.json").read_text(encoding="utf-8"))
    assert bundle["scope"] == "eq1-eq111 only"
    assert bundle["equation_count"] == 111
    assert "verification/equations_11111_verification.jsonl" in bundle["sources"]["verification_bundle"]
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    assert "eq1–eq8 numerical checks" in llms
    assert "eq9–eq111 are hypotheses" in llms
    assert "structure-only SHA-256" in llms
    assert "REPRODUCED" in llms
    assert "NOT_VERIFIED" in llms
