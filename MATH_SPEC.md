# Mathematical Specification

Verification Laboratory v4.104  
Package: `sakagami-circulation-equations`  
Author: Tetsushi Sakagami

This document states the notation, units, domains, and verification bounds of the public code. It is a specification of implemented formulas and recorded checks. It is not a proof of physical reality, a claim of independent replication, a peer-reviewed result, a proof of the Riemann hypothesis, or a record of execution on Fugaku or any other external supercomputer.

Epistemic labels used by the repository:

- `観測`: selected-input numerical or algebraic checks of written formulas
- `推論`: consequences that follow from chosen normalizations
- `仮説`: catalog entries from eq9 onward, lattice states, 1L bridges, HPC lattice samples, and physical interpretations
- `比喩（詩型）`: implementation names such as “circulation”; these names are not physical claims

Keep `仮説`, `NOT_VERIFIED`, and `UNPROVEN_THOUGHT_EXPERIMENT` on hypothesis outputs.

---

## 1. Notation, constants, and units

SI base dimensions used by the symbolic checker are the 6-tuple `(M, L, T, Θ, I, N)` for mass, length, time, thermodynamic temperature, electric current, and amount of substance.

| Symbol | Definition | SI unit / dimension | Domain / note |
|:---|:---|:---|:---|
| `c` | speed of light in vacuum | `m s⁻¹`, `(0,1,-1,0,0,0)` | CODATA 2022 / SI exact: `c = 299792458` |
| `h` | Planck constant | `J Hz⁻¹`, `(1,2,-1,0,0,0)` | CODATA 2022 / SI exact: `h = 6.62607015×10⁻³⁴` |
| `ħ` | reduced Planck constant | `J s`, `(1,2,-1,0,0,0)` | `ħ = h/(2π)` from the exact Planck constant |
| `k_B` | Boltzmann constant | `J K⁻¹`, `(1,2,-2,-1,0,0)` | CODATA 2022 / SI exact: `k_B = 1.380649×10⁻²³` |
| `e` | elementary charge | `C`, `(0,0,1,0,1,0)` | CODATA 2022 / SI exact: `e = 1.602176634×10⁻¹⁹` |
| `G` | Newtonian gravitational constant | `m³ kg⁻¹ s⁻²`, `(-1,3,-2,0,0,0)` | CODATA 2022: `G = 6.67430×10⁻¹¹`, `u_r = 2.2×10⁻⁵` |
| `ε₀` | vacuum electric permittivity | `F m⁻¹`, `(-1,-3,4,0,2,0)` | CODATA 2022: `ε₀ = 8.8541878188×10⁻¹²`, `u_r = 1.6×10⁻¹⁰` |
| `m_e` | electron mass | `kg`, `(1,0,0,0,0,0)` | CODATA 2022: `m_e = 9.1093837139×10⁻³¹`, `u_r = 3.1×10⁻¹⁰` |
| `k_e` | Coulomb constant `1/(4π ε₀)` | `N m² C⁻²`, `(1,3,-4,0,-2,0)` | derived from CODATA 2022 `ε₀` |
| `v`, `u` | speed | `m s⁻¹` | massive-particle charts use `|v| ≤ c` |
| `β` | `v/c` | dimensionless | `|β| ≤ 1` on the standard SR charts |
| `p` | momentum | `kg m s⁻¹`, `(1,1,-1,0,0,0)` | `p ≥ 0` in the dispersion evaluator |
| `m`, `M` | mass | `kg`, `(1,0,0,0,0,0)` | `m ≥ 0`; gravitational mass `M > 0` |
| `E` | energy | `J`, `(1,2,-2,0,0,0)` | |
| `dt`, `dτ` | coordinate / proper time | `s`, `(0,0,1,0,0,0)` | |
| `r` | radial coordinate | `m`, `(0,1,0,0,0,0)` | exterior Schwarzschild chart: `r ≥ r_s > 0` |
| `r_s` | Schwarzschild radius `2GM/c²` | `m` | |
| `Φ` | weak-field potential | `m² s⁻²`, `(0,2,-2,0,0,0)` | |
| `T` | thermodynamic temperature | `K`, `(0,0,0,1,0,0)` | Clausius chart: `T ≥ 0` |
| `δQ` | heat | `J` | |
| `dS` | entropy | `J K⁻¹`, `(1,2,-2,-1,0,0)` | |
| `Δx` | position uncertainty | `m` | `Δx ≥ 0` |
| `Δp` | momentum uncertainty | `kg m s⁻¹` | |
| `Q` | electric charge | `C`, `(0,0,1,0,1,0)` | |
| `E_field` | electric field | `N C⁻¹`, `(1,1,-3,0,-1,0)` | |
| `λ` | bridge coupling | dimensionless | `λ ≥ 0` |
| `κ` | `c_bias × √3 = 1/6` | dimensionless | follows from the chosen normalization |
| `c_bias` | `1/(6√3)` | dimensionless | see §2 |
| `φ` | `(1+√5)/2` | dimensionless | golden ratio |
| `PHYSICAL_FLOOR` | `1×10⁻⁹` | same unit as the guarded quantity | numerical floor, not a measured constant |
| `T_ref` | `1` | `K` | Clausius guard scale |
| `L_ref` | `1` | `m` | Heisenberg guard scale |
| `r_ref` | `1` | `m` | Coulomb guard scale |

