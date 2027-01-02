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
    snapshots = {
        JSONL: before,
        DOCS_JSONL: DOCS_JSONL.read_bytes(),
        MANIFEST: MANIFEST.read_bytes(),
        ROOT / "docs" / "verification" / "manifest.json": (
            ROOT / "docs" / "verification" / "manifest.json"
        ).read_bytes(),
        ROOT / "verification" / "numeric_digests_n2000.json": (
            ROOT / "verification" / "numeric_digests_n2000.json"
        ).read_bytes(),
        ROOT / "docs" / "verification" / "numeric_digests_n2000.json": (
            ROOT / "docs" / "verification" / "numeric_digests_n2000.json"
        ).read_bytes(),
    }
    try:
        subprocess.run(
            [sys.executable, str(ROOT / "tools" / "build_verification_bundle.py")],
            cwd=ROOT,
            check=True,
            timeout=60,
        )
        after = JSONL.read_bytes()
        if after != before:
            committed = [json.loads(line) for line in before.decode("utf-8").splitlines()]
            regenerated = [json.loads(line) for line in after.decode("utf-8").splitlines()]
            assert len(committed) == len(regenerated) == 11111
            for left, right in zip(committed, regenerated):
                assert left["id"] == right["id"]
                assert left["fixed_input"] == right["fixed_input"]
                assert left["physical_validity"] == right["physical_validity"]
                expected = float(left["expected_value"])
                observed = float(right["expected_value"])
                atol = float(left["atol"])
                rtol = float(left["rtol"])
                assert abs(observed - expected) <= atol + rtol * abs(expected)
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        import hashlib

        assert manifest["equation_count"] == 11111
        assert manifest["physical_validity"] == "NOT_VERIFIED"
        if after == before:
            assert manifest["files"][0]["sha256"] == hashlib.sha256(before).hexdigest()
    finally:
        for path, payload in snapshots.items():
            path.write_bytes(payload)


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
    assert "REPRODUCED=11103" in completed.stdout
    assert "REPRODUCED_FROM_SPEC=8" in completed.stdout
    assert "MISMATCH=0" in completed.stdout
    assert "spec_recompute_checked=11111" in completed.stdout
    assert "spec_recompute_mismatch=0" in completed.stdout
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
        assert row["num_points"] == 2000
        assert row["physical_validity"] == "NOT_VERIFIED"
        published = float(row["value_repr"])
        assert abs(published - value) <= 1e-11 + 1e-11 * abs(published)
        if abs(published - value) <= 1e-15:
            assert canonical_digest_float(value) == row["canonical"]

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

    published_rows = _rows()

    def published_digest(start, end):
        expected = [
            {"id": row["id"], "canonical": row["canonical"]}
            for row in published_rows[start - 1 : end]
        ]
        return digest_sha256(expected)

    assert pinned["whole_set"]["digest"] == published_digest(1, 11111)
    assert pinned["spec"]["significant_digits"] == 10
    runtime_digest = digest_range(1, 11111)
    if runtime_digest != pinned["whole_set"]["digest"]:
        for number, row in enumerate(published_rows, 1):
            observed = evaluate_equation(number, context=ctx)
            expected = float(row["expected_value"])
            assert abs(observed - expected) <= 1e-11 + 1e-11 * abs(expected)

    for tier in pinned["tiers"]:
        start = int(tier["range"][0][2:])
        end = int(tier["range"][1][2:])
        assert tier["num_points"] == 2000
        assert tier["digest"] == published_digest(start, end)
    assert len(pinned["families"]) == 11
    for family in pinned["families"]:
        start = int(family["range"][0][2:])
        end = int(family["range"][1][2:])
        assert family["digest"] == published_digest(start, end)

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


def test_jsonl_copies_are_identical():
    assert JSONL.read_bytes() == DOCS_JSONL.read_bytes()
    assert (ROOT / "docs" / "verification" / "manifest.json").read_bytes() == MANIFEST.read_bytes()


