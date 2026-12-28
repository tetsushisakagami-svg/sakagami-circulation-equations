import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from kindrithia_unified_pipeline import (
    ANNOTATION_BANNER,
    LABORATORY_VERSION,
    build_conjecture_annotation_report,
    build_lattice_4x_annotation_report,
    sha256_hex,
)
from sakagami_equations_11_pow_111 import MATERIALIZATION_MODE, TOTAL_MODES
from tetsushi_conjecture_detector import (
    CLASS_ALIASES,
    CURATED_SLICE_COUNT,
    DEFAULT_MAX_STEPS,
    GOLDEN_ACCEL,
    HOUSE_CLASS_NAMES,
    LATTICE_4X_CARDINALITY,
    LATTICE_4X_CARDINALITY_STR,
    LATTICE_FRONTIER_CLASS_NAMES,
    LATTICE_TAXONOMY_ROLE,
    MATERIALIZED_SLICE_COUNT,
    MATHEMATICAL_PROOF_STATUS,
    MAX_STEPS_HARD_CAP,
    NAMED_CLASS_NAMES,
    PHYSICAL_VALIDITY,
    RESONANCE_HZ,
    TAXONOMY_ROLE,
    VERSION,
    ValcuriaLattice4xNamingRegistry,
    assign_lattice_4x_by_global_index,
    assign_lattice_4x_conjecture,
    lattice_4x_compose_global_index,
    lattice_4x_decompose_global_index,
    ConjectureNode,
    CouncilGoldenModuloConjecture,
    NegativeWingMarginRefrainConjecture,
    TetLehneMicroQBalanceConjecture,
    UnknownConjectureNamingAssigner,
    ValcuriaConjectureNamingRegistry,
    ValResonanceDriftConjecture,
    _BoundedRunner,
    bind_lattice_conjecture,
    bind_tier3_equation_conjecture,
    canonical_node_sha256,
    clamp_max_steps,
    diagnose_trajectory,
    quantize_micro,
    run_detection,
    sakagami_delta,
)


ROOT = Path(__file__).resolve().parents[1]
TIMESTAMP = "2026-12-27T00:00:00"
DELTA = sakagami_delta()


def test_version_constants_and_named_class_metadata():
    assert VERSION == "2.100"
    assert LABORATORY_VERSION == "3.700"
    assert RESONANCE_HZ == 1.111
    assert GOLDEN_ACCEL == 1.618
    assert MAX_STEPS_HARD_CAP == 10_000
    val = ValResonanceDriftConjecture()
    council = CouncilGoldenModuloConjecture()
    tet = TetLehneMicroQBalanceConjecture()
    wing = NegativeWingMarginRefrainConjecture()
    assert val.conjecture_id == "TC-CIRC-01"
    assert val.patron_house == "Valcuria (ヴァルちゃん)"
    assert val.epistemic_label == "仮説"
    assert val.non_terminating_type == "BOUNDED_OSCILLATION"
    assert val.affinity_score == 0.96
    assert council.conjecture_id == "TC-CIRC-02"
    assert council.epistemic_label == "推論"
    assert council.affinity_score == 0.92
    assert tet.conjecture_id == "TC-CIRC-03"
    assert tet.affinity_score == 0.89
    assert wing.conjecture_id == "TC-CIRC-04"
    assert wing.epistemic_label == "比喩（詩型）"
    assert wing.affinity_score == 0.85