Default coupling used by the numeric bridge package: `λ = 10⁻³`. Recovery tolerances: relative `10⁻¹²` for `λ = 0` identity checks.

---

## 2. Core circulation constants

### 2.1 `c_bias = 1/(6√3)`

The core class `SakagamiEquationsBridge` sets

```
c_bias = 1 / (6 * sqrt(3))
```

Equation 7 returns the Euclidean norm of `(cos θ, sin θ, 1, -1)`, which equals `√3` for every `θ`. Equation 8 integrates the sum of six eq3 modes against that norm and divides by `2π`. The product identity

```
6 * c_bias * √3 = 1
```

is a consequence of the chosen normalization. It is an `推論` about the written formulas.

**Unconfirmed geometric origin:** `c_bias` is a normalization chosen so that eq8 evaluates to 1 on the selected grids. A geometric derivation from a regular hexagon or any other figure is unconfirmed. The constant is not presented as a measured SI quantity.

### 2.2 Historical value `0.81649658 = sqrt(2/3)`

A past record `0.81649658` equals `sqrt(2/3)`. The recorded cause is an input error: `√3` was checked as `√2`. Status: `RESOLVED_INPUT_ERROR`. The record is retained. It is not a current computed output of eq8.

### 2.3 Related dimensionless quantities

```
κ = c_bias * √3 = 1/6
ε(λ) = (λ κ)²
```

`ε(λ) = 0` if and only if `λ = 0` for the implemented real coupling `λ ≥ 0`.

---

## 3. Equation catalogs and lazy lattices

| Layer | Range / space | Label | Materialization |
|:---|:---|:---|:---|
| Core | eq1–eq8 | `観測・数値検算対象` | explicit evaluators |
| 111-equation catalog | eq9–eq111 | `仮説` | explicit evaluators |
| 11111-equation catalog | eq112–eq11111 | `仮説`, `physical_validity: NOT_VERIFIED` | materialized canonical subset of 11 families × 1000 modes |
| `11^111` lattice | `{0..10}^111` | `仮説`, `LAZY_SYMBOLIC_BIGINT_BIJECTION` | on-demand BigInt bijection |
| `4 × 11^111` naming space | `{0..10}^111 × {0,1,2,3}` | `仮説`, `UNPROVEN_THOUGHT_EXPERIMENT` | lazy addressing only |

Exact cardinalities, recorded so that enumeration is not attempted:

```
11**111
= 39317695287172535490534173386882756704761607664135852855034678556753487133293648186980649622260361388994869790176611

4 * 11**111
= 157270781148690141962136693547531026819046430656543411420138714227013948533174592747922598489041445555979479160706444
```

Both integers exceed the order of `10^80` atoms estimated for the observable universe. Exhaustive enumeration is not performed. Lattice indices are addressed lazily. Do not dump `11**111` or `4 * 11**111` entries.

eq1–eq8 selected-input checks do not prove consistency for all inputs, mathematical convergence, or a physical law. eq9 onward are hypotheses.

---

## 4. Nine 1L Earth-sphere special bridges

Implementation: `earth_1l_special_bridge.py`.  
Every entry: `仮説` / `HYPOTHESIS_BRIDGE`, `physical_validity: NOT_VERIFIED`.

Standard 1L formulas remain the reference on their stated open domains. For each bridge the implemented correction has the form

```
f_λ(x) = f_std(x) + Δ_Sakagami(x, λ)
```

with `Δ_Sakagami(x, 0) = 0` on the open domain. When `λ = 0`, the bridged evaluator recovers the standard 1L formula to machine precision. When `λ > 0`, selected boundary inputs are evaluated with a finite guard built from `κ` and the reference scales in §1. Guarded finite values are numerical charts, not experimental replacements of the standard formulas.

### 4.1 Bridge formulas

| ID | Standard 1L formula | Bridged formula (`λ ≥ 0`) | Open domain / `λ = 0` recovery | `λ > 0` finite boundary guard |
|:---|:---|:---|:---|:---|
| `sr_lorentz_gamma` | `γ(v) = 1/√(1 − v²/c²)` | `γ_λ(v) = 1/√(1 − v²/c² + (λκ)²)` | `|v| < c`; `λ = 0` recovers `γ` | at `|v| = c`, `γ_λ = 1/(|λκ|)` is finite for `λ > 0` |
| `sr_energy_momentum` | `E = √((pc)² + (mc²)²)` | `E_λ = √((pc)² + (mc²)² + (λκ s)²)`, `s = hypot(pc, mc²)` | `λ = 0` recovers `E` | at `p = m = 0`, the code substitutes `PHYSICAL_FLOOR` for a vanishing `s` |
| `sr_proper_time` | `dτ = dt / γ(v)` | `dτ_λ = dt / γ_λ(v)` | `|v| < c`; `λ = 0` recovers `dτ` | uses the guarded Lorentz factor as `|v| → c` |
| `sr_velocity_addition` | `u ⊕ v = (u+v)/(1 + uv/c²)` | `u ⊕_λ v = c tanh(artanh(β_u/s) + artanh(β_v/s))`, `s = √(1+(λκ)²)` | `|u| ≤ c`, `|v| ≤ c`, excluding the `0/0` chart `u = c, v = −c`; `λ = 0` uses the standard formula | for `λ > 0`, rapidity uses `β/s` with `s > 1` |
| `sr_doppler` | `R = √((1−β)/(1+β))` | `R_λ = √((1−β+(λκ)²)/(1+β+(λκ)²))` | `|β| < 1`; `λ = 0` recovers `R` | `β = ±1` remains finite for `λ > 0` |
| `gr_schwarzschild_horizon` | `z = 1/√(1 − r_s/r) − 1`, `Φ = −GM/r` | `z_λ = 1/√(1 − r_s/r + (λκ)²) − 1`, `Φ_λ = −GM/(r + λκ r_s)` | exterior chart `r ≥ r_s > 0`; `λ = 0` recovers `z` and `Φ` | `r = r_s` and `r → 0` are guarded for `λ > 0` |
| `thermo_entropy_dissipation` | `dS = δQ_rev / T` | `dS_λ = δQ / (T + λκ T_ref)` | `T > 0`; `λ = 0` recovers Clausius | `T = 0` uses denominator `λκ T_ref` for `λ > 0` |
| `quantum_heisenberg` | `Δp_min = (ħ/2) / Δx` | `Δp_λ = (ħ/2) / (Δx + λκ L_ref)` | `Δx > 0`; `λ = 0` recovers the bound | `Δx = 0` uses denominator `λκ L_ref` for `λ > 0` |
| `em_maxwell_lorentz` | `E = k_e Q / r²`, `F = q(E + v B)` | `E_λ = k_e Q / (r² + (λκ r_ref)²)` | `r > 0`; `λ = 0` recovers Coulomb | `r = 0` uses denominator `(λκ r_ref)²` for `λ > 0` |

