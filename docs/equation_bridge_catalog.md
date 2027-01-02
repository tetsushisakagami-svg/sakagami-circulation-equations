# Equation bridge catalog / 式ブリッジ目録

Verification Laboratory v4.105. The catalog file `equations_111_catalog.json` keeps its own `laboratory_version` `2.300`; that field is the catalog version, not the public laboratory version.

This catalog records symbols, domains, SI dimensions, correspondences, and falsifiability notes.
eq1-eq8 remain `観測・数値検算対象`. eq9-eq11111 remain `仮説` / `NOT_VERIFIED`.
A correspondence is listed only when the written formula actually reduces to a named identity or theorem.
Where no correspondence exists, the record says so. Correspondences are not physical proofs.

Machine-readable index: [`equations_bridge_index.json`](https://raw.githubusercontent.com/tetsushisakagami-svg/sakagami-circulation-equations/main/equations_bridge_index.json).
Lookup: `python3 equation_physics_bridge.py --equation eq13 --json`.
Search: `python3 equation_physics_bridge.py --search Cassini`.

The full 11,111-row dump is not stored in git. Correction equations inherit family metadata.

## Coverage

- Main 111 equations with symbols, domains, and SI units: 111
- Main 111 with a holding correspondence: 103
- Main 111 with no established correspondence: 8
- All 11,111 with inherited or dedicated metadata: 11111
- All 11,111 with a holding correspondence: 11103
- All 11,111 with no established correspondence: 8

Past record `0.81649658` (`RESOLVED_INPUT_ERROR`) is retained.
`c_bias = 1/(6*sqrt(3))` is a normalization; its geometric origin is unconfirmed.

## Main 111 equations

| ID | Name | Family | Correspondence | Holds | Falsifiability |
|---|---|---|---|---|---|
| `eq1` | Quantum zero-deviation alignment | `core` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq2` | Lagrangian latent interference | `core` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq3` | Group laminar-flow connection | `core` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq4` | Fibonacci matrix determinant | `core` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq5` | Phase stability | `core` | `NUMERICAL_DIAGNOSTIC` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq6` | Time-reversal symmetry | `core` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq7` | Phase tensor norm | `core` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq8` | Holonomic recirculation integral | `core` | `NORMALIZATION_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq9` | Sakagami-Dirac information coupling | `existing_supplement` | `NO_CORRESPONDENCE` | False | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq10` | Sakagami-Riemann meaning-reversal map | `existing_supplement` | `KNOWN_MATHEMATICAL_VALUE` | True | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq11` | Tokoyo 111 m resonance field | `existing_supplement` | `NO_CORRESPONDENCE` | False | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq12` | Integrated convergence operator | `existing_supplement` | `ALGEBRAIC_LIMIT_RECOVERY` | True | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq13` | Cassini residual | `fibonacci_golden` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq14` | Golden-ratio quadratic residual | `fibonacci_golden` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq15` | Binet formula residual | `fibonacci_golden` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq16` | Golden-ratio decay amplitude | `fibonacci_golden` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq17` | Fibonacci ratio deviation from phi | `fibonacci_golden` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq18` | Maximum Cassini residual | `fibonacci_golden` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq19` | Golden-ratio reciprocal residual | `fibonacci_golden` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq20` | Sum of inverse golden powers | `fibonacci_golden` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq21` | Lucas number | `fibonacci_golden` | `KNOWN_MATHEMATICAL_VALUE` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq22` | Squared determinant unit residual | `fibonacci_golden` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq23` | Golden conjugate sum residual | `fibonacci_golden` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq24` | Fibonacci recurrence residual | `fibonacci_golden` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq25` | Sine mean mode | `harmonic_trig` | `MATHEMATICAL_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq26` | Cosine mean mode | `harmonic_trig` | `MATHEMATICAL_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq27` | Pythagorean trigonometric residual | `harmonic_trig` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq28` | Mode-1 field bias deviation | `harmonic_trig` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq29` | Sine orthogonality integral | `harmonic_trig` | `MATHEMATICAL_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq30` | Golden harmonic amplitude sum | `harmonic_trig` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq31` | Cosine evenness residual | `harmonic_trig` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq32` | Sine oddness residual | `harmonic_trig` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq33` | Sine RMS | `harmonic_trig` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq34` | Composite-field mean bias deviation | `harmonic_trig` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq35` | High-mode maximum amplitude | `harmonic_trig` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq36` | Sine-cosine cross mean | `harmonic_trig` | `MATHEMATICAL_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq37` | Trace of the Fibonacci matrix | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq38` | Principal eigenvalue of Q | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq39` | Secondary eigenvalue of Q | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq40` | Spectral-radius residual of Q^n | `matrix_spectral` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq41` | Frobenius norm of Q | `matrix_spectral` | `KNOWN_MATHEMATICAL_VALUE` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq42` | Characteristic polynomial residual at phi | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq43` | Determinant of Q | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq44` | Cayley-Hamilton residual | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq45` | Matrix-power Fibonacci entry residual | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq46` | Condition number of Q | `matrix_spectral` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq47` | Trace-Lucas residual of Q^n | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq48` | Singular-value product residual | `matrix_spectral` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq49` | Normalization bias constant | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq50` | Bias normalization identity residual | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq51` | Equation 8 at canonical bias | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq52` | Inverse-bias normalization residual | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq53` | Equation 8 under scaled bias | `bias_normalization` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq54` | Equation 8 gap from 1 | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq55` | Normalization product | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq56` | Bias times square root of 3 | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq57` | Equation 8 gap after bias perturbation | `bias_normalization` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq58` | Tensor-norm normalization residual | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq59` | Reciprocal of the normalization denominator | `bias_normalization` | `NORMALIZATION_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq60` | Bias-to-floor ratio | `bias_normalization` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq61` | Exponential damping factor | `damping_fatigue` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq62` | Golden decay times fatigue damping | `damping_fatigue` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq63` | Fatigue-damped circulation rate | `damping_fatigue` | `NO_CORRESPONDENCE` | False | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq64` | Fatigue-aware floor | `damping_fatigue` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq65` | Logistic fatigue damping | `damping_fatigue` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq66` | Residual energy after discrete damping | `damping_fatigue` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq67` | Hyperbolic-tangent fatigue damping | `damping_fatigue` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq68` | Fatigue-damped mode amplitude | `damping_fatigue` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq69` | Cumulative golden fatigue damping | `damping_fatigue` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq70` | Fatigue recovery factor | `damping_fatigue` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq71` | Fatigue-normalized phase residual | `damping_fatigue` | `NO_CORRESPONDENCE` | False | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq72` | Bounded equation-12 correction | `damping_fatigue` | `ALGEBRAIC_LIMIT_RECOVERY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq73` | Mode-1/mode-2 correlation | `coupled_modes` | `NO_CORRESPONDENCE` | False | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq74` | Mean field times tensor norm | `coupled_modes` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq75` | Mode-1/mode-2 cross integral | `coupled_modes` | `NUMERICAL_DIAGNOSTIC` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq76` | Mode energy sum | `coupled_modes` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq77` | Equation 8 analytic coupling residual | `coupled_modes` | `NORMALIZATION_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq78` | Perturbation-phase coupling | `coupled_modes` | `NO_CORRESPONDENCE` | False | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq79` | Golden-weighted mode mixture | `coupled_modes` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq80` | Adjacent-mode overlap | `coupled_modes` | `NO_CORRESPONDENCE` | False | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq81` | Fibonacci-weighted sine coupling | `coupled_modes` | `MATHEMATICAL_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq82` | Composite field-tensor coupling mean | `coupled_modes` | `NORMALIZATION_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq83` | Two-mode phase-lock residual | `coupled_modes` | `MATHEMATICAL_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq84` | Cross-mode RMS | `coupled_modes` | `NO_CORRESPONDENCE` | False | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |
| `eq85` | Equation 8 on a coarse grid | `grid_refinement` | `NORMALIZATION_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq86` | Equation 8 on a fine grid | `grid_refinement` | `NORMALIZATION_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq87` | Equation 8 grid-refinement gap | `grid_refinement` | `NUMERICAL_DIAGNOSTIC` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq88` | Equation 5 grid-refinement gap | `grid_refinement` | `NUMERICAL_DIAGNOSTIC` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq89` | Equation 7 grid deviation from sqrt(3) | `grid_refinement` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq90` | Trapezoid versus analytic equation-8 gap | `grid_refinement` | `NORMALIZATION_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq91` | Grid spacing | `grid_refinement` | `KNOWN_MATHEMATICAL_VALUE` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq92` | Equation 1 on a 2000-point grid | `grid_refinement` | `KNOWN_MATHEMATICAL_VALUE` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq93` | Equation 8 error refinement ratio | `grid_refinement` | `NUMERICAL_DIAGNOSTIC` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq94` | Discrete cosine-gradient residual | `grid_refinement` | `NUMERICAL_DIAGNOSTIC` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq95` | Endpoint periodicity residual | `grid_refinement` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq96` | Discrete-continuous cosine-mean gap | `grid_refinement` | `MATHEMATICAL_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq97` | Sine time-reversal residual | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq98` | Cosine reversal residual | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq99` | Equation 6 failure gap | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq100` | Conservation integral of cosine derivative | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq101` | Forward-backward equation-8 gap | `conservation_gap` | `NUMERICAL_DIAGNOSTIC` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq102` | Trigonometric energy conservation gap | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq103` | Determinant sign-flip residual | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq104` | Golden-ratio round-trip residual | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq105` | Reverse-mode field oddness residual | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq106` | Tensor-norm variance | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq107` | Perturbation reversibility gap | `conservation_gap` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq108` | Equation 8/12 holonomy gap | `conservation_gap` | `ALGEBRAIC_LIMIT_RECOVERY` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq109` | Mean of selected diagnostic residuals | `composite_hypothesis` | `MATHEMATICAL_IDENTITY` | True | `IMPLEMENTATION_IDENTITY_CHECK` |
| `eq110` | Maximum conservation gap | `composite_hypothesis` | `NUMERICAL_DIAGNOSTIC` | True | `SELECTED_INPUT_NUMERICAL_CHECK` |
| `eq111` | Composite hypothesis circulation index | `composite_hypothesis` | `ALGEBRAIC_LIMIT_RECOVERY` | True | `NOT_CURRENTLY_FALSIFIABLE_AS_PHYSICS` |

## Correction families

| Family | Range | Formula | Correspondence |
|---|---|---|---|
| `additive_mode` | eq112-eq1111 | `b + alpha * sin(phase) * c_bias` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `multiplicative_damped` | eq1112-eq2111 | `b * (1 + alpha * cos(phase))` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `golden_blend` | eq2112-eq3111 | `(1-alpha)*b + alpha * phi/(1+t)` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `bias_sensitivity` | eq3112-eq4111 | `b + alpha * tanh(b) * c_bias * cos(phase)` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `harmonic_mode` | eq4112-eq5111 | `b + alpha*(sin^2(phase)+cos^2(phase)-1) + alpha*1e-6*sin(phase)` | `MATHEMATICAL_IDENTITY` |
| `eq8_residual` | eq5112-eq6111 | `b + alpha * tanh(eq8 - b) * sin(phase)` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `phase_rotation` | eq6112-eq7111 | `b * cos(alpha * phase) + alpha * sin(phase)` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `fibonacci_scale` | eq7112-eq8111 | `b + alpha * sin(phase) / phi` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `core_mix` | eq8112-eq9111 | `(1-alpha)*b + alpha * mean(eq1..eq8) * cos(phase)` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `grid_decay` | eq9112-eq10111 | `b * exp(-alpha * t) + alpha * PHYSICAL_FLOOR * sin(phase)` | `ALGEBRAIC_LIMIT_RECOVERY` |
| `composite_clip` | eq10112-eq11111 | `b + alpha * tanh(eq1 + eq7/sqrt(3) - 1 + c_bias*sin(phase))` | `ALGEBRAIC_LIMIT_RECOVERY` |

## Limits

- Finite numerical values are not physical validation.
- Names such as Dirac, Riemann, Lagrangian, and quantum are implementation labels unless a correspondence is recorded.
- Physical meaning, independent replication, and peer review remain unverified.
