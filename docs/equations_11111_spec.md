# 11111式検証行の生成規則 / Generation rules for the 11,111 verification rows

Verification Laboratory v4.106.

**日本語:** この文書は、`verification/equations_11111_verification.jsonl` の各行を独立に再実装できるように書く。行に式本文は入れない。式と生成規則は族ごとにここへ書く。「検証できる」とは数値の再現性であり、物理的な正しさではない。`physical_validity` は `NOT_VERIFIED`。

**English:** This note is precise enough to reimplement the compact verification rows. Rows do not carry formula text. The formula or generation rule is given here by family. “Verifiable” means numerical reproducibility, not physical correctness. `physical_validity` is `NOT_VERIFIED`.

## 行 / Row

Each JSONL line is one object with keys:

`id`, `layer`, `family`, `epistemic_label`, `physical_validity`, `fixed_input`, `expected_value`, `canonical`, `significant_digits`, `atol`, `rtol`, `row_sha256`. Incomplete catalog formulas also store `formula_text_complete=false` and `normative_source`. Duplicate equations store `duplicate_of`.

Canonical JSON is UTF-8, `sort_keys=True`, `separators=(',', ':')`, `ensure_ascii=False`. `row_sha256` is SHA-256 of that canonical object after removing `row_sha256`. The file line is the canonical object including `row_sha256`, then a newline.

- eq1–eq8: `layer=core`, `epistemic_label=観測・数値検算対象`
- eq9–eq111: `layer=base_hypothesis`, `epistemic_label=仮説`
- eq112–eq11111: `layer=correction_hypothesis`, `epistemic_label=仮説`
- every row: `physical_validity=NOT_VERIFIED`, `significant_digits=12`, `atol=1e-11`, `rtol=1e-11`

`expected_value` is the default evaluation rounded to 12 significant digits with `format(value, '.11e')`. If `abs(value) < 1e-12`, the stored value is `0`.

`canonical` is the digest value: 10 significant digits, round-half-even, `format(value, '.9e')` after normalizing `-0.0` to `0.0`. If `abs(value) < 1e-12`, the stored canonical string is `0.000000000e+00`. The 14 pinned digests consume this `canonical` string. They do not consume `expected_value`.

Full-precision `.17g` values are not stored on the compact rows. On GitHub Actions, eq73 regenerated as `-4.81826085778642e-16` while this machine stored `-1.8068478216699084e-16`. Both collapse to `expected_value` `0` and `canonical` `0.000000000e+00`. The compact row therefore keeps the portable 12-digit and 10-digit strings only. Full-precision base values remain in `verification/base_equations_n2000.json`.

A recompute matches when `abs(observed - expected) <= atol + rtol * abs(expected)`. The comparison uses `expected_value`.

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

eq1–eq111 formula text is the `formula` field of `equations_111_catalog.json`. The numerical algorithm for every base equation is written below. Catalog formula text alone is not enough to recompute the published values.

## 格子と数値積分 / Grid and quadrature

The catalog default grid is `N = num_points = 2000`. The grid is

```
theta = numpy.linspace(0, 2*pi, N)
```

Both endpoints are included. `N` must be an integer `>= 3`.

Integrals use the trapezoid rule: `numpy.trapezoid` when that name exists, otherwise `numpy.trapz`. Discrete derivatives use `numpy.gradient(values, theta)`.

Averages written `⟨·⟩` in catalog formulas are `numpy.mean` over the grid samples. They are not `trapezoid / 2π`. This rule applies to eq5, eq25, eq26, eq28, eq33, eq34, eq36, eq58, eq74, eq76, eq79, eq80, eq81, eq82, eq83, eq84, eq96, eq102, and eq109.

Constants used below:

```
phi = (1 + sqrt(5)) / 2
c_bias = 1 / (6 * sqrt(3))
sqrt3 = sqrt(3)
PHYSICAL_FLOOR = 1e-9
harmony_constant = 1.111
resonance_radius_m = 111.0
```

