# Changelog

Public laboratory versions of sakagami-circulation-equations.
Physical meaning, independent replication, and peer review remain unverified.
Past record `0.81649658 = sqrt(2/3)` is kept as `RESOLVED_INPUT_ERROR`.

## v4.106 — 2027-01-02

- Public pytest collection count: `11666`. This is distinct from the `1,111,111` / `11,111,111` sharded-case counts.

- Patch release after v4.105. This patch publishes a deterministic verification bundle for eq1–eq11111. Physical validity remains `NOT_VERIFIED`.
- `tools/build_verification_bundle.py` writes `verification/equations_11111_verification.jsonl` and the same file under `docs/verification/` for GitHub Pages. Each row records a fixed input, the expected value, the 10-digit digest `canonical` string, atol/rtol, the epistemic label, and `physical_validity: NOT_VERIFIED`. Full-precision `.17g` values are omitted from the compact rows because they are not portable across the CI runners.
- `tools/verify_equation.py` recomputes one id, a range, or all rows and prints `REPRODUCED` or `MISMATCH`. `--all` also checks `numeric_digests_n2000.json`. A truncated JSONL line is `MISMATCH` with reason `malformed row`. `REPRODUCED` means numerical reproducibility only.
- The bundle manifest records file SHA-256 values and a Merkle root over the per-row SHA-256 values. `docs/equations_11111_manifest.json` publishes the catalog manifest on GitHub Pages.
- `docs/equations_11111_spec.md` and `docs/verification.md` describe the generation rules, per-equation algorithms, digest payload, tolerances, and the meaning of `REPRODUCED`.
- The eq101 spec line now states the reversed-grid trapezoid, the absolute value, and the `/(2*pi)` normalization. eq72, eq99, and eq108 also write the referenced formulas in full.
- `tools/verify_equation.py` compares each row's `atol` and `rtol` with the pinned spec values `1e-11`. A different tolerance is `MISMATCH`, even if `row_sha256` is recomputed. Deleted or reordered rows are counted as `MISMATCH`. The eight elided formulas must keep `formula_text_complete=false`.
- An interrupt before the worker reports progress now keeps the planned `shards_total` instead of `0`. Some interrupt stops still wait several seconds for the worker to notice the signal and exit; that delay is an observed stop cost, not a completed PASS.
- `llms.txt` adds a Terms section for shard-run status words and for `REPRODUCED`.
- The alpha=0 family check now evaluates each written family formula at amplitude 0. A mutation test fails if a broken family formula is accepted.
- eq112–eq11111 are cited by JSONL line number and by the family anchor in `docs/equations_11111_spec.md`.
- GitHub Pages publishes identical copies of `equations_11111_hierarchy.json`, `equations_bridge_index.json`, `equations_111_catalog.json`, `CITATION.cff`, and `equations_11_pow_111_manifest.json`. After merge, every `llms.txt` absolute link must return HTTP 200.
- The 11^111 lattice is not yet covered by the verification bundle. v4.107 is planned to add an index-to-state spec, fixed and seeded sample vectors, and a stdlib single-index verifier.
- Catalog LaTeX strings are presentation-only. The spec lists one sympy-parsable ASCII expression per correction family.
- `verify --all` also checks expected values with `tools/spec_recompute.py`. Incomplete catalog formulas are marked `formula_text_complete=false` and print `REPRODUCED_FROM_SPEC`.
- `verification/normative_expressions.json` stores sympy-parsable expressions for eq1–eq111 and the 11 correction families.
- Duplicate pairs `(14,42)`, `(31,98)`, `(32,97)`, and `(77,90)` are marked with `duplicate_of` and are not renumbered.
- Near-zero correspondence checks are two-sided. eq8 tolerances `1e-5`, `1e-6`, and `1e-9` stay documented by module and grid.
- An interrupt that arrives after the requested shards finish now keeps the real `shards_done` and `shards_total` instead of `0/0`.
- The Linux VM 1.008 record states 249 stalls and 2,812.389037 seconds as the definitive figures behind about 1,573,870 cases/s. Older stall figures stay marked as historical.
- The orphan check records worker PIDs in the supervisor process group and checks them after the supervisor is killed.

## v4.105 — 2027-01-02

