import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from kindrithia_unified_pipeline import (
    ANNOTATION_BANNER,
    AUTHOR,
    DEFAULT_TIMESTAMP,
    LABORATORY_VERSION,
    PACKAGE_ID,
    KindrithiaLogic,
    KindrithiaPipeline,
    KindrithiaPublisher,
    UniverseState,
    build_ai_log,
    build_ai_markdown,
    canonical_float,
    equation_to_universe_state,
    generate_equation_annotation_report,
    labelify,
    normalize,
    resolve_target,
    save_ai_log,
    sha256_hex,
)
from sakagami_equations_11_pow_111 import TOTAL_MODES


ROOT = Path(__file__).resolve().parents[1]
TIMESTAMP = "2026-12-27T00:00:00"
REPORT_TARGETS = (
    "eq1",
    "eq8",
    "eq9",
    "eq111",
    "eq112",
    "eq11111",
)
LATTICE_TARGETS = (0, 11 ** 55, TOTAL_MODES - 1)


def test_normalize_nfc_and_newlines():
    composed = "が"
    decomposed = "か\u3099"
    assert composed != decomposed
    assert normalize(f"  {decomposed}\r\nline\r") == "が\nline"
    with pytest.raises(TypeError):
        normalize(1)  # type: ignore[arg-type]


def test_sha256_hex_is_stable_and_utf8():
    digest = sha256_hex("Kindrithia")
    assert digest == sha256_hex("Kindrithia")
    assert len(digest) == 64
    assert digest != sha256_hex("kindrithia")
    with pytest.raises(TypeError):
        sha256_hex(b"Kindrithia")  # type: ignore[arg-type]


def test_labelify_accepts_four_epistemic_labels_and_rejects_others():
    assert labelify("eq8 is near 1", "観測") == "[観測] eq8 is near 1"
    assert labelify("finite value", "推論", note="not a proof") == "[推論] finite value｜注記:not a proof"
    assert labelify("eq9", "仮説").startswith("[仮説]")
    assert labelify("resonance", "比喩（詩型）").startswith("[比喩（詩型）]")
    with pytest.raises(ValueError):
        labelify("x", "proof")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        labelify("", "観測")
    with pytest.raises(ValueError):
        labelify("x", "観測・数値検算対象")  # type: ignore[arg-type]


def test_logic_baseline_patterns_and_fail_closed_records():
    logic = KindrithiaLogic()
    assert logic.verify("assume 0 < Q < ε and S_n") is True
    assert logic.verify(r"0 < Q < \epsilon") is True
    assert logic.verify("Ψ → S_n → P_n → Φ_n") is True
    assert logic.verify("eq8 residual") is False
    with pytest.raises(TypeError):
        logic.verify(None)  # type: ignore[arg-type]

    good = generate_equation_annotation_report("eq9", timestamp=TIMESTAMP, num_points=200)["record"]
    checked = logic.verify_equation_record(good)
    assert checked["ok"] is True
    assert checked["fail_closed"] is True

    bad_tier = dict(good)
    bad_tier["tier"] = 9
    with pytest.raises(ValueError):
        logic.verify_equation_record(bad_tier)

    bad_label = dict(good)
    bad_label["epistemic_label"] = "観測・数値検算対象"
    with pytest.raises(ValueError):
        logic.verify_equation_record(bad_label)

    bad_validity = dict(good)
    bad_validity["physical_validity"] = "VERIFIED"
    with pytest.raises(ValueError):
        logic.verify_equation_record(bad_validity)

    empty_formula = dict(good)
    empty_formula["formula"] = "  "
    with pytest.raises(ValueError):
        logic.verify_equation_record(empty_formula)

    nonfinite = dict(good)
    nonfinite["value"] = math.inf
    with pytest.raises(ValueError):
        logic.verify_equation_record(nonfinite)


def test_universe_state_ai_log_round_trip_and_save(tmp_path):
    state = UniverseState(
        epoch=777,
        phase=7 / 12,
        state="stable_maxima",
        tensor_hash=sha256_hex("S_n"),
        resonance="Φ_n(θ)",
        deviation_Q=1.0e-9,
        note="deterministic fixture",
    )
    log = build_ai_log(state, timestamp=TIMESTAMP)
    again = build_ai_log(state, timestamp=TIMESTAMP)
    assert log["body_hash"] == again["body_hash"]
    assert log["package_id"] == "KINDRITHIA-AI-LOG-TRANSLATOR-1.0"
    assert log["epoch"] == 777
    assert log["timestamp"] == TIMESTAMP
    markdown = build_ai_markdown(log)
    assert "Kindrithia AI Log" in markdown
    assert log["body_hash"] in markdown
    assert "peer-reviewed" in markdown
    saved = save_ai_log(state, outdir=str(tmp_path), timestamp=TIMESTAMP)
    assert Path(saved["markdown"]).is_file()
    assert Path(saved["json"]).is_file()
    assert saved["hash"] == log["body_hash"]
    on_disk = json.loads(Path(saved["json"]).read_text(encoding="utf-8"))
    assert on_disk["body_hash"] == log["body_hash"]