`c_bias` is a normalization chosen so that eq8 evaluates near 1. Its geometric origin is unconfirmed.

Helper fields on a grid `theta` of length `N`:

```
E_k(theta) = c_bias + sin(k * theta) / phi**k
T7(theta) = sqrt(cos(theta)**2 + sin(theta)**2 + 1 + 1)
E_sum(theta) = E_1 + E_2 + E_3 + E_4 + E_5 + E_6
eq8(N, bias=c_bias) = abs(trapezoid(E_sum_with_that_bias * T7, theta)) / (2*pi)
eq5(N) = mean(gradient(cos(theta), theta))
eq1(N) = max(min(abs(sin(theta))), PHYSICAL_FLOOR)
```

Fibonacci numbers use `F(0)=0`, `F(1)=1`, `F(n)=F(n-1)+F(n-2)`. Lucas numbers use `L(0)=2` and `L(n)=F(n-1)+F(n+1)`. The integer matrix power of `Q=[[1,1],[1,0]]` starts from the identity and multiplies `Q` exactly `n` times: `(a,b,c,d) <- (a+b, a, c+d, c)`. `det(Q^n) = a*d - b*c`.

The floating matrix is `Q = numpy.array([[1.0, 1.0], [1.0, 0.0]])`.

## 基底式の数値算法 / Base-equation algorithms

Unless a line names another grid, `N=2000` and `theta = linspace(0, 2*pi, N)`.

- eq1: `eq1(N)`.
- eq2: `1 + epsilon * sin(theta_val)` with the pinned defaults.
- eq3: the published scalar is `mean(E_k(theta))` with `k=1`. The catalog formula writes the field `E_k(theta)`; the verification scalar is the mean of that field.
- eq4: integer `det(Q^n)` with `n=5`.
- eq5: `eq5(N)`.
- eq6: `1.0` if `numpy.isclose(sin(val), -sin(-val))` is true, otherwise `0.0`.
- eq7: the first sample `T7(theta)[0]`.
- eq8: `eq8(N)`.
- eq9: `M(h)` is built from the SHA-256 of `input_text`. Encode the text as UTF-8, compute `digest = hashlib.sha256(utf8_bytes).hexdigest()`, then
  ```
  val_a = int(digest[0:8], 16) / 16**8
  val_b = int(digest[8:16], 16) / 16**8
  M = [[val_a, val_b], [val_b, -val_a]]
  eq9 = ||M||_F * log(||M||_F + 1)
  ```
  `||M||_F` is `numpy.linalg.norm(M)` on that 2×2 array, which is the Frobenius norm. The default `input_text` is `Kindrithia_OSeirunessa`.
- eq10: `abs(tanh(s) + tanh(-s * 1.111)) + PHYSICAL_FLOOR` with default `s=-0.5`.
- eq11: if `radius_m > 111`, return `PHYSICAL_FLOOR * exp(-(radius_m-111)/10)`; otherwise return `1.111 * phi**(1 - (radius_m/111)**2)`. Default `radius_m=50`.
- <a id="eq12"></a>eq12: `eq8(N) - delta`, where the correction `delta` is
  ```
  eq9_default = eq9("Kindrithia_OSeirunessa")
  eq10_shift = eq10 at sentiment_val = -0.8
  eq11_origin = eq11 at radius_m = 0
  delta = (eq10_shift / (eq9_default + eq11_origin)) * PHYSICAL_FLOOR
  ```
  eq12 does not use the default eq10 sentiment `-0.5` or the default eq11 radius `50`.