- Patch release after v4.104. This patch makes the public repository and GitHub Pages easier to find, read, and cite. Physical validity remains `NOT_VERIFIED`.
- `llms.txt` and `docs/llms.txt` use absolute URLs. Root files use `raw.githubusercontent.com/main`. Files under `docs/` use the GitHub Pages URL. Two parent-relative links in `docs/*.md` now use raw GitHub URLs.
- The README and the Pages index list the core eight equations from `equations_111_catalog.json`. `docs/equations_111.md` lists eq1–eq111 with a stable anchor per equation.
- `tools/build_reference_bundle.py` generates `reference_bundle.json` and the equation section of `llms.txt` from the catalog and the pyproject version. The bundle records `physical_law_proven`, `independent_reproduction`, and `peer_reviewed` as false.
- The catalog field `laboratory_version` `2.300` stays the catalog's own version.
- Public pytest collection count: `11630`. This is distinct from the `1,111,111` / `11,111,111` sharded-case counts.
- Interrupted JSON keeps `shards_done`, `shards_total`, `cases_checked`, and `cases_aborted`. The temporary interrupted report file is removed after the stderr note, including under a custom `TMPDIR`. The primary verify example is direct execution of `./sharded_invariant_scale.py`.

## v4.104 — 2027-01-02

- Patch release after v4.103. `4.102` was never released. The interrupt, partial-run, and council follow-up work previously labeled `4.102` is part of `4.104`. Equation-bridge metadata and the searchable index remain the v4.100 additions. v4.101 remains the 2027-01-02 audit-fix patch. v4.103 remains the mutation-test regression-lock and citation-surface patch that landed on main.
- README citation labels now match the wording used elsewhere: 対話型の公式ホームページ, and 検索向け正規 URL（GitHub Pages）. The `docs/discoverability.html` meta description uses the same current labels.
- The LibreTexts Kepler reference is a Markdown link. The URL returned HTTP 200 on 2027-01-02.
- A `sharded_invariant_scale.py` run limited with `--max-shards` now reports `status=PARTIAL` and `shards_done/shards_total`. That partial result is not labelled PASS for the whole requested range. The default exit code stays 0 when the selected shards pass. `--require-complete` rejects a partial run with exit code 3. A check failure still exits 1.
- SIGINT or SIGTERM now ends a shard run with `status=INTERRUPTED`, `partial=true`, `shards_done/shards_total`, the cases actually checked, and exit code 130. Handlers are installed before the heavier imports, and the exit code is decided from the interrupt flag last. Direct execution does not forward PASS after the supervisor records the interrupt. On the `python3` route, CPython can swallow a startup interrupt; that run can still exit 0 with a full-range PASS. `cases_aborted` counts only the cases not yet checked in the unfinished shard. PARTIAL and INTERRUPTED runs set `all_checks_passed` to false and keep `checks_passed_in_completed_shards` separate. An interrupt during post-shard accounting still emits the INTERRUPTED JSON report. The C99 audit stops before the scale kernel when the Python phase is interrupted. Direct execution starts a `/bin/sh` supervisor before Python. The supervisor records SIGINT and SIGTERM and does not forward a PASS report if it saw the interrupt. `python3 sharded_invariant_scale.py`, `python3 -B`, and the console script start Python before that supervisor. A KeyboardInterrupt swallowed during that Python startup can still exit 0 with PASS. The PASS reports observed in that residual window had checked the full requested range. A signal before the handlers are installed may omit the INTERRUPTED JSON report.
- Public pytest collection count on the merged v4.104 tree was `11624`. This is distinct from the `1,111,111` / `11,111,111` sharded-case counts and from prototype pytest item counts.

## v4.103 — 2027-01-02

- Patch recorded as `4.103`. The interrupt work previously labeled `4.102` was never released and is recorded under `4.105`. Equation-bridge metadata and the searchable index remain the v4.100 additions.
- Public laboratory markers on this branch now read `4.103`: README status, GitHub Pages landing page, `laboratory_version`, `CITATION.cff`, and `llms.txt`. Module `LABORATORY_VERSION` constants that still say `4.101` stay at the current `main` values until the rebase onto v4.105.
- Added regression tests that lock the 2027-01-01 mutation-test fixes: `check_odd_function` requires `True`; validation-suite residuals reject negative or NaN values; stored `backend_diff` rejects a negative value; `operator_consistency` / `reproducibility` require `True`; guard and mapper reject a mismatching separately given pin / expected SHA-256; `verified_compute` and `reference_check` reject `+1`, `-1`, `+0.001`, NaN, and sign flip on eq8 and eq7.
- Tightened those locks so small loosenings also fail: residual limit `x1.000001`, `backend_diff` limit `1e-13`, eq8 tolerance widening, `== True`, `any` in the odd check, removed finiteness checks, removed `abs` on eq8, one-sided pin comparison, and prefix-only or case-sensitive expected SHA-256. Existing tolerances were not loosened. Validation-suite flags still accept `numpy.bool_` `True`, matching the current code.
- Added `docs/mutation_testing_2027-01-01.md` and `docs/mutation_testing_2027-01-01.html`. Counts are taken from the 2027-01-01 observation records. Physical validity remains `NOT_VERIFIED`.
- Added a short `llms.txt` overview, `llms-full.txt`, JSON-LD `Dataset` metadata, and citation-surface tests. Search metadata remains a citation aid, not a physical-validity claim.
- Public pytest collection count on the v4.103 branch was `11603`. This is distinct from the `1,111,111` / `11,111,111` sharded-case counts.
- Hypothesis outputs remain `仮説` / `NOT_VERIFIED`. Physical validity remains `NOT_VERIFIED`.
- Past record `0.81649658` (`RESOLVED_INPUT_ERROR`) is retained.