Each catalog row also stores an inverse map on the stated chart and a reversibility residual. Those residuals are numerical checks.

`λ = 0` recovery is an identity of the written formulas on the open domain. It is not a refutation or replacement of special relativity, general relativity, thermodynamics, quantum theory, or Maxwell–Lorentz electromagnetism.

---

## 5. CODATA 2022 constants and falsification exclusion zones

Implementation: `falsification_benchmark.py` (`PACKAGE_VERSION = "3.300"`).  
The module is standard-library only and offline-compatible.

The benchmark embeds the CODATA 2022 recommended SI values listed in §1, with source citation and relative standard uncertainty metadata. Exact SI defining constants (`c`, `h`, `k_B`, `e`) carry `relative_standard_uncertainty = 0`. Derived quantities include `ħ = h/(2π)` and `k_e = 1/(4π ε₀)`.

Each of the 9 bridges is evaluated at a physically concrete CODATA-anchored test point:

| Bridge | Chart | Reference tolerance `tol` |
|:---|:---|:---|
| `sr_lorentz_gamma` | electron `β = 0.1` | `1×10⁻⁸` |
| `sr_energy_momentum` | electron `p = m_e c` | `1×10⁻⁸` |
| `sr_proper_time` | `dt = 1 s` at electron `β = 0.1` | `1×10⁻⁸` |
| `sr_velocity_addition` | `0.3c ⊕ 0.4c` | `1×10⁻⁸` |
| `sr_doppler` | electron `β = 0.1` | `1×10⁻⁸` |
| `gr_schwarzschild_horizon` | Earth-surface redshift | `1×10⁻⁴` |
| `thermo_entropy_dissipation` | `T = 298.15 K`, `δQ = k_B T` | `1×10⁻⁴` |
| `quantum_heisenberg` | electron reduced Compton wavelength | `1×10⁻³` |
| `em_maxwell_lorentz` | elementary charge at the Bohr radius | `1×10⁻⁶` |

These tolerances are documented reference bounds used as falsification criteria. They are not experimental confirmations produced by this repository.

For each bridge the module computes:

1. **Empirical convergence order** `p_est` from relative deviations at `λ = 10⁻²`, `10⁻⁴`, and `10⁻⁶`. The implemented corrections recover the standard 1L value as `O(λ)` for the Clausius and Heisenberg charts and as `O(λ²)` for the even-powered SR / GR / Coulomb charts.
2. **Falsification exclusion threshold** `λ_max`, located by deterministic log-space bisection: the smallest `λ > 0` at which `|f_λ − f_std| / |f_std|` exceeds `tol`.
3. **Explicit classification**: a sample `λ > λ_max` is `EXCLUDED_AT_REFERENCE_TOLERANCE`; a sample `λ < λ_max` is `NOT_EXCLUDED_AT_REFERENCE_TOLERANCE`.

Epistemic reading of the bound (`反証基準` / `FALSIFICATION_BOUND`):

- `λ > λ_max` would deviate from the standard 1L prediction beyond the stated reference tolerance and is therefore falsified / excluded under that bound.
- `λ < λ_max` is only not yet excluded at that tolerance.
- Neither flag is `PROVEN`, a physical-validity claim, or an experimental confirmation.
- Bridge entries remain `仮説` with `physical_validity: NOT_VERIFIED`.

