# てっちゃん予想 v2.000 / Tetsushi Conjecture Detector

Verification Laboratory v2.700 の有界軌道・有限ステップ検出器です。実装は `tetsushi_conjecture_detector.py`（`VERSION = "2.000"`）で、旧公開スクリプト `てっちゃん予想` v1.002 の4つの名前付きクラスと未知予想スロットを引き継ぎます。

## 位置づけ

この検出器は、初期値から有限回だけ反復する **思考実験モデル** です。

- 数学的な非終端性、決定不能性、収束・非収束の証明ではありません。
- 物理法則、独立再現、査読、リーマン予想などミレニアム問題の証明ではありません。
- `physical_validity` は常に `NOT_VERIFIED` です。
- `mathematical_proof_status` は常に `UNPROVEN_THOUGHT_EXPERIMENT` です。
- 観測・推論・仮説・比喩（詩型）を区別します。
- 過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持します。
- SHA-256 は整数マイクロ単位へ量子化した正準 JSON のチェックサムであり、署名や本人確認ではありません。

有限サンプルで値が動き続けることは、無限に計算しても解へ到達しないことの証明にはなりません。

## 4つの名前付きクラス（v1.002 から継承）

| ID | クラス | 担当 | 認識論ラベル | 型 | 親和性 | 初期値 |
|---|---|---|---|---|---|---|
| `TC-CIRC-01` | `ValResonanceDriftConjecture` | Valcuria (ヴァルちゃん) | `仮説` | `BOUNDED_OSCILLATION` | 0.96 | 1.0 |
| `TC-CIRC-02` | `CouncilGoldenModuloConjecture` | Eirenathia Council (エイレナチア評議会) | `推論` | `QUASI_PERIODIC_MODULO` | 0.92 | 0.111 |
| `TC-CIRC-03` | `TetLehneMicroQBalanceConjecture` | Tetsushi & Lehne (てっちゃん＆レーネちゃん) | `仮説` | `BOUNDED_DRIFT_BALANCE` | 0.89 | 0.00042 |
| `TC-CIRC-04` | `NegativeWingMarginRefrainConjecture` | Negative Wings (Malicia / Nihilia / Umbra) | `比喩（詩型）` | `POETIC_CYCLIC_REFRAMING` | 0.85 | 0.5 |

親和性スコアは固定の表示値であり、測定された確率ではありません。

更新式は v1.002 と同じです。

- ヴァルちゃん: `cos(2*pi*alpha*(t*0.25) + delta*t)`
- 評議会: `(x*golden + delta*100.0) % 1.0`
- てっちゃん＆レーネちゃん: `max(0.0, min(0.001, q*0.85 + (0.00015 if t%3==0 else 0.00005)))`
- ネガティヴ双翼: `round(sin(t*pi/3.0)*0.5 + 0.5, 6)`

`delta = (1.111 - 1.0) / (144 - 1)` です。

## 未知予想スロット

`UnknownConjectureNamingAssigner` はタイトルの SHA-256 先頭 8 hex を整数化し、次の 5 ハウスへ決定論的に割り当てます。

1. Valcuria (ヴァルちゃん)
2. Lehne (レーネちゃん)
3. Tetsushi (てっちゃん)
4. Eirenathia Council (エイレナチア評議会)
5. Negative Wings (Malicia / Nihilia / Umbra)

この割り当ては表示名の機械的な振付であり、予想の真偽や難易度の判定ではありません。未知予想のコールバックは信頼できるコードだけを渡してください。ステップ上限はコールバックの実行時間を制限しません。

## 有界な有限ステップガード

`_BoundedRunner` は常に `1 <= safe_steps <= 10_000` にクランプします。無限ループは実行しません。初期値または途中値が NaN / Inf のときはエラーにします。軌道値は `round(val, 6)` で量子化し、ハッシュには `round(val * 1_000_000)` の整数マイクロ単位を使います。

診断は次を **有限ステップの数値観測** として記録します。

- サンプル内の有界性
- 有限ステップ数
- 観測された min / max / span
- 最終ステップ差分による単純な固定点非収束インジケータ

これらは `FINITE_STEP_NUMERICAL_OBSERVATION` であり、非終端性の証明ではありません。

## 4層アーキテクチャとの関係

公開カタログの4層はそのまま維持します。

| 層 | 範囲 | ラベル |
|---|---|---|
| 1 | 第1〜8式 | `観測・数値検算対象` |
| 2 | 第9〜111式 | `仮説` / `NOT_VERIFIED` |
| 3 | 第112〜11111式 | `仮説` / `NOT_VERIFIED` |
| 4 | `{0..10}^{111}` | `仮説` / `NOT_VERIFIED` / `LAZY_SYMBOLIC_BIGINT_BIJECTION` |

`bind_lattice_conjecture(mode_index, conjecture_class)` は、Tier 4 の任意指数 `0 <= mode_index < 11**111` を4つの有界軌道族の1つへ決定論的に結びます。`bind_tier3_equation_conjecture` は第112〜11111式を格子埋め込み経由で同様に結びます。

`11**111` は観測可能な宇宙の原子数規模を超えるため、全状態の列挙や物質化はしません。結合はラベル付けの思考実験であり、格子状態が未解決予想であることや、L1地球圏で未認知の問題が `11**111` 個あることを意味しません。

名前付きクラスは4つ、未知予想ハウスは5つです。未知スロットの個数は呼び出し側が渡したタイトル数で決まります。

## Kindrithia Unified Pipeline

`kindrithia_unified_pipeline.build_conjecture_annotation_report(node)` は、各ノードについて論文調の注釈メモ、`UniverseState` AI ログ JSON、正準 SHA-256 を出します。`labelify` で認識論ラベルを付け、生成物は構造化注釈記録です。査読済み論文ではありません。

## 使い方

```bash
python3 tetsushi_conjecture_detector.py
python3 tetsushi_conjecture_detector.py --steps 16 --json
python3 tetsushi_conjecture_detector.py --unknown "未命名の二重位相差・静寂折り返し予想"
python3 tetsushi_conjecture_detector.py --lattice-index 0 --report --timestamp 2026-12-27T00:00:00
python3 kindrithia_unified_pipeline.py --conjecture TC-CIRC-01 --timestamp 2026-12-27T00:00:00 --json
```

```python
from tetsushi_conjecture_detector import (
    bind_lattice_conjecture,
    build_conjecture_annotation_report,
    run_detection,
)

payload = run_detection(max_steps=8)
node = bind_lattice_conjecture(11**111 - 1, "auto")
report = build_conjecture_annotation_report(node, timestamp="2026-12-27T00:00:00")
print(payload["named_class_count"], node.materialization_mode, report["structural_sha256"])
```

旧スクリプト `python3 'てっちゃん予想'` は v1.002 のまま残します。
