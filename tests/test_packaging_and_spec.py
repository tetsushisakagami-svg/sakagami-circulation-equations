"""Packaging metadata and MATH_SPEC.md checks for laboratory v4.102."""

from __future__ import annotations

import importlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
MATH_SPEC = ROOT / "MATH_SPEC.md"

BRIDGE_IDS = (
    "sr_lorentz_gamma",
    "sr_energy_momentum",
    "sr_proper_time",
    "sr_velocity_addition",
    "sr_doppler",
    "gr_schwarzschild_horizon",
    "thermo_entropy_dissipation",
    "quantum_heisenberg",
    "em_maxwell_lorentz",
)

CONSOLE_SCRIPTS = {
    "sakagami-bridge": "earth_1l_special_bridge:main",
    "sakagami-hpc": "hpc_supercomputer_bridge:main",
    "sakagami-symbolic": "symbolic_verification:main",
    "sakagami-falsification": "falsification_benchmark:main",
    "sakagami-precision": "precision_and_interval_audit:main",
    "sakagami-property-harness": "property_scale_harness:main",
    "sakagami-sharded-invariants": "sharded_invariant_scale:main",
    "sakagami-c99-sharded-audit": "c99_sharded_audit_bridge:main",
    "sakagami-scaling-recipe": "scaling_recipe_bridge:main",
    "sakagami-equation-bridge": "equation_physics_bridge:main",
}