The CLI `python3 falsification_benchmark.py --verify --json` emits deterministic JSON with a SHA-256 digest, check counts, per-bridge CODATA constants, convergence order, `λ_max`, and the epistemic guardrails above.

---

## 6. Arbitrary-precision, interval enclosures, and the C99 reference kernel

Implementation: `precision_and_interval_audit.py` (`PACKAGE_VERSION = "4.104"`) and `kernels/sakagami_kernel.c`.  
Scope labels: `観測` / `NUMERICAL_PRECISION_AUDIT` / `LOCAL_BENCHMARK_ONLY`.  
Bridge entries remain `仮説` with `physical_validity: NOT_VERIFIED`.

This layer measures rounding error of the written formulas. A verified enclosure or a C vs Python binary64 match is a numerical observation. It is not a proof of physical reality, experimental confirmation, independent replication, or peer review.

### 6.1 High-precision decimal evaluation

The audit uses the Python 3.10+ standard-library `decimal` module with working precision `prec = 60` and reports 50 significant digits. Evaluated quantities:

- `c_bias = 1/(6√3)`
- `κ = c_bias × √3 = 1/6`
- the historical record `sqrt(2/3) = 0.81649658…` kept as `RESOLVED_INPUT_ERROR`
- each of the 9 special-bridge evaluators at the catalog default inputs and `λ = 10⁻³`

IEEE-754 binary64 outputs of the same formulas are compared with the 50-digit values. The audit records absolute error `|f64 − hp|`, relative error, and ULP-scale bounds. Every binary64 output must fall inside its verified error envelope. For cancellation charts such as Schwarzschild redshift `z = 1/√(1 − r_s/r) − 1`, the envelope is an absolute ULP bound on the O(1) intermediate as well as a relative bound.

### 6.2 Interval enclosures

Two enclosure paths are implemented:

1. **Pure-Python directed rounding.** Decimal arithmetic uses `ROUND_FLOOR` and `ROUND_CEILING`. Transcendental functions (`sqrt`, `ln`, `exp`) are evaluated at guard precision 80 and then rounded outward. This path has zero mandatory dependencies and works offline.
2. **`mpmath.iv`**, used when `mpmath` is installed (`precision` extra). Interval endpoints are converted at the reporting precision.

Each reported enclosure `[lo, hi]` must satisfy `lo ≤ val ≤ hi` for the corresponding 50/60-digit value. If `mpmath` is absent, the decimal directed-rounding enclosure remains the verified fallback.

### 6.3 Pure-C99 reference kernel

`kernels/sakagami_kernel.c` is a standalone C99 implementation of `c_bias = 1.0 / (6.0 * sqrt(3.0))` and the 9 bridged evaluators. It uses only `<math.h>`, `<stdio.h>`, `<stdlib.h>`, `<stdint.h>`, and `<time.h>`. The required compile line is

```bash
gcc -O3 -Wall -Wextra -Werror -std=c99 kernels/sakagami_kernel.c -lm
```

The kernel prints machine-readable JSON for `--verify` and `--bench <N>`. It does not hardcode pass assertions. The Python audit compiles the kernel when `gcc` is on `PATH`, reports `c_kernel_available: true/false`, and checks C `double` vs Python `float64` relative error `≤ 10⁻¹²`. `--benchmark-c` records observed local throughput (evals/sec), wall time, maximum absolute C vs Python error, and peak RSS (`ru_maxrss`). Those figures are `LOCAL_BENCHMARK_ONLY`.

The CLI `python3 precision_and_interval_audit.py --verify --json` emits deterministic JSON with a SHA-256 digest. Wall-clock timing is omitted from `--verify`; `--benchmark-c` keeps timing in the benchmark payload.

---

## 7. What is verified and what is not verified

### 7.1 Verified in this repository (computational scope)

