# Changelog

Public laboratory versions of sakagami-circulation-equations.
Physical meaning, independent replication, and peer review remain unverified.
Past record `0.81649658 = sqrt(2/3)` is kept as `RESOLVED_INPUT_ERROR`.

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