def _load_toml(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    try:
        import tomllib
    except ImportError:  # Python 3.10
        try:
            import tomli as tomllib  # type: ignore[no-redef]
        except ImportError:
            return _parse_pyproject_fallback(text)
    return tomllib.loads(text)


def _parse_pyproject_fallback(text: str) -> dict:
    """Minimal parser for the keys this test needs on Python 3.10 without tomli."""

    def _quoted(pattern: str) -> str:
        match = re.search(pattern, text, flags=re.MULTILINE)
        assert match, pattern
        return match.group(1)

    extras: dict[str, list[str]] = {}
    extras_block = re.search(
        r"\[project\.optional-dependencies\](.*?)(?:\n\[|\Z)",
        text,
        flags=re.DOTALL,
    )
    assert extras_block, "missing optional-dependencies"
    for name, raw in re.findall(
        r"^([A-Za-z0-9_-]+)\s*=\s*\[(.*?)\]",
        extras_block.group(1),
        flags=re.MULTILINE | re.DOTALL,
    ):
        extras[name] = re.findall(r'"([^"]+)"', raw)

    scripts: dict[str, str] = {}
    scripts_block = re.search(
        r"\[project\.scripts\](.*?)(?:\n\[|\Z)",
        text,
        flags=re.DOTALL,
    )
    assert scripts_block, "missing project.scripts"
    for name, target in re.findall(
        r'^([A-Za-z0-9_-]+)\s*=\s*"([^"]+)"',
        scripts_block.group(1),
        flags=re.MULTILINE,
    ):
        scripts[name] = target

    deps_match = re.search(r"^dependencies\s*=\s*\[(.*?)\]", text, flags=re.MULTILINE | re.DOTALL)
    assert deps_match, "missing dependencies"
    dependencies = re.findall(r'"([^"]+)"', deps_match.group(1))

    return {
        "project": {
            "name": _quoted(r'^name\s*=\s*"([^"]+)"'),
            "version": _quoted(r'^version\s*=\s*"([^"]+)"'),
            "requires-python": _quoted(r'^requires-python\s*=\s*"([^"]+)"'),
            "dependencies": dependencies,
            "optional-dependencies": extras,
            "scripts": scripts,
        }
    }


def test_pyproject_declares_v3400_zero_runtime_deps_and_extras():
    data = _load_toml(PYPROJECT)
    project = data["project"]
    assert project["name"] == "sakagami-circulation-equations"
    assert project["version"] == "4.102"
    assert project["requires-python"] == ">=3.10"
    assert project.get("dependencies", []) == []
    extras = project["optional-dependencies"]
    assert extras["symbolic"] == ["sympy>=1.12"]
    assert extras["precision"] == ["mpmath>=1.3"]
    assert extras["dev"] == ["pytest>=8.0", "sympy>=1.12"]
    license_field = project.get("license")
    if isinstance(license_field, dict):
        assert license_field.get("text") == "MIT" or "LICENSE" in str(license_field)
    else:
        assert license_field in {"MIT", None} or license_field == {"text": "MIT"}
    text = PYPROJECT.read_text(encoding="utf-8")
    assert "MIT" in text
    scripts = project["scripts"]
    for name, target in CONSOLE_SCRIPTS.items():
        assert scripts[name] == target


def test_console_script_targets_are_importable_and_callable():
    data = _load_toml(PYPROJECT)
    for target in data["project"]["scripts"].values():
        module_name, attr = target.split(":")
        module = importlib.import_module(module_name)
        entry = getattr(module, attr)
        assert callable(entry)


def test_console_script_help_exits_cleanly():
    for module_name in (
        "earth_1l_special_bridge",
        "hpc_supercomputer_bridge",
        "symbolic_verification",
        "falsification_benchmark",
        "precision_and_interval_audit",
        "property_scale_harness",
        "sharded_invariant_scale",
        "c99_sharded_audit_bridge",
        "scaling_recipe_bridge",
    ):
        module = importlib.import_module(module_name)
        try:
            module.main(["--help"])
        except SystemExit as exc:
            assert exc.code in (0, None)


def test_math_spec_documents_bridges_units_guardrails_and_history():
    assert MATH_SPEC.is_file()
    text = MATH_SPEC.read_text(encoding="utf-8")
    for bridge_id in BRIDGE_IDS:
        assert bridge_id in text
    assert "NOT_VERIFIED" in text
    assert "UNPROVEN_THOUGHT_EXPERIMENT" in text
    assert "0.81649658" in text
    assert "RESOLVED_INPUT_ERROR" in text
    assert "sqrt(2/3)" in text
    assert "c_bias" in text
    assert "1/(6" in text
    assert "unconfirmed" in text.lower() or "未確認" in text
    assert "SI" in text
    assert "dimension" in text.lower() or "次元" in text
    assert "m s⁻¹" in text or "m s^-1" in text
    assert "仮説" in text
    assert "観測" in text
    assert "推論" in text
    assert "比喩" in text
    assert "11**111" in text
    assert "4 * 11**111" in text or "4 × 11^111" in text
    assert "Fugaku" in text or "富岳" in text
    assert "Riemann" in text or "リーマン" in text
    assert "physical_validity" in text
    assert "λ = 0" in text or "lambda = 0" in text.lower()
    assert "pip install" in text
    lowered = text.lower()
    assert "peer review" in lowered or "査読" in text
    assert "independen" in lowered or "独立再現" in text
    # Metaphor-free specification: poetic banners from the README are absent.
    assert "💓" not in text
    assert "ALL_GREEN" not in text
    assert "111%" not in text
    assert "CODATA 2022" in text
    assert "falsification_benchmark.py" in text
    assert "FALSIFICATION_BOUND" in text
    assert "反証基準" in text
    assert "EXCLUDED_AT_REFERENCE_TOLERANCE" in text
    assert "NOT_EXCLUDED_AT_REFERENCE_TOLERANCE" in text
    assert "lambda_max" in text or "λ_max" in text
    assert "precision_and_interval_audit.py" in text
    assert "NUMERICAL_PRECISION_AUDIT" in text
    assert "LOCAL_BENCHMARK_ONLY" in text
    assert "sakagami_kernel.c" in text
    assert "ROUND_FLOOR" in text or "directed-rounding" in text.lower() or "directed rounding" in text.lower()