def test_ai_log_hash_is_independent_of_pythonhashseed():
    script = (
        "from kindrithia_unified_pipeline import UniverseState, build_ai_log, sha256_hex;"
        "state = UniverseState(777, 7/12, 'stable_maxima', sha256_hex('S_n'), 'Φ_n(θ)', 1e-9, 'seed');"
        "print(build_ai_log(state, timestamp='2026-12-27T00:00:00')['body_hash'])"
    )
    hashes = []
    for seed in ("1", "2"):
        env = os.environ.copy()
        env["PYTHONHASHSEED"] = seed
        run = subprocess.run(
            [sys.executable, "-c", script],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )
        assert run.returncode == 0, run.stderr
        hashes.append(run.stdout.strip())
    assert hashes[0] == hashes[1]
    assert len(hashes[0]) == 64


def _assert_annotation_report(report, *, tier, target_id, hypothesis):
    markdown = report["markdown"]
    assert report["author"] == AUTHOR == "Tetsushi Sakagami"
    assert report["version"] == f"v{LABORATORY_VERSION}" == "v4.106"
    assert report["package_id"] == PACKAGE_ID
    assert report["target_id"] == target_id
    assert report["tier"] == tier
    assert report["banner"] == ANNOTATION_BANNER
    assert ANNOTATION_BANNER in markdown
    assert "Tetsushi Sakagami" in markdown
    assert "v4.106" in markdown
    assert PACKAGE_ID in markdown
    assert "[観測]" in markdown or "[仮説]" in markdown
    assert "[推論]" in markdown
    assert "[比喩（詩型）]" in markdown
    assert "physical_validity: NOT_VERIFIED" in markdown
    assert "査読済み論文ではなく" in markdown
    assert "最終的な物理理論でもありません" in markdown
    assert "0.81649658" in markdown
    assert "RESOLVED_INPUT_ERROR" in markdown
    assert report["physical_validity_established"] is False
    assert report["independent_replication"] is False
    assert report["peer_reviewed"] is False
    assert len(report["structural_sha256"]) == 64
    assert report["structural_sha256"] == report["ledger"]["hash"]
    assert report["ledger"]["peer_reviewed"] is False
    dumped = json.dumps(report, ensure_ascii=False, default=str)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    if hypothesis:
        assert report["epistemic_classification"] == "仮説"
        assert report["physical_validity"] == "NOT_VERIFIED"
        assert "physical_validity: NOT_VERIFIED for Tier 2–4" in markdown
    else:
        assert report["epistemic_classification"] == "観測・数値検算対象"
    value = report["record"]["canonical_value"]
    assert isinstance(value, str)
    assert "e" in value
    rebuilt = generate_equation_annotation_report(
        target_id if not str(target_id).startswith("lattice:") else None,
        lattice_index=None if not str(target_id).startswith("lattice:") else int(str(target_id).split(":", 1)[1]),
        timestamp=TIMESTAMP,
        num_points=200,
    )
    assert rebuilt["structural_sha256"] == report["structural_sha256"]
    assert rebuilt["markdown"] == markdown


@pytest.mark.parametrize("eq_id,tier", [
    ("eq1", 1),
    ("eq8", 1),
    ("eq9", 2),
    ("eq111", 2),
    ("eq112", 3),
    ("eq11111", 3),
])
def test_annotation_reports_for_catalog_tiers(eq_id, tier):
    report = generate_equation_annotation_report(eq_id, timestamp=TIMESTAMP, num_points=200)
    _assert_annotation_report(report, tier=tier, target_id=eq_id, hypothesis=tier > 1)
    if eq_id == "eq8":
        assert "c_bias" in report["markdown"]
    if tier == 3:
        assert "family_index" in report["markdown"] or "Family:" in report["markdown"]


@pytest.mark.parametrize("index", LATTICE_TARGETS)
def test_annotation_reports_for_lazy_lattice_indices(index):
    report = generate_equation_annotation_report(
        lattice_index=index,
        timestamp=TIMESTAMP,
        num_points=200,
    )
    _assert_annotation_report(
        report,
        tier=4,
        target_id=f"lattice:{index}",
        hypothesis=True,
    )
    assert report["materialization_mode"] == "LAZY_SYMBOLIC_BIGINT_BIJECTION"
    assert report["base11_id"]
    assert len(report["base11_id"]) == 111
    assert sum(report["family_histogram"].values()) == 111
    assert "LAZY_SYMBOLIC_BIGINT_BIJECTION" in report["markdown"]
    assert "11**111" in report["markdown"]
    mapped = generate_equation_annotation_report(
        {"lattice_index": index},
        timestamp=TIMESTAMP,
        num_points=200,
    )
    assert mapped["structural_sha256"] == report["structural_sha256"]


