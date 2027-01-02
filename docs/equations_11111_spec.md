# 11111式検証行の生成規則 / Generation rules for the 11,111 verification rows

Verification Laboratory v4.106.

**日本語:** この文書は、`verification/equations_11111_verification.jsonl` の各行を独立に再実装できるように書く。行に式本文は入れない。式と生成規則は族ごとにここへ書く。「検証できる」とは数値の再現性であり、物理的な正しさではない。`physical_validity` は `NOT_VERIFIED`。

**English:** This note is precise enough to reimplement the compact verification rows. Rows do not carry formula text. The formula or generation rule is given here by family. “Verifiable” means numerical reproducibility, not physical correctness. `physical_validity` is `NOT_VERIFIED`.

## 行 / Row

Each JSONL line is one object with keys:

`id`, `layer`, `family`, `epistemic_label`, `physical_validity`, `fixed_input`, `expected_value`, `significant_digits`, `atol`, `rtol`, `row_sha256`.

Canonical JSON is UTF-8, `sort_keys=True`, `separators=(',', ':')`, `ensure_ascii=False`. `row_sha256` is SHA-256 of that canonical object after removing `row_sha256`. The file line is the canonical object including `row_sha256`, then a newline.

- eq1–eq8: `layer=core`, `epistemic_label=観測・数値検算対象`
- eq9–eq111: `layer=base_hypothesis`, `epistemic_label=仮説`
- eq112–eq11111: `layer=correction_hypothesis`, `epistemic_label=仮説`
- every row: `physical_validity=NOT_VERIFIED`, `significant_digits=12`, `atol=1e-11`, `rtol=1e-11`

`expected_value` is the default evaluation rounded to 12 significant digits with `format(value, '.11e')`. If `abs(value) < 1e-12`, the stored value is `0`.

A recompute matches when `abs(observed - expected) <= atol + rtol * abs(expected)`.

## 固定入力 / Fixed input

Every row pins `fixed_input.num_points = 2000`. Changing that grid changes values: on this repository, `num_points=100` changed 4011 of 11111 default values.

For eq1–eq111, `fixed_input.parameters` is the evaluator default map. Equations not listed below use `{}`.

- eq2: theta_val=0.7853981633974483, epsilon=0.01
- eq3: k=1
- eq4: n=5
- eq6: val=1.0471975511965976
- eq9: input_text='Kindrithia_OSeirunessa'
- eq10: sentiment_val=-0.5
- eq11: radius_m=50.0
- eq13: n=5
- eq15: n=10
- eq16: k=6
- eq17: n=20
- eq18: n_max=12
- eq20: k_max=6
- eq21: n=8
- eq22: n=5
- eq24: n=12
- eq29: k=1
- eq31: val=1.0471975511965976
- eq32: val=1.0471975511965976
- eq35: k=6
- eq40: n=5
- eq45: n=5
- eq47: n=6
- eq53: scale=1.01
- eq57: delta=0.0001
- eq61: fatigue=0.2
- eq62: fatigue=0.2
- eq63: fatigue=0.2
- eq64: fatigue=0.2
- eq65: fatigue=0.2
- eq66: fatigue=0.2, steps=8
- eq67: fatigue=0.2
- eq68: fatigue=0.2, k=3
- eq69: fatigue=0.2
- eq70: fatigue=0.2
- eq71: fatigue=0.2
- eq85: points=1000
- eq86: points=2000
- eq97: val=1.0471975511965976
- eq98: val=1.0471975511965976
- eq99: val=1.0471975511965976
- eq103: n=5
- eq105: k=3
- eq107: theta_val=0.7853981633974483, epsilon=0.01

eq1–eq111 formula text is the `formula` field of `equations_111_catalog.json`. The numerical algorithm is the matching evaluator in `sakagami_equations_111.py`, using the pinned `num_points` and the default parameters above. Some evaluators also hard-code a second grid: eq85 uses `points=1000`, eq86 uses `points=2000`, and eq87, eq88, eq93 compare 1000-point and 2000-point grids.

## 補正格子 / Correction lattice

For N in 112..11111:

```
offset = N - 112
family_index = offset // 1000
mode = offset % 1000
base_number = 1 + (mode % 111)
t = (mode + 1) / 1000
phase = 2 * pi * t
amplitude = 1e-3 * (1 + (mode % 17) / 17)
```

`fixed_input` stores `num_points`, `family_index`, `mode`, `base_equation`, `base_parameters`, and the `.17g` strings of `t`, `phase`, and `amplitude`.

Let `b` be the default evaluation of `eq{base_number}` at `num_points=2000`. Let `phi = (1+sqrt(5))/2`, `c_bias = 1/(6*sqrt(3))`, `sqrt3 = sqrt(3)`, `floor = 1e-9`. Division uses `safe_div(x, y) = x / y` unless `abs(y) < floor`, in which case the denominator is `copysign(floor, y or 1)`.

Family formulas, with `family_index` 0..10:

0. `additive_mode`: `b + amplitude * sin(phase) * c_bias`
1. `multiplicative_damped`: `b * (1 + amplitude * cos(phase))`
2. `golden_blend`: `(1 - amplitude) * b + amplitude * safe_div(phi, 1 + t)`
3. `bias_sensitivity`: `b + amplitude * tanh(b) * c_bias * cos(phase)`
4. `harmonic_mode`: `b + amplitude * (sin(phase)^2 + cos(phase)^2 - 1) + amplitude * 1e-6 * sin(phase)`
5. `eq8_residual`: `b + amplitude * tanh(eq8 - b) * sin(phase)`
6. `phase_rotation`: `b * cos(amplitude * phase) + amplitude * sin(phase)`
7. `fibonacci_scale`: `b + amplitude * safe_div(sin(phase), phi)`
8. `core_mix`: `(1 - amplitude) * b + amplitude * mean(eq1..eq8) * cos(phase)`
9. `grid_decay`: `b * exp(-amplitude * t) + amplitude * floor * sin(phase)`
10. `composite_clip`: `b + amplitude * tanh(eq1 + safe_div(eq7, sqrt3) - 1 + c_bias * sin(phase))`