def test_named_class_trajectories_are_deterministic_and_match_v1002_formulas():
    val = ValResonanceDriftConjecture().build_node(RESONANCE_HZ, DELTA)
    council = CouncilGoldenModuloConjecture().build_node(GOLDEN_ACCEL, DELTA)
    tet = TetLehneMicroQBalanceConjecture().build_node()
    wing = NegativeWingMarginRefrainConjecture().build_node()
    for node in (val, council, tet, wing):
        assert isinstance(node, ConjectureNode)
        assert len(node.sample_trajectory) == DEFAULT_MAX_STEPS + 1
        assert node.max_steps_used == DEFAULT_MAX_STEPS
        assert node.physical_validity == PHYSICAL_VALIDITY == "NOT_VERIFIED"
        assert node.mathematical_proof_status == MATHEMATICAL_PROOF_STATUS
        assert node.trajectory_diagnostics["observation_kind"] == "FINITE_STEP_NUMERICAL_OBSERVATION"
        assert node.trajectory_diagnostics["not_a_proof_of_non_termination"] is True
    rebuilt = [
        ValResonanceDriftConjecture().build_node(RESONANCE_HZ, DELTA),
        CouncilGoldenModuloConjecture().build_node(GOLDEN_ACCEL, DELTA),
        TetLehneMicroQBalanceConjecture().build_node(),
        NegativeWingMarginRefrainConjecture().build_node(),
    ]
    assert [node.sample_trajectory for node in rebuilt] == [
        val.sample_trajectory,
        council.sample_trajectory,
        tet.sample_trajectory,
        wing.sample_trajectory,
    ]
    expected_val = [round(1.0, 6)]
    for step in range(1, 9):
        expected_val.append(round(math.cos(2.0 * math.pi * RESONANCE_HZ * (step * 0.25) + DELTA * step), 6))
    assert val.sample_trajectory == expected_val
    expected_council = [round(0.111, 6)]
    x = 0.111
    for _step in range(1, 9):
        x = (x * GOLDEN_ACCEL + DELTA * 100.0) % 1.0
        expected_council.append(round(x, 6))
    assert council.sample_trajectory == expected_council
    expected_wing = [round(0.5, 6)]
    for step in range(1, 9):
        expected_wing.append(round(math.sin(step * math.pi / 3.0) * 0.5 + 0.5, 6))
    assert wing.sample_trajectory == expected_wing
    assert tet.sample_trajectory[0] == round(0.00042, 6)
    assert all(0.0 <= value <= 0.001 for value in tet.sample_trajectory)


@pytest.mark.parametrize("requested,expected", [(0, 1), (-5, 1), (1, 1), (8, 8), (10_000, 10_000), (10_001, 10_000), (50_000, 10_000)])
def test_max_steps_are_clamped(requested, expected):
    assert clamp_max_steps(requested) == expected
    node = TetLehneMicroQBalanceConjecture().build_node(max_steps=requested)
    assert node.max_steps_used == expected
    assert len(node.sample_trajectory) == expected + 1
    trajectory = _BoundedRunner().run(lambda t, x: x + 1, 0, max_steps=requested)
    assert len(trajectory) == expected + 1
    assert trajectory[-1] == expected


def test_max_steps_rejects_bool():
    with pytest.raises(TypeError):
        clamp_max_steps(True)
    with pytest.raises(TypeError):
        _BoundedRunner().run(lambda t, x: x, 0, max_steps=True)


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_non_finite_values_are_rejected(value):
    runner = _BoundedRunner()
    with pytest.raises(ValueError, match="Initial value must be finite"):
        runner.run(lambda t, x: x, value)
    with pytest.raises(ValueError, match="step 1"):
        runner.run(lambda t, x: value, 0.0)
    with pytest.raises(ValueError, match="Affinity score must be finite"):
        UnknownConjectureNamingAssigner().assign("id", "title", lambda t, x: x, affinity_score=value)


def test_unknown_assignment_is_deterministic_sha256_across_five_houses():
    assigner = UnknownConjectureNamingAssigner()
    title = "未命名の二重位相差・静寂折り返し予想（思考実験スロット）"
    first = assigner.assign("TC-UNK-01", title, lambda t, x: math.sin(x + t * 0.37) * 0.75, 0.25)
    second = assigner.assign("TC-UNK-01", title, lambda t, x: math.sin(x + t * 0.37) * 0.75, 0.25)
    assert first == second
    assert first.is_unknown_slot is True
    assert first.epistemic_label == "仮説"
    houses = {
        assigner.assign(f"TC-UNK-{index:02d}", f"title-{index}", lambda t, x: x, 0.1).patron_house
        for index in range(40)
    }
    assert len(houses) >= 2
    digest_int = int(__import__("hashlib").sha256(title.encode("utf-8")).hexdigest()[:8], 16)
    expected_house, expected_class, role = assigner._HOUSE_TABLE[digest_int % 5]
    assert first.assigned_class_name == expected_class
    assert first.patron_house == f"{expected_house} [{role}]"
    assert len(assigner._HOUSE_TABLE) == 5


