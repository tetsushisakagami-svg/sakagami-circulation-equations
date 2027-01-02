# 阪上循環方程式群 111式カタログ

Verification Laboratory v2.300 の機械可読カタログ説明です。

## 位置づけ

- 第1〜8式は既存の主要8式で、選択した入力についての数値検算対象です。
- 第9〜111式は主要8式とその構成要素から組み立てた補講仮説です。ラベルは `仮説` / `HYPOTHESIS` です。
- 物理的意味、独立再現、査読は未検証です。
- 過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持します。

## 族の内訳

| 範囲 | family | 件数 |
|---|---|---:|
| 第1〜8式 | `core` | 8 |
| 第9〜12式 | `existing_supplement` | 4 |
| 第13〜24式 | `fibonacci_golden` | 12 |
| 第25〜36式 | `harmonic_trig` | 12 |
| 第37〜48式 | `matrix_spectral` | 12 |
| 第49〜60式 | `bias_normalization` | 12 |
| 第61〜72式 | `damping_fatigue` | 12 |
| 第73〜84式 | `coupled_modes` | 12 |
| 第85〜96式 | `grid_refinement` | 12 |
| 第97〜108式 | `conservation_gap` | 12 |
| 第109〜111式 | `composite_hypothesis` | 3 |

合計 111 式です。件数はカタログから動的に数えます。

同じ formula 文字列の組が 4 組あります。eq14 と eq42、eq31 と eq98、eq32 と eq97、eq77 と eq90 です。名前と観点は違いますが、式の文字列は同じです。重複を除いた formula 文字列は 107 です。eq4 と eq43 は日本語名がどちらも「フィボナッチ行列式」ですが、式は違います。111 はカタログ項目数であり、互いに異なる式の個数ではありません。

## 公開ホームページ向けファイル

- `equations_111_catalog.json`: 式番号、和英名、族、KaTeX 向け公式、認識ラベル
- `sakagami_equations_111.py`: `list_equations()`, `evaluate_equation()`, `evaluate_all()`

第9〜111式を物理法則として提示しないでください。
