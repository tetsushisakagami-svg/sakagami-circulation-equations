# 11111式の階層 / 11,111-equation hierarchy

Verification Laboratory v4.106 の構造索引です。件数と範囲は `sakagami_equations_11111.py` のカタログ構造から取ります。個々の式に新しい意味は付けません。

機械可読索引: [`equations_11111_hierarchy.json`](https://raw.githubusercontent.com/tetsushisakagami-svg/sakagami-circulation-equations/main/equations_11111_hierarchy.json)  
生成: `python3 sakagami_equations_11111.py --hierarchy-json`

## 位置づけ

- 第1〜8式: `観測・数値検算対象`
- 第9〜11111式: `仮説` / `HYPOTHESIS` / `physical_validity: NOT_VERIFIED`
- 階層上の位置はカタログ番地であり、物理的妥当性・独立再現・査読の主張ではない
- 長時間の数値検査があっても、仮説ラベルは上がらない
- 過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持する
- `c_bias = 1/(6*sqrt(3))` は第8式を 1 にするための正規化であり、幾何学的由来は未確認

## 件数

`11111 = 8 core + 103 base hypotheses + 11 correction families × 1000 modes`

| 層 | 範囲 | 件数 | ラベル |
|---|---|---:|---|
| core | 第1〜8式 | 8 | `観測・数値検算対象` |
| base_hypothesis | 第9〜111式 | 103 | `仮説` |
| correction_hypothesis | 第112〜11111式 | 11000 | `仮説` |

## 基盤カタログの族（第1〜111式）

範囲は `sakagami_equations_111.FAMILY_INFO` と同じです。

| 範囲 | family | 件数 | 層 |
|---|---|---:|---|
| 第1〜8式 | `core` | 8 | core |
| 第9〜12式 | `existing_supplement` | 4 | base_hypothesis |
| 第13〜24式 | `fibonacci_golden` | 12 | base_hypothesis |
| 第25〜36式 | `harmonic_trig` | 12 | base_hypothesis |
| 第37〜48式 | `matrix_spectral` | 12 | base_hypothesis |
| 第49〜60式 | `bias_normalization` | 12 | base_hypothesis |
| 第61〜72式 | `damping_fatigue` | 12 | base_hypothesis |
| 第73〜84式 | `coupled_modes` | 12 | base_hypothesis |
| 第85〜96式 | `grid_refinement` | 12 | base_hypothesis |
| 第97〜108式 | `conservation_gap` | 12 | base_hypothesis |
| 第109〜111式 | `composite_hypothesis` | 3 | base_hypothesis |

## 補正層（第112〜11111式）

全単射はリポジトリ実装と同じです。

```
N = 112..11111
offset = N - 112
family_index = offset // 1000
mode = offset % 1000
base_number = 1 + (mode % 111)
```

| 範囲 | family_index | family | モード | 件数 |
|---|---:|---|---|---:|
| 第112〜1111式 | 0 | `additive_mode` | 0〜999 | 1000 |
| 第1112〜2111式 | 1 | `multiplicative_damped` | 0〜999 | 1000 |
| 第2112〜3111式 | 2 | `golden_blend` | 0〜999 | 1000 |
| 第3112〜4111式 | 3 | `bias_sensitivity` | 0〜999 | 1000 |
| 第4112〜5111式 | 4 | `harmonic_mode` | 0〜999 | 1000 |
| 第5112〜6111式 | 5 | `eq8_residual` | 0〜999 | 1000 |
| 第6112〜7111式 | 6 | `phase_rotation` | 0〜999 | 1000 |
| 第7112〜8111式 | 7 | `fibonacci_scale` | 0〜999 | 1000 |
| 第8112〜9111式 | 8 | `core_mix` | 0〜999 | 1000 |
| 第9112〜10111式 | 9 | `grid_decay` | 0〜999 | 1000 |
| 第10112〜11111式 | 10 | `composite_clip` | 0〜999 | 1000 |

各補正式は `locate_equation(N)` でちょうど1箇所に写ります。完全な11111件JSONは git に含めません。

第9〜11111式を物理法則として提示しないでください。