These checks apply to the written code and selected inputs. They are not physical proofs.

1. **Numeric unit tests** (`pytest`): selected-input comparisons against analytic values and known identities for the core equations; catalog, lattice-address, bridge, HPC, and metadata regression tests. Laboratory v3.500 added a parametrized matrix over all 111 catalog equations, the 9 special bridges across coupling regimes, and lazy `4 × 11^111` boundary samples. Laboratory v3.600 added `property_scale_harness.py` and dense parametrized sweeps for catalog parameters, bridge `(input, λ)` points, and lazy lattice bijections. Laboratory v3.700 adds `sharded_invariant_scale.py`. Laboratory v3.800 adds `kernels/sharded_invariant_kernel.c` and `c99_sharded_audit_bridge.py`. Laboratory v3.900 adds `scaling_recipe.py` and `scaling_recipe_bridge.py`. Laboratory v4.000 adds sharded-run guards and a structural 11,111-equation hierarchy. Laboratory v4.100 adds equation-bridge metadata, dimensional/finiteness/boundary checks, recorded correspondences, and a searchable index. Pytest collected test items remain distinct from sharded verified invariant cases. Those tests check written invariants, numerical error bounds, and epistemic labels. They are not physical proofs. Test counts are not a physical-validity metric.
2. **Numeric `λ = 0` recovery** (`earth_1l_special_bridge.py --verify`): each of the 9 bridges recovers its standard 1L evaluator on default open-domain inputs, within the implemented floating-point tolerances. Boundary guards for `λ > 0` return finite values on the listed singular inputs.
3. **Symbolic `λ → 0` algebraic limits** (`symbolic_verification.py --verify`, extra `symbolic`): SymPy checks `lim_{λ→0} f_λ(x) = f_std(x)` for the 9 written bridge formulas, first-order `O(λ)` series about `λ = 0`, dimensional equality of each standard/bridged pair, and numeric agreement with the floating-point implementation at representative `λ` with relative error `< 10⁻¹²`. Scope label: `ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY`. Limit identities are recorded as `観測` / `SYMBOLIC_LIMIT_VERIFIED` about the written formulas. Bridge entries remain `仮説`.
4. **Deterministic SHA-256 HPC sharding** (`hpc_supercomputer_bridge.py --verify`): local multi-shard execution, merge of shards `0..num_shards-1`, rejection of missing/duplicate/tampered shards, digest comparison, `λ = 0` recovery inside sweeps, and lazy lattice sampling. Status: `LOCAL_VERIFIED_READY_FOR_EXTERNAL_HPC`.
5. **CODATA 2022 falsification exclusion-zone benchmark** (`falsification_benchmark.py --verify`): exact and recommended CODATA 2022 constants, empirical convergence order of the 9 bridges, deterministic `λ_max` bisection, and the above/below classification against documented reference tolerances. Scope label: `FALSIFICATION_BOUND` / `反証基準`. A coupling below `λ_max` is not a proof of physical validity.
6. **Arbitrary-precision / interval audit and C99 kernel** (`precision_and_interval_audit.py --verify`): 50-digit decimal values, directed-rounding and optional `mpmath.iv` enclosures, binary64 error envelopes, and optional C vs Python parity. Scope labels: `NUMERICAL_PRECISION_AUDIT` / `LOCAL_BENCHMARK_ONLY`. Rounding-error bounds do not establish physical truth.
7. **Property-scale harness** (`property_scale_harness.py --verify`): sampled symmetric resonance-matrix entries with `|S(i,j) − S(j,i)| ≤ 10⁻¹⁵`, finite bounded damped circulation orbits, the `fatigue ≥ 0.8` rest-guard transition, and SHA-256 seed-key reproducibility. These checks are deterministic regression coverage. They do not establish physical validity.
8. **Sharded invariant scale** (`sharded_invariant_scale.py --verify`): 1,111,111 deterministic cases across 112 shards, streamed without materializing the full case list. Each case checks epistemic labels, alpha/fatigue ranges, peg deltas, `|S(i,j) − S(j,i)| ≤ 10⁻¹⁵`, finite bounded damped circulation, and rest-guard accounting. Pytest collects one item per shard. The 1,111,111 figure is the sharded invariant-case count, not the pytest collection count. These checks are deterministic regression coverage. They do not establish physical validity.
9. **C99 sharded audit bridge** (`c99_sharded_audit_bridge.py --verify`): compiles `kernels/sharded_invariant_kernel.c` with `gcc -O3 -Wall -Wextra -Werror -std=c99 -ffp-contract=off -pthread -lm`, cross-checks 1,111,111 cases against the Python engine, checks 1-thread vs multi-thread determinism, and runs an 11,111,111-case C99 scale audit with a Python-recomputed `batch_digest`. Three metrics stay distinct: pytest collected items, CI-verified sharded cases, and an optional local 8-core Intel Xeon reference benchmark of 4,444,444,444 cases. The local benchmark is a single-run observation, not a per-PR CI job and not an external supercomputer run. C vs Python agreement does not establish physical truth.
10. **Scaling recipe** (`scaling_recipe_bridge.py --verify`): closed-form `rest_gated_cases`, orbit-symmetry reduction, counter-based indexing, integer digested fields with `-ffp-contract=off`, mask-based SIMD digest parity, Merkle aggregation, checkpoint/restart, CUDA source labelled `NOT_EXECUTED`, CPU emulation, and a seeded 0.01% spot-check. The `10^20` core-hour figure is `推論` from measured per-core throughput. No `10^20`-case, GPU, Fugaku, or external supercomputer run occurred.
11. **Sharded-run guards and 11,111-equation hierarchy** (`sharded_run_guard.py`, `sakagami_equations_11111.py --hierarchy-json`): resource stops are distinct from genuine mismatches and are retryable within a bound; resume rejects finalized or failed ledgers; checkpoint locks are released; host `MemAvailable` is diagnostic only. The 11,111 equations map onto core / base-hypothesis / correction-family / mode ranges. eq9–eq11111 remain `仮説` / `NOT_VERIFIED`. Recorded digests and Merkle roots stay unchanged.
12. **Equation bridge catalog** (`equation_physics_bridge.py --verify`): symbols, domains, SI dimensions, finiteness, documented boundary behaviour, correspondences that actually hold, and falsifiability notes for eq1–eq11111. Correction equations inherit family metadata. A recorded correspondence is an algebraic or identity statement about the written formula, not a physical-validity claim. Where no correspondence exists, the record says so.