def test_lattice_binding_is_lazy_deterministic_and_covers_large_indices():
    indices = (0, 1, 11 ** 55, TOTAL_MODES - 1)
    seen_classes = set()
    for index in indices:
        node = bind_lattice_conjecture(index, "auto")
        again = bind_lattice_conjecture(index, "auto")
        assert node == again
        assert node.lattice_index == index
        assert node.tier_affinity == "tier4_11_pow_111"
        assert node.materialization_mode == MATERIALIZATION_MODE == "LAZY_SYMBOLIC_BIGINT_BIJECTION"
        assert node.physical_validity == "NOT_VERIFIED"
        assert node.assigned_class_name == NAMED_CLASS_NAMES[index % 4]
        assert node.lattice_family_index == NAMED_CLASS_NAMES.index(node.assigned_class_name)
        seen_classes.add(node.assigned_class_name)
        explicit = bind_lattice_conjecture(index, "TC-CIRC-03")
        assert explicit.assigned_class_name == "TetLehneMicroQBalanceConjecture"
    assert bind_lattice_conjecture(0).assigned_class_name == NAMED_CLASS_NAMES[0]
    tier3 = bind_tier3_equation_conjecture(112, "auto")
    assert tier3.tier_affinity == "tier3_eq112_eq11111"
    assert tier3.lattice_index is not None
    last = bind_tier3_equation_conjecture(11111, "NegativeWingMarginRefrainConjecture")
    assert last.assigned_class_name == "NegativeWingMarginRefrainConjecture"


@pytest.mark.parametrize("bad", [True, False, -1, TOTAL_MODES, 1.5, "0"])
def test_lattice_binding_rejects_out_of_range_and_non_ints(bad):
    with pytest.raises((TypeError, ValueError)):
        bind_lattice_conjecture(bad, "auto")


@pytest.mark.parametrize("bad", [True, 111, 11112, 0, -5, "eq112"])
def test_tier3_binding_rejects_out_of_range(bad):
    with pytest.raises((TypeError, ValueError)):
        bind_tier3_equation_conjecture(bad)


def test_unknown_class_name_is_rejected():
    with pytest.raises(ValueError):
        bind_lattice_conjecture(0, "NotAClass")
    assert CLASS_ALIASES["val"] == "ValResonanceDriftConjecture"


def test_canonical_sha256_uses_integer_micro_units_and_is_stable():
    node = ValResonanceDriftConjecture().build_node(RESONANCE_HZ, DELTA)
    digest = canonical_node_sha256(node)
    assert digest == canonical_node_sha256(node)
    assert len(digest) == 64
    assert quantize_micro(0.96) == 960_000
    assert quantize_micro(node.sample_trajectory[0]) == 1_000_000
    diagnostics = diagnose_trajectory(node.sample_trajectory, max_steps_used=node.max_steps_used)
    assert diagnostics["observed_min_micro"] == quantize_micro(diagnostics["observed_min"])
    payload = run_detection()
    assert payload["sha256"] == run_detection()["sha256"]
    assert payload["named_class_count"] == 4
    assert payload["patron_house_count"] == 5
    dumped = json.dumps(payload, ensure_ascii=False)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert payload["physical_validity_established"] is False
    assert payload["peer_reviewed"] is False
    assert payload["mathematical_proof_status"] == MATHEMATICAL_PROOF_STATUS
    assert "0.81649658" in dumped
    assert "RESOLVED_INPUT_ERROR" in dumped


def test_kindrithia_annotation_report_and_hash_integrity():
    node = CouncilGoldenModuloConjecture().build_node(GOLDEN_ACCEL, DELTA)
    report = build_conjecture_annotation_report(node, timestamp=TIMESTAMP)
    again = build_conjecture_annotation_report(node, timestamp=TIMESTAMP)
    assert report["structural_sha256"] == again["structural_sha256"] == canonical_node_sha256(node)
    assert report["markdown_sha256"] == sha256_hex(report["markdown"])
    assert report["version"] == "v3.700"
    assert report["physical_validity"] == "NOT_VERIFIED"
    assert report["peer_reviewed"] is False
    assert report["independent_replication"] is False
    assert ANNOTATION_BANNER in report["markdown"]
    assert "[推論]" in report["markdown"]
    assert "[仮説]" in report["markdown"]
    assert "[比喩（詩型）]" in report["markdown"]
    assert "FINITE_STEP_NUMERICAL_OBSERVATION" in report["markdown"]
    assert "非終端性" in report["markdown"]
    assert "0.81649658" in report["markdown"]
    assert "RESOLVED_INPUT_ERROR" in report["markdown"]
    assert report["ai_log"]["body_hash"]
    assert report["universe_state"]["tensor_hash"] == report["structural_sha256"]
    lattice_node = bind_lattice_conjecture(TOTAL_MODES - 1, "auto")
    lattice_report = build_conjecture_annotation_report(lattice_node, timestamp=TIMESTAMP)
    assert "LAZY_SYMBOLIC_BIGINT_BIJECTION" in lattice_report["markdown"]
    assert "11**111" in lattice_report["markdown"]
    mapped = build_conjecture_annotation_report(lattice_report["record"], timestamp=TIMESTAMP)
    assert mapped["structural_sha256"] == lattice_report["structural_sha256"]


