# 阪上循環方程式群 11111式 仮説補正カタログ

Verification Laboratory v4.106 における、物質化済み 11111 式カタログの機械可読説明です。第112〜11111式は 11^111 格子の正準参照部分集合です。

## 位置づけ

- 第1〜8式は既存の主要8式で、選択した入力についての数値検算対象です。ラベルは `観測・数値検算対象` です。
- 第9〜111式は 111式カタログの補講仮説です。ラベルは `仮説` / `HYPOTHESIS` です。
- 第112〜11111式は、111式基盤と主要8式の不変量に対する決定論的な補正・拡張仮説です。ラベルは `仮説` / `HYPOTHESIS` です。
- 物理的意味、独立再現、査読は未検証です。`physical_validity` は `NOT_VERIFIED` です。
- 有限な数値が出ることは、物理法則・証明・独立再現を意味しません。
- 観測・推論・仮説・比喩を区別します。
- 過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持します。
- `c_bias = 1/(6*sqrt(3))` は第8式を 1 にするための正規化であり、幾何学的由来は未確認です。

## 件数

`11111 = 8 core + 103 base hypotheses + 11000 correction hypotheses`

## 補正格子の全単射

第112〜11111式は、11 補正族 × 1000 モードです。

```
N = 112..11111
offset = N - 112
family_index = offset // 1000
mode = offset % 1000
base_number = 1 + (mode % 111)
```

| 範囲 | family | 件数 |
|---|---|---:|
| 第1〜111式 | 既存111式カタログの族 | 111 |
| 第112〜1111式 | `additive_mode` | 1000 |
| 第1112〜2111式 | `multiplicative_damped` | 1000 |
| 第2112〜3111式 | `golden_blend` | 1000 |
| 第3112〜4111式 | `bias_sensitivity` | 1000 |
| 第4112〜5111式 | `harmonic_mode` | 1000 |
| 第5112〜6111式 | `eq8_residual` | 1000 |
| 第6112〜7111式 | `phase_rotation` | 1000 |
| 第7112〜8111式 | `fibonacci_scale` | 1000 |
| 第8112〜9111式 | `core_mix` | 1000 |
| 第9112〜10111式 | `grid_decay` | 1000 |
| 第10112〜11111式 | `composite_clip` | 1000 |

合計 11111 式です。層・族・モードの階層索引は [equations_11111_hierarchy.md](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/equations_11111_hierarchy.md) と `equations_11111_hierarchy.json` です。記号・次元・対応関係・反証可能性の索引は [equation_bridge_catalog.md](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/equation_bridge_catalog.md) です。

## 公開ファイル

- `equations_11111_manifest.json`: 版、件数、族定義、格子仕様、代表サンプル、構造カタログの SHA-256。`catalog_digest_sha256` は式の文字列・整数メタデータだけをハッシュし、浮動小数点の評価値は含めない
- `sakagami_equations_11111.py`: `list_equations()`, `evaluate_equation()`, `evaluate_all()`, `evaluate_range()`, `summarize_catalog()`

完全な 11111 件 JSON は git に含めません。必要な場合は次でローカル生成します。

```bash
python sakagami_equations_11111.py --export-json /path/to/out.json
```

第9〜11111式を物理法則として提示しないでください。