def test_equation_to_universe_state_covers_all_four_tiers():
    samples = [
        ("eq1", None, 1),
        ("eq9", None, 2),
        ("eq112", None, 3),
        (None, 0, 4),
    ]
    for eq_id, lattice_index, tier in samples:
        state = equation_to_universe_state(eq_id, lattice_index=lattice_index, num_points=200)
        assert isinstance(state, UniverseState)
        assert len(state.tensor_hash) == 64
        assert math.isfinite(state.phase)
        assert math.isfinite(state.deviation_Q)
        note = json.loads(state.note)
        assert note["tier"] == tier
        assert note["physical_validity"] == "NOT_VERIFIED"
        assert note["peer_reviewed"] is False
        log = build_ai_log(state, timestamp=TIMESTAMP)
        assert log["body_hash"]
        if tier > 1:
            assert note["epistemic_label"] == "仮説"


@pytest.mark.parametrize("bad", [True, False, "eq0", "eq11112", 0, 11112, 11 ** 55, "nope", 1.5])
def test_invalid_equation_ids_fail_closed(bad):
    with pytest.raises((TypeError, ValueError)):
        resolve_target(bad)
    with pytest.raises((TypeError, ValueError)):
        generate_equation_annotation_report(bad, timestamp=TIMESTAMP, num_points=200)


@pytest.mark.parametrize("bad", [True, False, -1, TOTAL_MODES, "0x10", "nope"])
def test_invalid_lattice_indices_fail_closed(bad):
    with pytest.raises((TypeError, ValueError)):
        resolve_target(lattice_index=bad)
    with pytest.raises((TypeError, ValueError)):
        generate_equation_annotation_report(lattice_index=bad, timestamp=TIMESTAMP, num_points=200)


def test_pipeline_execute_paper_and_ai_log_are_separable(tmp_path):
    pipeline = KindrithiaPipeline()
    papers = tmp_path / "papers"
    logs = tmp_path / "logs"
    refused = pipeline.execute_paper("no-pattern", "body", "eq8 residual", timestamp=TIMESTAMP, outdir=str(papers))
    assert "保存しませんでした" in refused
    saved = pipeline.execute_paper(
        "baseline memo",
        "structured note",
        "S_n residual 0 < Q < ε",
        timestamp=TIMESTAMP,
        outdir=str(papers),
    )
    assert "SHA-256" in saved
    assert (papers / "ledger.json").is_file()
    state = equation_to_universe_state("eq1", num_points=200)
    written = pipeline.execute_ai_log(state, timestamp=TIMESTAMP, outdir=str(logs))
    assert Path(written["json"]).is_file()
    publisher = KindrithiaPublisher()
    markdown = publisher.generate_markdown("Title", "Body", timestamp=TIMESTAMP)
    assert ANNOTATION_BANNER in markdown
    assert "peer-reviewed" in markdown


def test_canonical_float_avoids_raw_repr_and_zeros_tiny_remainders():
    assert canonical_float(1.0) == "1.000000000e+00"
    assert canonical_float(1e-16) == "0.000000000e+00"
    with pytest.raises(ValueError):
        canonical_float(True)
    with pytest.raises(ValueError):
        canonical_float(math.nan)


def test_cli_eq_lattice_and_ai_log(tmp_path):
    eq_run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "kindrithia_unified_pipeline.py"),
            "--eq",
            "1",
            "--timestamp",
            TIMESTAMP,
            "--points",
            "200",
            "--json",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert eq_run.returncode == 0, eq_run.stderr
    eq_payload = json.loads(eq_run.stdout)
    assert eq_payload["target_id"] == "eq1"
    assert eq_payload["version"] == "v4.106"

    lattice_run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "kindrithia_unified_pipeline.py"),
            "--lattice-index",
            "0",
            "--ai-log",
            "--timestamp",
            TIMESTAMP,
            "--points",
            "200",
            "--json",
            "--outdir",
            str(tmp_path),
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert lattice_run.returncode == 0, lattice_run.stderr
    lattice_payload = json.loads(lattice_run.stdout)
    assert lattice_payload["tier"] == 4
    assert lattice_payload["ai_log"]["body_hash"]
    assert (tmp_path / "annotation_lattice_0.md").is_file()

    bad = subprocess.run(
        [
            sys.executable,
            str(ROOT / "kindrithia_unified_pipeline.py"),
            "--eq",
            "0",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1
    assert "ERROR" in bad.stderr


def test_default_timestamp_keeps_report_hashes_stable():
    first = generate_equation_annotation_report("eq8", num_points=200)
    second = generate_equation_annotation_report("eq8", num_points=200)
    assert first["timestamp"] == DEFAULT_TIMESTAMP
    assert first["structural_sha256"] == second["structural_sha256"]
    assert first["markdown_sha256"] == second["markdown_sha256"]