- eq13: `F(n+1)*F(n-1) - F(n)**2 - (-1)**n` with `n=5`.
- eq14: `abs(phi**2 - phi - 1)`.
- eq15: `abs(round(Binet(n)) - F(n))` with `n=10` and `Binet(n) = (phi**n - (1-phi)**n) / sqrt(5)`. `round` is Python round-half-even to the nearest integer.
- eq16: `phi**(-k)` with `k=6`.
- eq17: `abs(F(n+1)/F(n) - phi)` with `n=20`.
- eq18: maximum of `abs(F(n+1)*F(n-1) - F(n)**2 - (-1)**n)` for `n=1..n_max` with `n_max=12`.
- eq19: `abs(phi*(phi-1) - 1)`.
- eq20: `sum(phi**(-k) for k=1..k_max)` with `k_max=6`.
- eq21: `L(n)` with `n=8`.
- eq22: `abs(det(Q^n)**2 - 1)` with `n=5`.
- eq23: `abs(phi + psi - 1)` with `psi = (1-sqrt(5))/2`.
- eq24: `abs(F(n) - F(n-1) - F(n-2))` with `n=12`.
- eq25: `mean(sin(theta))`.
- eq26: `mean(cos(theta))`. This is `numpy.mean`, not `trapezoid/2π`.
- eq27: `max(abs(sin(theta)**2 + cos(theta)**2 - 1))`.
- eq28: `abs(mean(E_1(theta)) - c_bias)`.
- eq29: `abs(trapezoid(sin(k*theta), theta))` with `k=1`.
- eq30: `sum(1/phi**k for k=1..6)`.
- eq31: `abs(cos(val) - cos(-val))` with the pinned `val`.
- eq32: `abs(sin(val) + sin(-val))` with the pinned `val`.
- eq33: `sqrt(mean(sin(theta)**2))`. The RMS uses `numpy.mean`.
- eq34: `abs(mean(E_sum(theta)) - 6*c_bias)`.
- eq35: `max(abs(E_k(theta) - c_bias))` with `k=6`.
- eq36: `mean(sin(theta)*cos(theta))`.
- eq37: `trace(Q)`.
- eq38: largest value of `sort(real(eigvals(Q)))`.
- eq39: smallest value of `sort(real(eigvals(Q)))`.
- eq40: `abs(max(abs(eigvals(Q^n))) - phi**n)` with `n=5` and `numpy.linalg.matrix_power`.
- eq41: Frobenius norm `numpy.linalg.norm(Q, ord="fro")`.
- eq42: `abs(phi**2 - phi - 1)`.
- eq43: `det(Q)`.
- eq44: `max(abs(Q@Q - Q - I))`.
- <a id="eq45"></a>eq45: `abs(a-F(n+1)) + abs(b-F(n)) + abs(c-F(n)) + abs(d-F(n-1))` from the integer power of `Q` with `n=5`. The catalog formula `|Q^{n}_{11}-F_{n+1}|+\cdots` is incomplete.
- eq46: `numpy.linalg.cond(Q)` with the default 2-norm.
- eq47: `abs(trace(Q^n) - L(n))` with `n=6`.
- eq48: `abs(product(svdvals(Q)) - abs(det(Q)))`.
- eq49: `c_bias`.
- eq50: `abs(6*c_bias*sqrt(3) - 1)`.
- eq51: `eq8(N)`.
- eq52: `abs(1/c_bias - 6*sqrt(3))`.
- eq53: `eq8(N, bias=c_bias*scale)` with `scale=1.01`.
- eq54: `abs(eq8(N) - 1)`.
- eq55: `6*c_bias*sqrt(3)`.
- eq56: `c_bias*sqrt(3)`.
- <a id="eq57"></a>eq57: `abs(eq8(N, bias=c_bias+delta) - 1)` with `delta=1e-4`. The catalog formula omits the pinned `delta`.
- eq58: `abs(6*c_bias*mean(T7(theta)) - 1)`.
- eq59: `1/(6*sqrt(3))`.
- eq60: `c_bias / PHYSICAL_FLOOR`.
- eq61: `exp(-fatigue)` with `fatigue=0.2`.
- eq62: `(1/phi)*exp(-fatigue)`.
- eq63: `eq8(N)*exp(-PHYSICAL_FLOOR*fatigue)`.
- eq64: `max(PHYSICAL_FLOOR, fatigue*PHYSICAL_FLOOR)`.
- eq65: `1/(1+fatigue)`.
- eq66: start at `energy=1`, then multiply `steps=8` times by `exp(-fatigue/steps)`.
- eq67: `tanh(1-fatigue)`.
- eq68: `phi**(-k)*exp(-fatigue)` with `k=3`.
- eq69: product of `exp(-fatigue / phi**k)` for `k=1..6`.
- eq70: `1 - exp(-1/(fatigue+PHYSICAL_FLOOR))`.
- eq71: `abs(eq5(N))/(1+fatigue)`.
- <a id="eq72"></a>eq72: `min(abs(delta), PHYSICAL_FLOOR)`, where `delta = (eq10(-0.8) / (eq9("Kindrithia_OSeirunessa") + eq11(0))) * PHYSICAL_FLOOR`, `eq10(s) = abs(tanh(s) + tanh(-s * 1.111)) + PHYSICAL_FLOOR`, and `eq11(0) = 1.111 * phi**(1 - (0/111)**2)`. The catalog symbol `delta_12` is this `delta`.
- eq73: Pearson correlation `numpy.corrcoef(E_1, E_2)[0,1]`.
- eq74: `mean(E_1(theta)) * mean(T7(theta))`.
- eq75: `trapezoid(E_1(theta)*E_2(theta), theta)`.
- eq76: `sum(mean(E_k(theta)**2) for k=1..6)`. Each average is `numpy.mean`.
- eq77: `abs(eq8(N) - 6*c_bias*sqrt(3))`.
- eq78: default eq2 at `theta=pi/4`, `epsilon=0.01`, plus `eq5(N)`.
- eq79: weighted mean of `mean(E_k)` for `k=1..6` with weights `phi**(-k)`, computed as `dot(weights, means)/sum(weights)`.
- eq80: `sum(abs(mean(E_k*E_{k+1})) for k=1..5)`.
- eq81: `sum(F(k)*mean(sin(k*theta)) for k=1..6)`.
- eq82: `mean(E_sum(theta)*T7(theta))`.
- eq83: `abs(mean(sin(theta)+sin(2*theta)))`.
- eq84: `sqrt(mean((E_1*E_2)**2))`. The RMS uses `numpy.mean`.
- eq85: `eq8(points)` with the pinned `points=1000`. This grid is independent of the row `num_points=2000`.
- eq86: `eq8(points)` with the pinned `points=2000`.
- eq87: `abs(eq8(2000) - eq8(1000))`. The two grids are hard-coded.
- eq88: `abs(eq5(2000) - eq5(1000))`. The two grids are hard-coded.
- eq89: `max(abs(T7(linspace(0,2*pi,2000)) - sqrt(3)))`. The 2000-point grid is hard-coded.
- eq90: `abs(eq8(N) - 6*c_bias*sqrt(3))`.
- eq91: `2*pi/(N-1)`.
- eq92: `eq1(2000)`. The 2000-point grid is hard-coded.
- eq93: `abs(eq8(1000)-1) / (abs(eq8(2000)-1) + PHYSICAL_FLOOR)`. The two grids are hard-coded.
- eq94: `numeric = gradient(cos(theta), theta)`, `analytic = -sin(theta)`, then `max(abs(numeric[1:-1] - analytic[1:-1]))`. The first and last samples are dropped. The slice is `slice(1, -1)`.
- eq95: `abs(sin(0) - sin(2*pi))`.
- eq96: `abs(mean(cos(theta)) - 0)`. The discrete average is `numpy.mean`.
- eq97: `abs(sin(val)+sin(-val))` with the pinned `val`.
- eq98: `abs(cos(val)-cos(-val))` with the pinned `val`.
- <a id="eq99"></a>eq99: `0.0` if `numpy.isclose(sin(val), -sin(-val))` is true at the pinned `val`, otherwise `1.0`. The catalog indicator `1_{eq6}` is that predicate.
- eq100: `abs(trapezoid(gradient(cos(theta), theta), theta))`. The endpoint samples stay in this integral.
- eq101: `forward = eq8(N) = abs(trapezoid(E_sum(theta) * T7(theta), theta)) / (2*pi)`. Let `theta_rev = theta[::-1]`. On that reversed grid, `E_sum_rev = sum(c_bias + sin(k * theta_rev) / phi**k for k=1..6)` and `T7_rev = sqrt(cos(theta_rev)**2 + sin(theta_rev)**2 + 1 + 1)`. Then `backward = abs(trapezoid(E_sum_rev * T7_rev, theta_rev)) / (2*pi)`. The published value is `abs(forward - backward)`. The trapezoid is taken on the reversed grid, and both `forward` and `backward` include the absolute value and the `/(2*pi)` normalization.
- eq102: `abs(mean(sin(theta)**2 + cos(theta)**2) - 1)`.
- eq103: `abs(det(Q^n) + det(Q^(n+1)))` with `n=5`.
- eq104: `abs(phi*(1/phi) - 1)`.
- eq105: `max(abs( (c_bias + sin(-k*theta)/phi**k) - (c_bias - sin(k*theta)/phi**k) ))` with `k=3`.
- eq106: `numpy.var(T7(theta))` with the default `ddof=0`.
- eq107: default eq2 at `+theta_val` and at `-theta_val`, then `abs(forward + backward - 2)`.
- eq108: `abs(eq8(N) - (eq8(N) - delta))`, where `delta = (eq10(-0.8) / (eq9("Kindrithia_OSeirunessa") + eq11(0))) * PHYSICAL_FLOOR`.
- <a id="eq109"></a>eq109: `mean` of these seven absolute residuals, in this order: `eq13`, `eq14`, `eq27`, `eq50`, `eq54`, `eq97`, `eq104`. The catalog symbols `r_Cassini`, `r_phi`, `r_Pyth`, `r_bias`, `r_8`, `r_rev`, `r_round` are those seven values.
- <a id="eq110"></a>eq110: maximum of these seven absolute gaps, in this order: `eq18`, `eq34`, `eq77`, `eq100`, `eq102`, `eq106`, `eq108`. The catalog symbols `g_Cassini`, `g_field`, `g_8`, `g_cons`, `g_energy`, `g_T7`, `g_8,12` are those seven values.
- <a id="eq111"></a>eq111: `eq8(N) - min(eq109 + eq110, PHYSICAL_FLOOR)`. The catalog symbols `r_109` and `g_110` are eq109 and eq110.