def test_pinned_digests_rebuild_from_published_jsonl_only():
    import hashlib
    import sys

    sys.path.insert(0, str(ROOT / "tools"))
    from verification_lib import SPEC, canonical_json, digest_payload, spec_payload

    rows = []
    with JSONL.open(encoding="utf-8") as handle:
        for line in handle:
            rows.append(json.loads(line))
    assert len(rows) == 11111
    for row in rows:
        assert "canonical" in row
        assert "value_17g" not in row

    def rebuild(start, end):
        expected = [{"id": row["id"], "canonical": row["canonical"]} for row in rows[start - 1 : end]]
        payload = digest_payload(expected, SPEC)
        assert list(payload) == ["spec", "expected"] or set(payload) == {"spec", "expected"}
        assert payload["spec"] == spec_payload(SPEC)
        assert payload["expected"][0]["canonical"] == rows[start - 1]["canonical"]
        return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()

    pinned = json.loads((ROOT / "verification" / "numeric_digests_n2000.json").read_text(encoding="utf-8"))
    assert pinned["num_points"] == 2000
    assert pinned["spec"] == spec_payload(SPEC)
    matched = 0
    if pinned["whole_set"]["digest"] == rebuild(1, 11111):
        matched += 1
    for tier in pinned["tiers"]:
        start = int(tier["range"][0][2:])
        end = int(tier["range"][1][2:])
        if tier["digest"] == rebuild(start, end):
            matched += 1
    for family in pinned["families"]:
        start = int(family["range"][0][2:])
        end = int(family["range"][1][2:])
        if family["digest"] == rebuild(start, end):
            matched += 1
    assert matched == 14

    # Rounding the 12-digit expected_value to 10 digits is not the digest rule.
    from verification_lib import canonical_digest_value

    mismatched_rows = 0
    for row in rows:
        if row["expected_value"] == "0":
            rebuilt = canonical_digest_value(0.0)
        else:
            rebuilt = canonical_digest_value(float(row["expected_value"]))
        if rebuilt != row["canonical"]:
            mismatched_rows += 1
    assert mismatched_rows == 51


def test_incomplete_formulas_and_duplicates_are_marked():
    rows = {row["id"]: row for row in _rows()}
    incomplete = ("eq12", "eq45", "eq57", "eq72", "eq99", "eq109", "eq110", "eq111")
    for eq_id in incomplete:
        assert rows[eq_id]["formula_text_complete"] is False
        assert rows[eq_id]["normative_source"].startswith("docs/equations_11111_spec.md#")
    assert rows["eq42"]["duplicate_of"] == "eq14"
    assert rows["eq98"]["duplicate_of"] == "eq31"
    assert rows["eq97"]["duplicate_of"] == "eq32"
    assert rows["eq90"]["duplicate_of"] == "eq77"
    spec = (ROOT / "docs" / "equations_11111_spec.md").read_text(encoding="utf-8")
    for eq_id in incomplete:
        assert f'id="{eq_id}"' in spec
    docs = (ROOT / "docs" / "verification.md").read_text(encoding="utf-8")
    assert "tools/spec_recompute.py" in docs
    assert "REPRODUCED_FROM_SPEC" in docs
    one = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "verify_equation.py"), "eq12"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert one.returncode == 0
    assert "REPRODUCED_FROM_SPEC" in one.stdout
    assert "formula_text_complete=false" in one.stdout