`eq1`, `eq7`, `eq8`, and `mean(eq1..eq8)` are the default evaluations at `num_points=2000`.

## 許容差の測定 / Measured tolerance

On this machine, Python 3.10.22 with NumPy 2.2.6 and Python 3.12.3 with NumPy 2.5.5 produced identical 12-significant-digit rows. Full binary64 values differed on 300 equations. The largest absolute difference was `4.45e-16`. The largest relative difference was `2.92e-16`. Rounding a full value to 12 significant digits changed it by at most `5.0e-12` relative and `5.0e-5` absolute. `atol=1e-11` and `rtol=1e-11` sit above those measured differences and the storage rounding.

## 格子と数値積分 / Grid and quadrature

The catalog default grid is `N = num_points = 2000`. The core bridge builds

```
theta = numpy.linspace(0, 2*pi, N)
```

Both endpoints are included. `N` must be an integer `>= 3`.

Integrals use the trapezoid rule: `numpy.trapezoid` when that name exists, otherwise `numpy.trapz`. Discrete derivatives use `numpy.gradient(values, theta)`.

The 44 non-empty default parameter maps for eq1–eq111 are listed above. Every other equation in eq1–eq111 uses an empty parameter map. Correction rows also pin the base equation's default parameters.

## 数値ダイジェスト / Numeric digest

Always state `N` next to a digest. The structural catalog digest `3c1824a904eb0600050797139057d8a22bd2ba4ca33dabc4a39fda25a830c0bf` hashes formula text and integer metadata only. It is not a digest of evaluated values.

The numeric digest at `N=2000` canonicalizes each value with 10 significant digits, round-half-even, `abs(x) < 1e-12` becoming `0.000000000e+00`, and `-0.0` normalized to `0.0` before formatting. The digest payload is canonical JSON of the frozen verification spec plus the expected canonical values only. Observed values and status are not included. Canonical JSON uses `sort_keys=True`, `separators=(',', ':')`, `ensure_ascii=False`, UTF-8, and `allow_nan=False`.

The previous runtime digest `8795d0e3a4d4f8d413a5b5357aa813a5004c6279b560a5a7d3c7d0c242b0f66e` remains the older value-only digest at `N=2000`. The pinned digest in `verification/numeric_digests_n2000.json` is the spec-bound digest.

The published set is the whole set, the base tier eq1–eq111, the correction tier eq112–eq11111, and the 11 correction families. That is 14 digests. File hashes of a JSON export are not the verification basis, because export size can differ by a few bytes across Python versions.

Per-row checks still use `atol` and `rtol`. They do not exact-compare binary64 values. The manifest sample keeps the historical eq9 value `0.20889525031542` and also records `value_full_precision` `0.20889525031542003` at `N=2000`.

At `N=2000`, Python 3.10 and 3.12 differed at bit level on 300 equations, and all of those matched after the 10-significant-digit canonicalization used by the digest. At `N=10000`, a 3.10 difference was observed together with a different NumPy version, so that cause is not isolated.

## 定数と族の範囲 / Constants and family ranges

```
phi = (1 + sqrt(5)) / 2
c_bias = 1 / (6 * sqrt(3))
sqrt3 = sqrt(3)
PHYSICAL_FLOOR = 1e-9
```

`c_bias` is a normalization chosen so that eq8 evaluates near 1. Its geometric origin is unconfirmed.

Correction family ranges, each with 1000 modes:

- additive_mode: eq112–eq1111
- multiplicative_damped: eq1112–eq2111
- golden_blend: eq2112–eq3111
- bias_sensitivity: eq3112–eq4111
- harmonic_mode: eq4112–eq5111
- eq8_residual: eq5112–eq6111
- phase_rotation: eq6112–eq7111
- fibonacci_scale: eq7112–eq8111
- core_mix: eq8112–eq9111
- grid_decay: eq9112–eq10111
- composite_clip: eq10112–eq11111

Base catalog ranges:

- core: eq1–eq8
- existing_supplement: eq9–eq12
- fibonacci_golden: eq13–eq24
- harmonic_trig: eq25–eq36
- matrix_spectral: eq37–eq48
- bias_normalization: eq49–eq60
- damping_fatigue: eq61–eq72
- coupled_modes: eq73–eq84
- grid_refinement: eq85–eq96
- conservation_gap: eq97–eq108
- composite_hypothesis: eq109–eq111

An independent reimplementation should reproduce the 48 spot vectors in `tests/fixtures/equation_spot_vectors.json` and the pinned digests in `verification/numeric_digests_n2000.json` at `N=2000`. Full-precision base values are in `verification/base_equations_n2000.json`.

The compact JSONL remains the per-row recompute layer. It is generated deterministically and published on Pages. The full formula-and-name export is not committed. Each compact row stores the fixed input, including `num_points` and every default parameter that changes the value, plus the expected value, significant digits, atol, rtol, epistemic label, and `physical_validity: NOT_VERIFIED`.

## 予算 / Budget

A verification check should stay under 1 second and 70 MB RSS. Streaming evaluation, the numeric digest, and the spot-vector check are intended to stay inside that budget. The full 11,111-row export is generated on request and is not the committed verification basis.

## Merkle root

Leaves are the row SHA-256 values in order eq1..eq11111. A parent is SHA-256 of the raw left digest followed by the raw right digest. An odd leftover digest is paired with itself. The root is the final digest in lowercase hex.