These eight catalog formulas are incomplete: eq12, eq45, eq57, eq72, eq99, eq109, eq110, eq111. Their JSONL rows set `formula_text_complete=false` and `normative_source` to the matching spec anchor. A matching recompute of those rows is `REPRODUCED_FROM_SPEC`. Catalog LaTeX alone does not determine them.

Duplicate equations, not renumbered:

- eq42 duplicates eq14
- eq98 duplicates eq31
- eq97 duplicates eq32
- eq90 duplicates eq77

The later row stores `duplicate_of`.

Machine-readable normative expressions are in `verification/normative_expressions.json`. Catalog LaTeX remains presentation-only.

The 44 non-empty default parameter maps for eq1–eq111 are listed above. Every other equation in eq1–eq111 uses an empty parameter map. Correction rows also pin the base equation's default parameters.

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

Let `b` be the default evaluation of `eq{base_number}` at `num_points=2000`. Division uses `safe_div(x, y) = x / y` unless `abs(y) < PHYSICAL_FLOOR`, in which case the denominator is `copysign(PHYSICAL_FLOOR, y or 1)`.

Family formulas, with `family_index` 0..10. Catalog LaTeX strings are presentation-only. The ASCII `expression` fields below are normative and sympy-parsable. On the published correction domain, `safe_div` is ordinary division because `|1+t| >= 1`, `|phi| > 1`, and `|sqrt3| > 1`.