### 7.2 Not verified

- Physical validity of any Sakagami formula, bridge, lattice state, or naming entry (`physical_validity: NOT_VERIFIED`)
- Experimental confirmation
- Independent third-party replication
- Peer review
- Mathematical proof of the Riemann hypothesis or any other Millennium problem
- Execution of this code on Fugaku or any other external supercomputer (`hpc_fugaku_executed: false`, `hpc_external_supercomputer_executed: false`)
- Consistency of the core equations for all inputs, or mathematical convergence of eq8
- Geometric origin of `c_bias`

Historical hardcoded pass-banner labels, if they appear in older notes, are not live measurements. Test counts, search ranking, and local audit scores are not physical-validity metrics.

---

## 8. Minimal reproducible example

One-command install of the stdlib package, then the laboratory extras used by the public checks:

```bash
python3 -m pip install --no-build-isolation --no-deps -e .
python3 -m pip install -e ".[dev,precision]"
sakagami-bridge --verify --json
sakagami-hpc --verify --json
sakagami-symbolic --verify --json
sakagami-falsification --verify --json
sakagami-precision --verify --json
sakagami-property-harness --verify --json
sakagami-sharded-invariants --verify --json
sakagami-c99-sharded-audit --verify --json
pytest -q
```

Equivalent module entry points:

```bash
python3 earth_1l_special_bridge.py --verify --json
python3 hpc_supercomputer_bridge.py --verify --json
python3 symbolic_verification.py --verify --json
python3 falsification_benchmark.py --verify --json
python3 precision_and_interval_audit.py --verify --json
python3 property_scale_harness.py --verify --json
python3 sharded_invariant_scale.py --verify --json
python3 c99_sharded_audit_bridge.py --verify --json
python3 precision_and_interval_audit.py --benchmark-c --json
gcc -O3 -Wall -Wextra -Werror -std=c99 kernels/sakagami_kernel.c -lm
gcc -O3 -Wall -Wextra -Werror -std=c99 -ffp-contract=off -pthread kernels/sharded_invariant_kernel.c -lm
```

The base install has zero mandatory runtime dependencies so that the 1L bridge and HPC runner remain usable offline with the Python 3.10+ standard library. Core equation evaluators that import NumPy still require NumPy from `requirements.txt`. `sakagami-symbolic` requires the optional extra `symbolic` (`sympy>=1.12`).

Passing these commands confirms that the selected computational checks ran. It does not establish physical validity.

---

## 9. 日本語要約

本仕様書は、Verification Laboratory v4.104 の記号・単位・定義域と、実装済み検算の範囲を記す。物理的意味、独立再現、査読、リーマン予想の証明、富岳など外部スーパーコンピュータでの実行は主張しない。

- `c_bias = 1/(6√3)` は第8式を 1 にするための正規化であり、幾何学的由来は未確認である。
- 過去記録 `0.81649658 = sqrt(2/3)` は入力ミスであり、状態は `RESOLVED_INPUT_ERROR` として保持する。
- 第1〜8式は選択入力の数値検算対象、第9式以降・`11^111` 格子・`4 × 11^111` 命名は `仮説` である。`11**111` および `4 * 11**111` は全列挙しない。
- 1L地球圏特殊ブリッジは 9 件すべて `仮説` / `HYPOTHESIS_BRIDGE` / `NOT_VERIFIED`。`λ = 0` では開領域の標準 1L 式へ戻り、`λ > 0` では境界入力を有限値で評価する。これは既存物理の反証・置換ではない。
- 検証済みなのは、選択入力の数値単体テスト、SymPy による `λ → 0` の代数極限、決定論的 SHA-256 HPC シャードのローカル検査、および CODATA 2022 定数を錨にした反証基準ベンチマークである。物理的妥当性は未検証である。
- `λ_max` を超える `λ` は、当該参照許容差のもとで標準 1L 予測から外れるため除外される。`λ_max` 未満は、その許容差ではまだ除外されていないだけであり、物理的に証明されたことにはならない。
- 任意精度・区間演算・C99 カーネルの結果は数値誤差境界とローカルスループットの観測（`観測` / `NUMERICAL_PRECISION_AUDIT` / `LOCAL_BENCHMARK_ONLY`）であり、物理的真理の証明ではない。ブリッジは `仮説` / `NOT_VERIFIED` のままである。
- プロパティスケール検査と 10,000 件超の pytest 通過は決定論的な回帰確認であり、物理的妥当性の証明ではない。
- シャード不変条件検査の 1,111,111 件は 112 シャードで検査するケース数であり、pytest の収集テスト件数とは別である。どちらも物理的妥当性の証明ではない。
- C99 シャード監査は Python 実装との数値・ダイジェスト照合であり、物理的真理の証明ではない。pytest 収集件数、CI のシャード検査件数、任意のローカル Xeon ベンチマーク件数は区別する。ローカルベンチマークは毎 PR の CI では実行せず、外部スーパーコンピュータでの実行記録でもない。
- 観測・推論・仮説・比喩（詩型）を区別する。

引用: Tetsushi Sakagami, sakagami-circulation-equations (GitHub). 要約時は `llms.txt` の Status 節を用いる。