## v4.101 — 2027-01-02

- 2027-01-02 audit-fix patch after v4.100. The laboratory convention has used hundredths for feature releases (`4.000`, `4.100`); `4.101` marks an audit-fix patch rather than a new feature layer. Equation-bridge metadata and the searchable index remain the v4.100 additions.
- Recorded PR #49 and PR #50. Verified with git: PR #49 merge `c198fc8` / head `5093654`; PR #50 merge `2221180` / head `32e82d9`. Those changes tightened validation checks, added optional external anchors, and rejected malformed or duplicate Manifest SHA fields in pinned anchors.
- Search canonical URL is the GitHub Pages site. The interactive site remains the official interactive homepage and is not the search canonical. The interactive site's host currently sends `x-robots-tag: noindex` (observed in the 2027-01-02 audit).
- Prototype ledger statements now say the result was shown on the prototype screen and is not third-party verified, because ledger files and keys are not published.
- Guard labels now describe what the code checks: `PINNED_FILE_GIVEN` when a pinned file was supplied, and `NO_PINNED_FILE_GIVEN` when none was supplied. The previous empty-case value `NOT_PINNED_SEPARATELY` and the previous supplied-file value `SEPARATE_PINNED_FILE` may still appear in older records. The code does not verify a separate storage location.
- Mapper documentation now states that the checksum is the SHA-256 of canonical JSON, not of the raw file bytes.
- Public pytest collection count: `11519`. This is distinct from the `1,111,111` / `11,111,111` sharded-case counts and from prototype pytest item counts. At HEAD `2221180`, before this patch, collection was `11509`.
- Hypothesis outputs remain `仮説` / `NOT_VERIFIED`. Physical validity remains `NOT_VERIFIED`.
- Past record `0.81649658` (`RESOLVED_INPUT_ERROR`) is retained.

## v4.100 — 2026-12-31

- Reviewed repository code, tests, docs, GitHub Pages pages, links, and version markers. Restored duplicated history lines in `VERSIONS.md` as retained records rather than deleting the earlier history block.
- Added `equation_physics_bridge.py`, a searchable bridge catalog for eq1–eq11111. Each of the 111 main equations has symbols, domains, assumptions, SI units or an explicit dimensionless statement, dimensional/finiteness/boundary checks, a correspondence record, and a falsifiability note. The 11,000 correction equations inherit family and parameter metadata. Correspondences are recorded only when the written formula actually reduces to a named identity, theorem, or algebraic limit. Where no correspondence exists, the catalog says so. Original equation meanings are unchanged.
- Added `equations_bridge_index.json`, `docs/equation_bridge_catalog.md`, and `docs/equation_bridge_catalog.html`. The index does not dump 11,111 rows.
- Updated the iPhone 1.005 observation record to the final figures and added a separate record for later prototype runs. Prototype pytest counts stay distinct from this repository's pytest counts. Prototype programs did not verify all 11,111 equations.
- Public pytest collection count: `11501`. This is distinct from the `1,111,111` / `11,111,111` sharded-case counts and from prototype pytest item counts.
- Hypothesis outputs remain `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`. Physical validity remains `NOT_VERIFIED`.
- Past record `0.81649658` (`RESOLVED_INPUT_ERROR`) is retained.

## v4.000 — 2026-12-30

