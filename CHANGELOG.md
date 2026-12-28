# Changelog

Public laboratory versions of sakagami-circulation-equations.
Physical meaning, independent replication, and peer review remain unverified.
Past record `0.81649658 = sqrt(2/3)` is kept as `RESOLVED_INPUT_ERROR`.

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
