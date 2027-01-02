# Kindrithia Unified Pipeline v1.0

Verification Laboratory v4.106 の注釈・翻訳パイプライン説明です。実装は `kindrithia_unified_pipeline.py`、パッケージ ID は `KINDRITHIA-UNIFIED-PIPELINE-1.0` です。

## 位置づけ

このパイプラインは、公開カタログの 4 層すべてについて、決定論的な論文調の仮説注釈レポートと機械可読 AI ログを生成します。

| 層 | 範囲 | ラベル | 注釈レポートで明示すること |
|---|---|---|---|
| 1 | 第1〜8式 | `観測・数値検算対象` | 選択入力の数値検算。物理法則の証明ではない |
| 2 | 第9〜111式 | `仮説` | `physical_validity: NOT_VERIFIED` |
| 3 | 第112〜11111式 | `仮説` | 物質化済み 11×1000 参照スライス。`NOT_VERIFIED` |
| 4 | `{0..10}^{111}` | `仮説` | `LAZY_SYMBOLIC_BIGINT_BIJECTION`。全列挙しない |

生成物は次のバナーを付けた **構造化注釈記録** です。

```
[Kindrithia Unified Pipeline — Structured Annotation Record; physical_validity: NOT_VERIFIED for Tier 2–4]
```

査読済み論文、物理的に証明された法則、最終的な物理理論としては扱いません。観測・推論・仮説・比喩（詩型）は `labelify` で区別します。過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持します。

## 3層構造

1. **Logic Layer** (`KindrithiaLogic`): 既存の公理パターン検査に加え、層・ID 範囲・空でない公式・認識論ラベル・Tier 2–4 の `NOT_VERIFIED`・有限評価を fail-closed で検査します。
2. **Translation Layer**: 任意の式または格子指数を `UniverseState` に写し、AI ログ JSON / Markdown / SHA-256 を作ります。
3. **Publication Layer**: タイトル、著者、版、要約、平易な説明、数式座標、認識論ラベル、反証可能性、移植可能な構造 SHA-256、JSON 台帳を含む注釈メモを出します。

構造ダイジェストは文字列・整数メタデータと有効数字 10 桁の正準値だけをハッシュします。環境依存の浮動小数点 repr は使いません。SHA-256 はチェックサムであり、署名や独立再現の証明ではありません。

## 使い方

人間の読者、公開ホームページ、Valcuria System などの外部 AI は、同じ CLI または Python API を使えます。

```bash
python3 kindrithia_unified_pipeline.py --eq 1
python3 kindrithia_unified_pipeline.py --eq 112 --ai-log
python3 kindrithia_unified_pipeline.py --lattice-index 0 --json
python3 kindrithia_unified_pipeline.py --eq 9 --timestamp 2026-12-27T00:00:00 --json
python3 kindrithia_unified_pipeline.py --conjecture TC-CIRC-01 --timestamp 2026-12-27T00:00:00 --json
python3 kindrithia_unified_pipeline.py --lattice-4x-index 0 --timestamp 2026-12-27T00:00:00 --json
python3 kindrithia_unified_pipeline.py --lattice-mode 0 --base-class 0 --ai-log
```

```python
from kindrithia_unified_pipeline import generate_equation_annotation_report

report = generate_equation_annotation_report("eq111", timestamp="2026-12-27T00:00:00")
print(report["markdown"])
print(report["structural_sha256"])

lattice = generate_equation_annotation_report(
    lattice_index=11**55,
    timestamp="2026-12-27T00:00:00",
)
print(lattice["ai_log"]["body_hash"])
```

`--timestamp` を固定すると、同じ入力から同じ構造ハッシュを再計算できます。11^111 件の JSON ダンプは作成しません。格子状態は `--lattice-index` で必要なときだけ評価します。

第9式以降および格子状態を物理法則として提示しないでください。

てっちゃん予想 v2.100 のノードは `build_conjecture_annotation_report(node)` で同じ注釈形式にできます。有限ステップの軌道は非終端性の証明ではありません。4 × 11^111 座標は `build_lattice_4x_annotation_report` または `--lattice-4x-index` / `--lattice-mode` と `--base-class` で、`[仮説]` タグと SHA-256 封印付きの注釈メモおよび `UniverseState` AI ログを出せます。詳細は [tetsushi_conjecture.md](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/tetsushi_conjecture.md) を参照してください。