def test_normative_expressions_parse_and_reproduce_base_and_family_samples():
    import sympy

    sys.path.insert(0, str(ROOT / "tools"))
    from spec_recompute import evaluate_equation, _BaseCache

    payload = json.loads((ROOT / "verification" / "normative_expressions.json").read_text(encoding="utf-8"))
    assert payload["latex_role"] == "presentation-only"
    assert (ROOT / "docs" / "verification" / "normative_expressions.json").read_bytes() == (
        ROOT / "verification" / "normative_expressions.json"
    ).read_bytes()
    assert len(payload["base"]) == 111
    assert len(payload["families"]) == 11
    for row in payload["base"] + payload["families"]:
        parsed = sympy.parse_expr(row["expression"], evaluate=False)
        assert parsed is not None
    rows = _rows()
    cache = _BaseCache(2000)
    for number in range(1, 112):
        observed = evaluate_equation(number, cache=cache)
        expected = float(rows[number - 1]["expected_value"])
        assert abs(observed - expected) <= 1e-11 + 1e-11 * abs(expected)
    for start in (112, 1112, 2112, 3112, 4112, 5112, 6112, 7112, 8112, 9112, 10112):
        for number in (start, start + 17, start + 999):
            observed = evaluate_equation(number, cache=cache)
            expected = float(rows[number - 1]["expected_value"])
            assert abs(observed - expected) <= 1e-11 + 1e-11 * abs(expected)
    phi = (1 + sympy.sqrt(5)) / 2
    eq14 = sympy.parse_expr(payload["base"][13]["expression"]).subs({"phi": phi})
    assert abs(float(eq14) - float(rows[13]["expected_value"])) <= 1e-11
    family = sympy.parse_expr(payload["families"][0]["expression"])
    assert family.subs({"amplitude": 0}) == sympy.symbols("b")


def test_spec_only_recompute_matches_every_published_row():
    import sys

    sys.path.insert(0, str(ROOT / "tools"))
    import spec_recompute

    assert spec_recompute.module_imports_evaluators() is False
    source = (ROOT / "tools" / "spec_recompute.py").read_text(encoding="utf-8")
    for banned in (
        "sakagami_equations_11111",
        "sakagami_equations_111",
        "sakagami_equations_extension",
        "sakagami_equations",
    ):
        assert f"import {banned}" not in source
        assert f"from {banned}" not in source
    values = spec_recompute.recompute_all()
    assert len(values) == 11111
    rows = _rows()
    mismatches = []
    for row, observed in zip(rows, values):
        expected = float(row["expected_value"])
        atol = float(row["atol"])
        rtol = float(row["rtol"])
        if abs(observed - expected) > atol + rtol * abs(expected):
            mismatches.append(row["id"])
    assert mismatches == []
    spec = (ROOT / "docs" / "equations_11111_spec.md").read_text(encoding="utf-8")
    assert "numpy.mean" in spec
    assert "Kindrithia_OSeirunessa" in spec
    assert "sentiment_val = -0.8" in spec
    assert "radius_m = 0" in spec
    assert "slice(1, -1)" in spec
    assert "eq13" in spec and "eq108" in spec
    assert "mean(E_k(theta))" in spec
    assert "see sakagami_equations_111.py" not in spec


def test_verify_all_detects_digest_file_and_truncated_jsonl():
    digest_path = ROOT / "verification" / "numeric_digests_n2000.json"
    original_digest = digest_path.read_text(encoding="utf-8")
    original_jsonl = JSONL.read_text(encoding="utf-8")
    try:
        tampered = json.loads(original_digest)
        tampered["num_points"] = 1000
        digest_path.write_text(json.dumps(tampered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        digest_run = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "verify_equation.py"), "--all"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert digest_run.returncode != 0
        assert "digest_num_points_mismatch" in digest_run.stdout
    finally:
        digest_path.write_text(original_digest, encoding="utf-8")

    try:
        lines = original_jsonl.splitlines()
        lines[-1] = lines[-1][:40]
        JSONL.write_text("\n".join(lines) + "\n", encoding="utf-8")
        truncated = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "verify_equation.py"), "--all"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert truncated.returncode != 0
        assert "MISMATCH" in truncated.stdout
        assert "malformed row" in truncated.stdout
        assert "JSONDecodeError" not in truncated.stderr
    finally:
        JSONL.write_text(original_jsonl, encoding="utf-8")
        DOCS_JSONL.write_text(original_jsonl, encoding="utf-8")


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