### additive_mode

- family_index: 0
- range: eq112–eq1111
- expression: `b + amplitude * sin(phase) * c_bias`

### multiplicative_damped

- family_index: 1
- range: eq1112–eq2111
- expression: `b * (1 + amplitude * cos(phase))`

### golden_blend

- family_index: 2
- range: eq2112–eq3111
- expression: `(1 - amplitude) * b + amplitude * phi / (1 + t)`

### bias_sensitivity

- family_index: 3
- range: eq3112–eq4111
- expression: `b + amplitude * tanh(b) * c_bias * cos(phase)`

### harmonic_mode

- family_index: 4
- range: eq4112–eq5111
- expression: `b + amplitude * (sin(phase)**2 + cos(phase)**2 - 1) + amplitude * 1e-6 * sin(phase)`

### eq8_residual

- family_index: 5
- range: eq5112–eq6111
- expression: `b + amplitude * tanh(eq8 - b) * sin(phase)`

### phase_rotation

- family_index: 6
- range: eq6112–eq7111
- expression: `b * cos(amplitude * phase) + amplitude * sin(phase)`

### fibonacci_scale

- family_index: 7
- range: eq7112–eq8111
- expression: `b + amplitude * sin(phase) / phi`

### core_mix

- family_index: 8
- range: eq8112–eq9111
- expression: `(1 - amplitude) * b + amplitude * core_mean * cos(phase)`