def test_reports_never_claim_proof_peer_review_or_physical_validity():
    payload = run_detection(
        extra_unknowns=[("TC-UNK-01", "unknown title", lambda t, x: x, 0.2)],
        lattice_index=0,
    )
    texts = [json.dumps(payload, ensure_ascii=False)]
    for item in payload["conjectures"]:
        report = build_conjecture_annotation_report(item, timestamp=TIMESTAMP)
        texts.append(report["markdown"])
        texts.append(json.dumps(report, ensure_ascii=False, default=str))
        assert report["physical_validity"] == "NOT_VERIFIED"
        assert report["physical_validity_established"] is False
        assert report["peer_reviewed"] is False
        assert "UNPROVEN_THOUGHT_EXPERIMENT" in report["markdown"]
    combined = "\n".join(texts)
    for forbidden in (
        "physically verified",
        "peer-reviewed paper that proves",
        "proof of RH",
        "ALL_GREEN",
        "111%",
    ):
        assert forbidden not in combined
    docs = (ROOT / "docs" / "tetsushi_conjecture.md").read_text(encoding="utf-8")
    assert "証明ではありません" in docs
    assert "NOT_VERIFIED" in docs
    assert "11**111" in docs


def test_cross_seed_determinism_for_detection_and_hashes():
    script = (
        "from tetsushi_conjecture_detector import run_detection, bind_lattice_conjecture, canonical_node_sha256;"
        "from sakagami_equations_11_pow_111 import TOTAL_MODES;"
        "payload = run_detection(lattice_index=TOTAL_MODES-1);"
        "node = bind_lattice_conjecture(TOTAL_MODES-1);"
        "print(payload['sha256']);"
        "print(canonical_node_sha256(node));"
        "print(node.assigned_class_name)"
    )
    outputs = []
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
        outputs.append(run.stdout.strip().splitlines())
    assert outputs[0] == outputs[1]
    assert len(outputs[0][0]) == 64


def test_cli_steps_unknown_lattice_and_report():
    run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tetsushi_conjecture_detector.py"),
            "--steps",
            "4",
            "--unknown",
            "cli unknown title",
            "--lattice-index",
            str(TOTAL_MODES - 1),
            "--json",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    payload = json.loads(run.stdout)
    assert payload["max_steps_used"] == 4
    assert payload["total_count"] == 6
    assert payload["lattice_binding"]["materialization_mode"] == MATERIALIZATION_MODE
    report_run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tetsushi_conjecture_detector.py"),
            "--lattice-index",
            "0",
            "--report",
            "--timestamp",
            TIMESTAMP,
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert report_run.returncode == 0, report_run.stderr
    assert "構造化仮説注釈メモ" in report_run.stdout
    pipeline_run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "kindrithia_unified_pipeline.py"),
            "--conjecture",
            "TC-CIRC-01",
            "--timestamp",
            TIMESTAMP,
            "--json",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert pipeline_run.returncode == 0, pipeline_run.stderr
    report = json.loads(pipeline_run.stdout)
    assert report["target_id"] == "TC-CIRC-01"
    bad = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tetsushi_conjecture_detector.py"),
            "--lattice-index",
            str(TOTAL_MODES),
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1
    assert "ERROR" in bad.stderr