- Hardened the repository's own sharded verification path: process-RSS resource stops record the fired condition, transient resource stops are retryable within a bound, genuine mismatches are never retried, aborted cases are not counted as failed cases, resume rejects finalized or failed ledgers, and checkpoint locks are always released.
- Host `MemAvailable` is recorded as a diagnostic only. A 10% host-available abort is not used.
- Reports keep pytest items and sharded cases distinct, record a pre-run prediction, and report average cases per second for this repository's own runs.
- Added a structural hierarchy for the 11,111-equation catalog: 8 core equations, 103 base hypotheses, and 11 correction families × 1000 modes. eq9–eq11111 remain `仮説` / `NOT_VERIFIED`.
- Recorded integer-batch digest prefix `SAKAGAMI-INTEGER-BATCH-3.900`, checkpoint magic, Merkle roots, and catalog digests are unchanged.
- Public pytest collection count: `11378`. This is distinct from the `1,111,111` / `11,111,111` sharded-case counts.
- Hypothesis outputs remain `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`.

## v3.900 — 2026-12-29

- Added a scaling recipe (`scaling_recipe.py`, `scaling_recipe_bridge.py`) that prepares the sharded invariant audit for a future `10^20`-case run, verified in order `1 → 4 → 6 → 2 → 5 → 7 → 3 → 8`.
- `rest_gated_cases` uses the closed form based on period 85. Orbit maxima reduce to at most 275 representatives. No closed form was derived for `max_symmetry_residual` or `cases_passed`; those counters keep enumeration.
- Digested fields are integers after documented quantization. Python and C99 integer batch digests matched on the `1,111,111`-case milestone in this laboratory.
- Added a mask-based SIMD path with identical digests, Merkle aggregation, shard checkpoints, a CUDA source labelled `NOT_EXECUTED` / `UNVERIFIED`, CPU emulation, and a seeded 0.01% spot-check.
- The `10^20` core-hour figure is `推論` from measured per-core throughput (`4,020,569` cases/s on this VM, about `6.909 × 10^9` core-hours). SIMD digest parity held; measured SIMD speedup varied around `1.0x` and was not stable. No `10^20`-case, GPU, Fugaku, or external supercomputer run occurred.
- Public pytest collection count: `11366`. This is distinct from the `1,111,111` / `11,111,111` sharded-case counts.
- Hypothesis outputs remain `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`.

## v3.800 — 2026-12-28

- Added `kernels/sharded_invariant_kernel.c`, a pure-C99 multi-threaded sharded invariant audit kernel with the same per-case math as `sharded_invariant_scale.py`.
- Added `c99_sharded_audit_bridge.py` and `tests/test_c99_sharded_audit_bridge.py` for strict `-Wall -Wextra -Werror` compilation, Python-vs-C99 exact SHA-256 cross-verification at `1,111,111` cases, 1-thread vs multi-thread determinism, and an `11,111,111`-case CI scale audit.
- Three metrics stay distinct: pytest collected items, CI-verified sharded cases (`1,111,111` Python + C99 and `11,111,111` C99), and an optional local 8-core Intel Xeon reference benchmark (`4,444,444,444` cases). The local benchmark is a single-run observation, not a per-PR CI job and not an external supercomputer run.
- Counts remain regression coverage, not a proof of physical validity, independent replication, or peer review.
- Hypothesis outputs remain `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`.

## v3.700 — 2026-12-28

- Added `sharded_invariant_scale.py`, a memory-efficient engine that verifies `1,111,111` deterministic invariant cases across `112` shards.
- Pytest parametrizes one collected item per shard. Pytest collected test items and sharded verified invariant cases are distinct counts and are not conflated.
- Checks cover epistemic labels, alpha/fatigue ranges, peg deltas, symmetric kernel residuals, damped circulation boundedness, and `fatigue >= 0.8` rest-guard accounting.
- Counts remain regression coverage, not a proof of physical validity, independent replication, or peer review.
- Hypothesis outputs remain `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`.

## v3.600 — 2026-12-28

- Added `property_scale_harness.py` and dense catalog, bridge, and lattice sweeps.
- Expanded substantive pytest coverage above 10,000 collected items.
- Counts remain regression coverage, not a physical-validity metric.

## v3.500 — 2026-12-28

- Added a parametrized verification matrix for the 111-equation catalog, 1L bridge regimes, and lazy `4 × 11^111` boundary samples.
- The suite does not enumerate `11**111` or `4 * 11**111`.

## Earlier laboratory versions

See `VERSIONS.md` for the retained history from v2.300 through v3.400, including the `0.81649658` / `RESOLVED_INPUT_ERROR` record.