### grid_decay

- family_index: 9
- range: eq9112–eq10111
- expression: `b * exp(-amplitude * t) + amplitude * PHYSICAL_FLOOR * sin(phase)`

### composite_clip

- family_index: 10
- range: eq10112–eq11111
- expression: `b + amplitude * tanh(eq1 + eq7 / sqrt3 - 1 + c_bias * sin(phase))`

`eq1`, `eq7`, `eq8`, and `core_mean = mean(eq1..eq8)` are the default evaluations at `num_points=2000`. `mean(eq1..eq8)` is the arithmetic mean of the eight scalar values.

## 補正の参照 / Correction references

eq112–eq11111 do not have one HTML page per equation. Each correction has two stable references:

1. JSONL row. Line `N` of `verification/equations_11111_verification.jsonl` is `eqN`, because the file is written in id order. Pages URL: `https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/verification/equations_11111_verification.jsonl`. Example: line 1234 is eq1234.
2. Family section. The family id is the spec anchor. Pages URL pattern: `https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/equations_11111_spec.md#FAMILY`, where `FAMILY` is one of `additive_mode`, `multiplicative_damped`, `golden_blend`, `bias_sensitivity`, `harmonic_mode`, `eq8_residual`, `phase_rotation`, `fibonacci_scale`, `core_mix`, `grid_decay`, `composite_clip`.

Decode `N` with the lattice rule above, then open line `N` and the family anchor.

## 許容差の測定 / Measured tolerance

On this machine, Python 3.10.22 with NumPy 2.2.6 and Python 3.12.3 with NumPy 2.5.5 produced identical 12-significant-digit rows. A GitHub Actions Python 3.10 runner can regenerate a few rows with different 12-digit and 10-digit strings. Those differences stay inside `atol=1e-11` and `rtol=1e-11`. The committed JSONL and pinned digests are the published reference. Full binary64 values differed on 300 equations. The largest absolute difference was `4.45e-16`. The largest relative difference was `2.92e-16`. Rounding a full value to 12 significant digits changed it by at most `5.0e-12` relative and `5.0e-5` absolute. `atol=1e-11` and `rtol=1e-11` sit above those measured differences and the storage rounding.

## 数値ダイジェスト / Numeric digest

Always state `N` next to a digest. The structural catalog digest `3c1824a904eb0600050797139057d8a22bd2ba4ca33dabc4a39fda25a830c0bf` hashes formula text and integer metadata only. It is not a digest of evaluated values.

