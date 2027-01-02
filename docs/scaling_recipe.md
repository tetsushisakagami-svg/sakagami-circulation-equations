# Scaling recipe — Verification Laboratory v4.104

`scaling_recipe.py` and `scaling_recipe_bridge.py` (`PACKAGE_VERSION = "4.104"`) prepare the v3.800 sharded invariant audit for a future `10^20`-case run. This laboratory did **not** execute `10^20` cases, a GPU kernel, Fugaku, or any external supercomputer.

Hypothesis outputs remain `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`.

`c_bias = 1/(6*sqrt(3))` is a normalization chosen so that eq8 = 1; its geometric origin is unconfirmed. Past record `0.81649658 = sqrt(2/3)` is kept as `RESOLVED_INPUT_ERROR`.

## Step order

The recipe is implemented and verified in this order:

1. Symmetry reduction / closed-form counting
4. Counter-based case indexing
6. Cross-architecture determinism
2. SIMD vectorization
5. Merkle-tree digest aggregation
7. Checkpoint / restart
3. GPU kernel source + CPU emulation
8. Random spot-check re-verification

CLI:

```bash
python3 scaling_recipe_bridge.py --verify --json
sakagami-scaling-recipe --verify --json
```

Each step reports `PASS` or `FAIL` from real computation.

## What was derived and what was not

- `rest_gated_cases` has the closed form `full, remainder = divmod(N, 85); full * 17 + max(0, remainder - 68)`. Tests compare it with brute-force enumeration on the `1,111,111`-case milestone and smaller ranges. For `N = 1,111,111` the count is `222,215`.
- Orbit maxima reduce to at most `275` representatives `(alpha, fatigue, case_id % 11)`, each evaluated once and compared with brute force.
- No closed form was derived for `max_symmetry_residual` or for `cases_passed`. Those counters keep enumeration. On the enumerated milestone, `max_symmetry_residual` was observed as `0.0`; that observation is not a closed form for arbitrary `N`.

## Counter indexing

The canonical mapping is the v3.800 sequential integer schedule. `case_index` is the case identity, so ranges are duplicate-free and resumable. Mixed-radix encoding of the 800 discrete parameter tuples is bijective. Philox4x32-10 supplies counter-based integer words. `10^20 - 1` exceeds unsigned 64-bit range; Python `int` addressing is used for that future index, and C `unsigned long long` is not sufficient for `10^20`.

## Determinism

Digested fields are integers after round-half-away-from-zero quantization (`residual * 10^18`, `orbit_abs * 10^12`). Compile flags include `-ffp-contract=off`. Python and C99 integer batch digests matched on this VM for `1,111,111` cases:

`9e3170213ac7d82c672a28b30d8aa8743631af6c0724873f7c0623ef36efc5db`

Architecture-dependent remainders: libm `sin` / `cos` / `exp` / `pow` ulps, GPU floating-point (`NOT_EXECUTED`), and 64-bit C index width.

## SIMD

`kernels/scaling_recipe_kernel.c` provides a scalar path and a mask-based 4-wide path. Digests matched. Measured throughput on this VM is an observation, not a projection. The final verify pair recorded speedup `1.080x`. Three subsequent measured pairs recorded `0.939x`, `0.699x`, and `0.984x` (median `0.939x`). Earlier local pairs also recorded values above `1.0x`. Local timings vary with CPU scheduling; a stable SIMD speedup was not observed.

## Merkle tree, checkpoint, GPU, spot-check

Shard integer digests are aggregated in shard-index order. An odd leftover node is duplicated. Partial leaf proofs and subtree re-verification are tested. Milestone Merkle root on this VM:

`cdd9cf009b83e8bc24e61f0b4a53980bb06eaa6d3d9872b21949e949c359e30e`

Shard-level JSON checkpoints resume after a simulated interruption and recover the same final digest. Resume rejects a finalized ledger and a ledger that already recorded a genuine verification failure. A resource-guard stop is retryable within a bound and records the fired condition. Checkpoint locks are released after each run. Host `MemAvailable` is diagnostic only.

`kernels/scaling_recipe_kernel.cu` is labelled `NOT_EXECUTED` / `UNVERIFIED`. This VM had no `nvcc` and no GPU device. CPU emulation of the grid-stride loop matched the sequential digest.

A seeded `0.01%` spot-check of the milestone re-computed `111` cases in independent Python and recorded agreement rate `1.0`.

## `10^20` estimate (`推論`)

Using the measured C99 scalar throughput `4,020,569` cases/s on one core of this VM:

- estimated core-hours for `10^20` cases: about `6.909 × 10^9`
- GPU-hours: `NOT_EXECUTED` (no measured GPU throughput)
- no supercomputer or GPU run happened

This estimate is `推論`. It is not an observation of a `10^20`-case run.

## Counts that must stay distinct

1. Pytest collected test items (`pytest -q`)
2. CI-verified sharded cases (`1,111,111` Python/C99 and `11,111,111` C99 scale audit)
3. Optional local benchmarks, including the historical 8-core Xeon reference of `4,444,444,444` cases

None of these counts is a physical-validity metric. Do not enumerate `11**111` or `4 * 11**111`.
