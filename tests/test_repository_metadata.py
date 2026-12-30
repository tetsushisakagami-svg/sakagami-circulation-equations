import json
from pathlib import Path

import valcuria_engine_v1_100 as valcuria
from sakagami_equations import CORE_VERSION
from sakagami_equations_extension import EXTENSION_VERSION
from sakagami_equations_v3_01 import VERSION as INTEGRATED_VERSION
from sakagami_core_validation_suite import SakagamiCoreValidator, ValidationConfig


ROOT = Path(__file__).resolve().parents[1]


def test_license_and_history_records_exist():
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text
    combined = "\n".join(
        (ROOT / name).read_text(encoding="utf-8")
        for name in ("README.md", "llms.txt", "machine_readable.json", "VERSIONS.md")
    )
    assert "0.81649658" in combined
    assert "RESOLVED_INPUT_ERROR" in combined
    assert "3.900" in combined
    assert "hpc_supercomputer_bridge.py" in combined
    assert "symbolic_verification.py" in combined
    assert "falsification_benchmark.py" in combined
    assert "precision_and_interval_audit.py" in combined
    assert "earth_1l_special_bridge.py" in combined
    assert "tetsushi_conjecture_detector.py" in combined
    assert "2.500" in combined
    assert "11111" in combined
    assert "11^111" in combined or "11**111" in combined
    assert "kindrithia_unified_pipeline.py" in combined


def test_machine_readable_matches_runtime_versions():
    data = json.loads((ROOT / "machine_readable.json").read_text(encoding="utf-8"))
    assert data["laboratory_version"] == "4.000"
    assert data["modules"]["earth_1l_special_bridge"]["file"] == "earth_1l_special_bridge.py"
    assert data["modules"]["earth_1l_special_bridge"]["version"] == "2.900"
    assert data["modules"]["symbolic_verification"]["file"] == "symbolic_verification.py"
    assert data["modules"]["symbolic_verification"]["version"] == "3.100"
    assert data["modules"]["falsification_benchmark"]["file"] == "falsification_benchmark.py"
    assert data["modules"]["falsification_benchmark"]["version"] == "3.300"
    assert data["verification"]["earth_1l_special_bridge_epistemic_label"] == "仮説"
    assert data["verification"]["falsification_scope"] == "FALSIFICATION_BOUND"
    assert data["verification"]["falsification_physical_validity"] == "NOT_VERIFIED"
    assert data["verification"]["symbolic_verification_scope"] == (
        "ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY"
    )
    assert data["verification"]["symbolic_verification_physical_validity"] == "NOT_VERIFIED"
    assert data["catalog_equations"] == 111
    assert data["catalog_11111_equations"] == 11111
    assert data["modules"]["catalog_111"]["file"] == "sakagami_equations_111.py"
    assert data["modules"]["catalog_11111"]["file"] == "sakagami_equations_11111.py"
    assert data["modules"]["catalog_11111"]["version"] == "2.400"
    assert data["modules"]["lattice_11_pow_111"]["file"] == "sakagami_equations_11_pow_111.py"
    assert data["modules"]["lattice_11_pow_111"]["version"] == "2.500"
    assert data["modules"]["kindrithia_unified_pipeline"]["file"] == "kindrithia_unified_pipeline.py"
    assert data["modules"]["kindrithia_unified_pipeline"]["version"] == "1.0"
    assert data["modules"]["tetsushi_conjecture_detector"]["file"] == "tetsushi_conjecture_detector.py"
    assert data["modules"]["tetsushi_conjecture_detector"]["version"] == "2.100"
    assert data["verification"]["tetsushi_conjecture_lattice_frontier_classes"] == 10
    assert data["verification"]["tetsushi_conjecture_lattice_4x_cardinality"] == str(4 * (11 ** 111))
    assert data["verification"]["tetsushi_conjecture_lattice_4x_epistemic_label"] == "仮説"
    assert data["verification"]["tetsushi_conjecture_lattice_4x_exhaustive_materialization"] is False
    assert data["lattice_11_pow_111_modes"] == str(11 ** 111)
    assert data["modules"]["core"]["version"] == CORE_VERSION
    assert data["modules"]["extension"]["version"] == EXTENSION_VERSION
    assert data["modules"]["integrated"]["version"] == INTEGRATED_VERSION
    assert data["modules"]["valcuria_engine"]["version"] == valcuria.VERSION
    assert data["verification"]["physical_validity_established"] is False
    assert data["verification"]["independent_replication"] is False
    assert data["verification"]["peer_reviewed"] is False
    assert data["history"][0]["value"] == 0.81649658


def test_no_word_joiner_python_filename():
    names = [path.name for path in ROOT.iterdir()]
    assert "sakagami_repulsive_gradient_casimir_simulator.py" in names
    assert not any("\u2060" in name for name in names)


def test_validation_suite_score_is_derived_from_checks():
    cfg = ValidationConfig(mesh_grid=(24, 24, 24), output_certificate=False)
    report = SakagamiCoreValidator(cfg).run_full_validation()
    assert report["version"] == "2.100"
    assert report["overall_status"] == "NUMERICAL_CHECKS_PASSED"
    assert report["passed_checks"] == report["total_checks"]
    assert report["overall_score"] == 100.0
    assert report["physical_validity"] == "NOT_PERFORMED"
    dumped = json.dumps(report, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    assert "ALL_GREEN" not in dumped
    assert "friction_coefficient" not in report
