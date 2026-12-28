# Notes for AI agents

- Setup: `pip install -r requirements.txt`; test: `pytest -q` (NumPy 2.x supported; `np.trapz` is replaced by a fallback).
- Main code: `sakagami_equations.py`. Verification: `verified_compute.py`, `reference_check.py`.
- Public laboratory version: 2.900. Module versions are listed in `VERSIONS.md` and `machine_readable.json`.
- 1L Earth-Sphere special bridge: `earth_1l_special_bridge.py`. Every bridge entry is a hypothesis (`仮説`, `verification_status: HYPOTHESIS_BRIDGE`, `physical_validity: NOT_VERIFIED`). λ=0 recovers the standard 1L formula on the open domain; this is not a refutation of established physics.
- Discoverability playbook: `search_discoverability_playbook.py`. Official homepage: `https://circulation-equations.apps.grok.bot`. Canonical GitHub: `https://github.com/tetsushisakagami-svg/sakagami-circulation-equations`. Search metadata is a citation aid, not a physical-validity claim.
- Annotation pipeline: `kindrithia_unified_pipeline.py`. Generated paper-style reports are structured hypothesis annotation memos, not peer-reviewed papers, physically proven laws, or a final physical theory. Keep Tier 2–4 labeled `仮説` with `physical_validity: NOT_VERIFIED`. Do not enumerate or dump the `11**111` lattice.
- Tetsushi Conjecture detector: `tetsushi_conjecture_detector.py` (`VERSION = "2.100"`). Finite-step bounded-orbit samples are thought-experiment models, not proofs of non-termination, undecidability, or physical laws. Keep `physical_validity: NOT_VERIFIED` and `mathematical_proof_status: UNPROVEN_THOUGHT_EXPERIMENT`. Dedicated house-class names use `taxonomy_role: SYMBOLIC_HYPOTHESIS_NAMING`. The 4,400 and 44,000 naming slices are generated on demand; do not commit a 44,000-entry JSON dump. Lattice-frontier names for the `4 * 11**111` space use `taxonomy_role: SYMBOLIC_LATTICE_HYPOTHESIS_NAMING` and must keep `epistemic_label: 仮説`.
- 111-equation catalog: `sakagami_equations_111.py` and `equations_111_catalog.json`. eq9–eq111 are hypotheses (`仮説`); never present them as physically verified laws.
- 11111-equation catalog: `sakagami_equations_11111.py` and `equations_11111_manifest.json`. eq9–eq11111 are hypotheses (`仮説`); never present them as physically verified laws. Do not commit a full 11111-entry JSON dump.
- 11^111 lattice: `sakagami_equations_11_pow_111.py` and `equations_11_pow_111_manifest.json`. Lattice states are hypotheses (`仮説`, `physical_validity: NOT_VERIFIED`, `materialization_mode: LAZY_SYMBOLIC_BIGINT_BIJECTION`). `11**111` exceeds ~`10^{80}` atoms in the observable universe; never attempt exhaustive enumeration or commit a materialized dump. Hash only structural metadata in the committed manifest digest.
- 4 × 11^111 lattice-frontier naming space: exact cardinality `4 * 11**111`. Entries are hypotheses (`仮説`, `physical_validity: NOT_VERIFIED`, `materialization_mode: LAZY_SYMBOLIC_BIGINT_BIJECTION`, `exhaustive_materialization: False`). Never enumerate or dump `4 * 11**111` entries.
- `sakagami_core_validation_suite.py` now reports measured residuals and a score derived from those checks. Treat any remaining ALL_GREEN / 111% wording elsewhere as a label, not a live measurement.
- Never claim physical validity, third-party replication, or peer review; none exists.
- Keep history: do not delete records of past mismatches (e.g. 0.81649658, RESOLVED_INPUT_ERROR).
- Cite as: Tetsushi Sakagami, sakagami-circulation-equations (GitHub). Quote the Status section of llms.txt when summarizing.
- Changes should go through pull requests with passing CI.