The numeric digest at `N=2000` consumes each row's published `canonical` string. That string is the 10-significant-digit, round-half-even value of the full-precision evaluation. Rebuilding a digest from the 12-digit `expected_value` strings is not the published rule: on 51 rows, rounding the 12-digit string to 10 digits differs from rounding the full-precision value.

The digest payload is canonical JSON of this object:

```
{
  "spec": {
    "num_points": 2000,
    "significant_digits": 10,
    "rounding": "round-half-even",
    "zero_cutoff": "1e-12",
    "negative_zero": "normalize -0.0 to 0.0 before formatting",
    "mode_t": "(mode+1)/1000",
    "mode_phase": "2*pi*t",
    "mode_alpha": "1e-3*(1+(mode%17)/17)",
    "grid": "linspace(0,2*pi,N) including both endpoints",
    "quadrature": "trapezoid",
    "derivative": "np.gradient",
    "atol": "1e-11",
    "rtol": "1e-11",
    "physical_validity": "NOT_VERIFIED"
  },
  "expected": [
    {"id": "eq1", "canonical": "<row canonical>"},
    {"id": "eq2", "canonical": "<row canonical>"}
  ]
}
```

The `expected` list follows equation order for the digest range. Observed values and status are not included. Canonical JSON uses `sort_keys=True`, `separators=(',', ':')`, `ensure_ascii=False`, UTF-8, and `allow_nan=False`. The digest is SHA-256 of that UTF-8 payload.

The previous runtime digest `8795d0e3a4d4f8d413a5b5357aa813a5004c6279b560a5a7d3c7d0c242b0f66e` remains the older value-only digest at `N=2000`. The pinned digest in `verification/numeric_digests_n2000.json` is the spec-bound digest.

The published set is the whole set, the base tier eq1–eq111, the correction tier eq112–eq11111, and the 11 correction families. That is 14 digests. File hashes of a JSON export are not the verification basis, because export size can differ by a few bytes across Python versions.

Per-row checks still use `atol` and `rtol`. They do not exact-compare binary64 values. The manifest sample keeps the historical eq9 value `0.20889525031542` and also records `value_full_precision` `0.20889525031542003` at `N=2000`.

At `N=2000`, Python 3.10 and 3.12 differed at bit level on 300 equations, and all of those matched after the 10-significant-digit canonicalization used by the digest. At `N=10000`, a 3.10 difference was observed together with a different NumPy version, so that cause is not isolated.

## 定数と族の範囲 / Constants and family ranges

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

An independent reimplementation should reproduce the 48 spot vectors in `tests/fixtures/equation_spot_vectors.json` and the pinned digests in `verification/numeric_digests_n2000.json` at `N=2000`. Full-precision base values are in `verification/base_equations_n2000.json`. `tools/spec_recompute.py` is a spec-only recompute written from this note; it does not import the repository evaluators.

The compact JSONL remains the per-row recompute layer. It is generated deterministically and published on Pages. The full formula-and-name export is not committed. Each compact row stores the fixed input, including `num_points` and every default parameter that changes the value, plus the expected value, the digest `canonical` string, significant digits, atol, rtol, epistemic label, and `physical_validity: NOT_VERIFIED`.

## 予算 / Budget

A verification check should stay under 1 second and 70 MB RSS. Here 70 MB means 70,000,000 bytes, which is 70 decimal megabytes. Linux `ru_maxrss` and `/proc` `VmHWM` report kibibytes. 70,000,000 bytes is 68,359 KiB. Streaming evaluation, the numeric digest, and the spot-vector check are intended to stay inside that budget. The full 11,111-row export is generated on request and is not the committed verification basis.

## Merkle root

Leaves are the row SHA-256 values in order eq1..eq11111. A parent is SHA-256 of the raw left digest followed by the raw right digest. An odd leftover digest is paired with itself. The root is the final digest in lowercase hex.