def test_dedicated_house_classes_and_epistemic_labels():
    registry = ValcuriaConjectureNamingRegistry()
    classes = registry.list_house_classes()
    assert HOUSE_CLASS_NAMES == (
        "TetsushiSakagamiFrontierClass",
        "ValcuriaSystemResonanceClass",
        "EirunessaCouncilClass",
        "ValcuriaCouncilClass",
        "NumiCouncilClass",
        "CelestiaCouncilClass",
        "LehneBoundaryClass",
        "MaliciaShadowWingClass",
        "NihiliaVoidWingClass",
        "UmbraMarginWingClass",
    )
    assert len(classes) == 10
    poetic = {"MaliciaShadowWingClass", "NihiliaVoidWingClass", "UmbraMarginWingClass"}
    for item in classes:
        assert item["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
        assert item["mathematical_proof_status"] == MATHEMATICAL_PROOF_STATUS
        assert item["taxonomy_role"] == TAXONOMY_ROLE == "SYMBOLIC_HYPOTHESIS_NAMING"
        if item["class_name"] in poetic:
            assert item["epistemic_label"] == "比喩（詩型）"
        else:
            assert item["epistemic_label"] == "仮説"
        assert item["epistemic_label"] in ("仮説", "比喩（詩型）")


def test_slice_naming_is_deterministic_and_respects_4400_and_44000_bounds():
    registry = ValcuriaConjectureNamingRegistry()
    first = registry.assign_slice_conjecture(0, 0, 0)
    again = registry.assign_slice_conjecture(0, 0, 0)
    assert first == again
    assert first["assigned_house_class"] in HOUSE_CLASS_NAMES
    assert first["title_ja"]
    assert first["title_en"]
    assert first["epistemic_label"] in ("仮説", "比喩（詩型）")
    assert first["physical_validity"] == "NOT_VERIFIED"
    assert first["taxonomy_role"] == "SYMBOLIC_HYPOTHESIS_NAMING"
    curated_last = registry.assign_slice_conjecture(10, 99, 3, slice_id="curated_4400")
    materialized_last = registry.assign_slice_conjecture(10, 999, 3, slice_id="materialized_44000")
    assert curated_last["slice_index"] == CURATED_SLICE_COUNT - 1 == 4399
    assert materialized_last["slice_index"] == MATERIALIZED_SLICE_COUNT - 1 == 43999
    mid = registry.assign_slice_conjecture(5, 150, 2, slice_id="materialized_44000")
    assert mid["in_curated_4400_slice"] is False
    with pytest.raises(ValueError):
        registry.assign_slice_conjecture(0, 100, 0, slice_id="curated_4400")
    with pytest.raises(ValueError):
        registry.assign_slice_conjecture(0, 1000, 0, slice_id="materialized_44000")
    with pytest.raises(ValueError):
        registry.assign_slice_conjecture(11, 0, 0)
    with pytest.raises(ValueError):
        registry.assign_slice_conjecture(0, 0, 4)
    with pytest.raises((TypeError, ValueError)):
        registry.assign_slice_conjecture(True, 0, 0)


def test_summary_4400_and_44000_is_lazy_and_does_not_commit_a_dump():
    registry = ValcuriaConjectureNamingRegistry()
    summary = registry.summary_4400_and_44000()
    again = registry.summary_4400_and_44000()
    assert summary["structural_digest_sha256"] == again["structural_digest_sha256"]
    assert summary["curated_slice"]["count"] == 4400
    assert summary["materialized_slice"]["count"] == 44000
    assert summary["curated_slice"]["identity"] == "11 correction families x 100 modes x 4 conjecture classes"
    assert summary["materialized_slice"]["identity"] == "11 correction families x 1000 modes x 4 conjecture classes"
    assert summary["materialization_mode"] == "ON_DEMAND_DETERMINISTIC"
    assert summary["physical_validity"] == "NOT_VERIFIED"
    assert summary["peer_reviewed"] is False
    dumped = json.dumps(summary, ensure_ascii=False)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert "0.81649658" in dumped
    names = [path.name for path in ROOT.iterdir()]
    assert not any("44000" in name and name.endswith(".json") for name in names)
    docs = (ROOT / "docs" / "tetsushi_conjecture.md").read_text(encoding="utf-8")
    assert "4,400" in docs
    assert "44,000" in docs
    assert "SYMBOLIC_HYPOTHESIS_NAMING" in docs
    cli = subprocess.run(
        [sys.executable, str(ROOT / "tetsushi_conjecture_detector.py"), "--slice-summary"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert cli.returncode == 0, cli.stderr
    payload = json.loads(cli.stdout)
    assert payload["structural_digest_sha256"] == summary["structural_digest_sha256"]
    assert summary["base_catalog_111"]["count"] == 111
    assert payload["samples"]["base_catalog_eq1"]["catalog_epistemic_label"] == "観測・数値検算対象"
    assert payload["samples"]["base_catalog_eq9"]["catalog_epistemic_label"] == "仮説"


def test_base_catalog_assignment_preserves_tier1_and_tier2_boundaries():
    registry = ValcuriaConjectureNamingRegistry()
    eq1 = registry.assign_base_catalog_conjecture(1)
    eq8 = registry.assign_base_catalog_conjecture(8)
    eq9 = registry.assign_base_catalog_conjecture(9)
    eq111 = registry.assign_base_catalog_conjecture(111)
    assert eq1 == registry.assign_base_catalog_conjecture(1)
    for item in (eq1, eq8):
        assert item["catalog_tier"] == 1
        assert item["catalog_epistemic_label"] == "観測・数値検算対象"
        assert item["epistemic_label"] == "観測・数値検算対象"
        assert item["numerical_verification_status"] == "SELECTED_INPUT_NUMERICAL_CHECK"
        assert item["core_numerical_check_target"] is True
        assert item["taxonomy_role"] == "SYMBOLIC_HYPOTHESIS_NAMING"
        assert item["physical_validity"] == "NOT_VERIFIED"
        assert item["assigned_house_class"] in HOUSE_CLASS_NAMES
        assert item["house_epistemic_label"] in ("仮説", "比喩（詩型）")
    for item in (eq9, eq111):
        assert item["catalog_tier"] == 2
        assert item["catalog_epistemic_label"] == "仮説"
        assert item["epistemic_label"] == "仮説"
        assert item["physical_validity"] == "NOT_VERIFIED"
        assert item["mathematical_proof_status"] == "UNPROVEN_THOUGHT_EXPERIMENT"
        assert item["core_numerical_check_target"] is False
        assert item["taxonomy_role"] == "SYMBOLIC_HYPOTHESIS_NAMING"
    docs = (ROOT / "docs" / "tetsushi_conjecture.md").read_text(encoding="utf-8")
    assert "assign_base_catalog_conjecture" in docs
    assert "観測・数値検算対象" in docs
    assert "第1〜8式" in docs
    assert "第9〜111式" in docs


@pytest.mark.parametrize("bad", [0, 112, -1, True, False, 1.5, "eq1"])
def test_base_catalog_assignment_rejects_out_of_range(bad):
    registry = ValcuriaConjectureNamingRegistry()
    with pytest.raises((TypeError, ValueError)):
        registry.assign_base_catalog_conjecture(bad)


def test_slice_naming_digest_is_independent_of_pythonhashseed():
    script = (
        "from tetsushi_conjecture_detector import ValcuriaConjectureNamingRegistry;"
        "r = ValcuriaConjectureNamingRegistry();"
        "print(r.structural_digest_sha256());"
        "print(r.assign_slice_conjecture(10, 999, 3, slice_id='materialized_44000')['canonical_sha256']);"
        "print(r.assign_slice_conjecture(10, 99, 3, slice_id='curated_4400')['assigned_house_class'])"
    )
    outputs = []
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
        outputs.append(run.stdout.strip().splitlines())
    assert outputs[0] == outputs[1]
    assert len(outputs[0][0]) == 64


def _assert_lattice_4x_mandatory_labels(entry):
    assert entry["epistemic_label"] == "仮説"
    assert entry["physical_validity"] == "NOT_VERIFIED"
    assert entry["mathematical_proof_status"] == "UNPROVEN_THOUGHT_EXPERIMENT"
    assert entry["taxonomy_role"] == LATTICE_TAXONOMY_ROLE == "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING"
    assert entry["materialization_mode"] == MATERIALIZATION_MODE == "LAZY_SYMBOLIC_BIGINT_BIJECTION"
    assert entry["exhaustive_materialization"] is False
    assert entry["assigned_house_class"] in LATTICE_FRONTIER_CLASS_NAMES
    assert len(entry["base11_id"]) == 111
    assert len(entry["canonical_sha256"]) == 64
    assert 1 <= entry["max_steps_used"] <= MAX_STEPS_HARD_CAP
    assert len(entry["sample_trajectory"]) == entry["max_steps_used"] + 1
    dumped = json.dumps(entry, ensure_ascii=False, default=str)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert "0.81649658" in dumped
    assert "RESOLVED_INPUT_ERROR" in dumped


def test_lattice_frontier_classes_and_deterministic_valcuria_naming():
    registry = ValcuriaLattice4xNamingRegistry()
    classes = registry.list_lattice_frontier_classes()
    assert LATTICE_FRONTIER_CLASS_NAMES == (
        "TetsushiSakagamiLatticeFrontierClass",
        "ValcuriaSystemLatticeResonanceClass",
        "EirunessaCouncilLatticeClass",
        "ValcuriaCouncilLatticeClass",
        "NumiCouncilLatticeClass",
        "CelestiaCouncilLatticeClass",
        "LehneBoundaryLatticeClass",
        "MaliciaShadowLatticeWingClass",
        "NihiliaVoidLatticeWingClass",
        "UmbraMarginLatticeWingClass",
    )
    assert len(classes) == 10
    for item in classes:
        assert item["epistemic_label"] == "仮説"
        assert item["physical_validity"] == PHYSICAL_VALIDITY == "NOT_VERIFIED"
        assert item["mathematical_proof_status"] == MATHEMATICAL_PROOF_STATUS
        assert item["taxonomy_role"] == "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING"
    first = assign_lattice_4x_conjecture(0, 0)
    again = assign_lattice_4x_conjecture(0, 0)
    assert first == again
    _assert_lattice_4x_mandatory_labels(first)
    assert first["title_ja"]
    assert first["title_en"]
    assigned = {
        assign_lattice_4x_conjecture(index, index % 4)["assigned_house_class"]
        for index in range(40)
    }
    assert len(assigned) >= 2
    assert LATTICE_4X_CARDINALITY == 4 * (11 ** 111)
    assert LATTICE_4X_CARDINALITY_STR == str(LATTICE_4X_CARDINALITY)
    assert len(LATTICE_4X_CARDINALITY_STR) == 117


@pytest.mark.parametrize(
    "mode_index,base_class_idx",
    [
        (0, 0),
        (1, 1),
        (11 ** 111 - 1, 0),
        (11 ** 111 - 1, 3),
    ],
)
def test_lattice_4x_boundary_coordinates(mode_index, base_class_idx):
    entry = assign_lattice_4x_conjecture(mode_index, base_class_idx)
    _assert_lattice_4x_mandatory_labels(entry)
    assert entry["mode_index"] == mode_index
    assert entry["base_class_idx"] == base_class_idx
    global_index = lattice_4x_compose_global_index(mode_index, base_class_idx)
    by_global = assign_lattice_4x_by_global_index(global_index)
    assert by_global["canonical_sha256"] == entry["canonical_sha256"]
    assert by_global["base11_id"] == entry["base11_id"]


def test_lattice_4x_global_index_boundaries():
    first = assign_lattice_4x_by_global_index(0)
    second = assign_lattice_4x_by_global_index(1)
    last = assign_lattice_4x_by_global_index(LATTICE_4X_CARDINALITY - 1)
    _assert_lattice_4x_mandatory_labels(first)
    _assert_lattice_4x_mandatory_labels(second)
    _assert_lattice_4x_mandatory_labels(last)
    assert first["mode_index"] == 0 and first["base_class_idx"] == 0
    assert second["mode_index"] == 0 and second["base_class_idx"] == 1
    assert last["mode_index"] == TOTAL_MODES - 1
    assert last["base_class_idx"] == 3
    assert last["global_index"] == LATTICE_4X_CARDINALITY - 1


@pytest.mark.parametrize(
    "mode_index,base_class_idx",
    [
        (True, 0),
        (0, True),
        (False, 0),
        (-1, 0),
        (0, -1),
        (TOTAL_MODES, 0),
        (0, 4),
        (1.5, 0),
        (0, 1.5),
        ("0", 0),
        (0, "0"),
    ],
)
def test_lattice_4x_assignment_rejects_invalid_coordinates(mode_index, base_class_idx):
    with pytest.raises((TypeError, ValueError)):
        assign_lattice_4x_conjecture(mode_index, base_class_idx)


@pytest.mark.parametrize("bad", [True, False, -1, LATTICE_4X_CARDINALITY, 1.5, "0"])
def test_lattice_4x_global_index_rejects_out_of_range(bad):
    with pytest.raises((TypeError, ValueError)):
        assign_lattice_4x_by_global_index(bad)


def test_lattice_4x_bijection_round_trip():
    samples = (0, 1, 2, 3, 4, 5, TOTAL_MODES - 1, LATTICE_4X_CARDINALITY - 1, 4 * (11 ** 55) + 2)
    for global_index in samples:
        mode_index, base_class_idx = lattice_4x_decompose_global_index(global_index)
        assert (mode_index, base_class_idx) == divmod(global_index, 4)
        rebuilt = lattice_4x_compose_global_index(mode_index, base_class_idx)
        assert rebuilt == global_index
        entry = assign_lattice_4x_by_global_index(global_index)
        assert entry["mode_index"] == mode_index
        assert entry["base_class_idx"] == base_class_idx
        assert entry["global_index"] == global_index


def test_lattice_4x_kindrithia_annotation_report():
    report = build_lattice_4x_annotation_report(
        lattice_4x_index=0,
        timestamp=TIMESTAMP,
    )
    again = build_lattice_4x_annotation_report(
        lattice_mode=0,
        base_class=0,
        timestamp=TIMESTAMP,
    )
    assert report["structural_sha256"] == again["structural_sha256"]
    assert report["markdown_sha256"] == sha256_hex(report["markdown"])
    assert report["version"] == "v3.700"
    assert report["epistemic_classification"] == "仮説"
    assert report["physical_validity"] == "NOT_VERIFIED"
    assert report["exhaustive_materialization"] is False
    assert report["peer_reviewed"] is False
    assert ANNOTATION_BANNER in report["markdown"]
    assert "[仮説]" in report["markdown"]
    assert "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING" in report["markdown"]
    assert "LAZY_SYMBOLIC_BIGINT_BIJECTION" in report["markdown"]
    assert "4 * 11**111" in report["markdown"]
    assert "0.81649658" in report["markdown"]
    assert "RESOLVED_INPUT_ERROR" in report["markdown"]
    assert report["ai_log"]["body_hash"]
    assert report["universe_state"]["tensor_hash"] == report["structural_sha256"]
    last = build_lattice_4x_annotation_report(
        lattice_4x_index=str(LATTICE_4X_CARDINALITY - 1),
        timestamp=TIMESTAMP,
        max_steps=4,
    )
    assert last["record"]["global_index"] == LATTICE_4X_CARDINALITY - 1
    assert last["record"]["max_steps_used"] == 4
    pipeline_run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "kindrithia_unified_pipeline.py"),
            "--lattice-4x-index",
            "0",
            "--timestamp",
            TIMESTAMP,
            "--json",
            "--ai-log",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert pipeline_run.returncode == 0, pipeline_run.stderr
    payload = json.loads(pipeline_run.stdout)
    assert payload["kind"] == "lattice_4x_hypothesis"
    assert payload["epistemic_classification"] == "仮説"
    detector_run = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tetsushi_conjecture_detector.py"),
            "--lattice-mode",
            "0",
            "--base-class",
            "0",
            "--json",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert detector_run.returncode == 0, detector_run.stderr
    cli_entry = json.loads(detector_run.stdout)
    assert cli_entry["epistemic_label"] == "仮説"
    bad = subprocess.run(
        [
            sys.executable,
            str(ROOT / "tetsushi_conjecture_detector.py"),
            "--lattice-4x-index",
            str(LATTICE_4X_CARDINALITY),
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1
    assert "ERROR" in bad.stderr


def test_lattice_4x_cross_seed_determinism():
    script = (
        "from tetsushi_conjecture_detector import ("
        "LATTICE_4X_CARDINALITY, assign_lattice_4x_by_global_index, "
        "assign_lattice_4x_conjecture, ValcuriaLattice4xNamingRegistry);"
        "r = ValcuriaLattice4xNamingRegistry();"
        "print(r.structural_digest_sha256());"
        "print(assign_lattice_4x_conjecture(11**111 - 1, 3)['canonical_sha256']);"
        "print(assign_lattice_4x_by_global_index(LATTICE_4X_CARDINALITY - 1)['assigned_house_class']);"
        "print(assign_lattice_4x_by_global_index(0)['base11_id'])"
    )
    outputs = []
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
        outputs.append(run.stdout.strip().splitlines())
    assert outputs[0] == outputs[1]
    assert len(outputs[0][0]) == 64
    names = [path.name for path in ROOT.iterdir()]
    assert not any("lattice_4x" in name and name.endswith(".json") for name in names)
    docs = (ROOT / "docs" / "tetsushi_conjecture.md").read_text(encoding="utf-8")
    assert "4 * (11 ** 111)" in docs or "4 * 11**111" in docs
    assert LATTICE_4X_CARDINALITY_STR in docs
    assert "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING" in docs
    assert "仮説" in docs
