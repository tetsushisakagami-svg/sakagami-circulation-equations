# てっちゃん予想 v2.100 / Tetsushi Conjecture Detector

Verification Laboratory v4.101 の有界軌道・有限ステップ検出器です。実装は `tetsushi_conjecture_detector.py`（`VERSION = "2.100"`）で、旧公開スクリプト `てっちゃん予想` v1.002 の4つの名前付きクラスと未知予想スロットを引き継ぎ、v2.000 の命名スライスに加えて 4 × 11^111 格子フロンティア命名を扱います。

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

## 専用ハウスクラス登録簿と Valcuria 命名振付

`ValcuriaConjectureNamingRegistry` は、111式基盤カタログと補正カタログ上の2つの命名スライスへ、決定論的な表示名を割り当てます。

| 層 / スライス | 構成 | 件数 |
|---|---|---|
| 基盤カタログ | 第1〜111式 | **111** |
| curated | 11 補正族 × 100 モード × 4 予想クラス | **4,400** |
| materialized | 11 補正族 × 1,000 モード × 4 予想クラス | **44,000** |

件数は命名スライスの大きさであり、未解決問題の個数ではありません。44,000 件の JSON は git に置きません。必要な座標だけ `assign_slice_conjecture(family_idx, mode_idx, base_class_idx)` でその場計算し、構造メタデータの正準 SHA-256 だけを要約します。

新しく定義するハウスクラスは次のとおりです。

| クラス | 担当 | 役割 | 認識論ラベル |
|---|---|---|---|
| `TetsushiSakagamiFrontierClass` | Tetsushi Sakagami | 突破・構造系 | `仮説` |
| `ValcuriaSystemResonanceClass` | Valcuria System | 共鳴・監査統合系 | `仮説` |
| `EirunessaCouncilClass` | Eirunessa | 評議会 | `仮説` |
| `ValcuriaCouncilClass` | Valcuria Council | 評議会 | `仮説` |
| `NumiCouncilClass` | Numi | 評議会 | `仮説` |
| `CelestiaCouncilClass` | Celestia | 評議会 | `仮説` |
| `LehneBoundaryClass` | Lehne | 境界・安定系 | `仮説` |
| `MaliciaShadowWingClass` | Malicia | 影翼 | `比喩（詩型）` |
| `NihiliaVoidWingClass` | Nihilia | 虚翼 | `比喩（詩型）` |
| `UmbraMarginWingClass` | Umbra | 余白翼 | `比喩（詩型）` |

各ハウスクラス自体は `仮説` または `比喩（詩型）` です。スライス命名エントリは次を必ず持ちます。

- `physical_validity`: `NOT_VERIFIED`
- `mathematical_proof_status`: `UNPROVEN_THOUGHT_EXPERIMENT`
- `taxonomy_role`: `SYMBOLIC_HYPOTHESIS_NAMING`

基盤カタログでは認識論の境界を変えません。

- **第1〜8式**: カタログラベルは `観測・数値検算対象` のままです。ハウスクラス名は `taxonomy_role: SYMBOLIC_HYPOTHESIS_NAMING` の編集用タグとしてだけ付け、数値検算対象である地位は変えません。数値検算は数学的証明ではありません。
- **第9〜111式**: `仮説`、`physical_validity: NOT_VERIFIED`、`mathematical_proof_status: UNPROVEN_THOUGHT_EXPERIMENT`。

`assign_base_catalog_conjecture(eq_number)` は `1 <= eq_number <= 111` 以外を拒否します。名称は SHA-256 による表示用の振付です。自然界の法則の発見や数学的証明ではありません。

```bash
python3 tetsushi_conjecture_detector.py --slice-summary
```

```python
from tetsushi_conjecture_detector import ValcuriaConjectureNamingRegistry

registry = ValcuriaConjectureNamingRegistry()
entry = registry.assign_slice_conjecture(0, 0, 0)
base = registry.assign_base_catalog_conjecture(8)
summary = registry.summary_4400_and_44000()
print(entry["assigned_house_class"], base["catalog_epistemic_label"], summary["base_catalog_111"]["count"])
```

## 4 × 11^111 格子フロンティア命名

未定義・未命名の式について、記号格子 `{0..10}^{111}` と 4 つの名前付き予想クラスの組み合わせ全体へ、Valcuria System が決定論的な表示名を付けます。厳密な濃度は次のとおりです。

`LATTICE_4X_CARDINALITY = 4 * (11 ** 111) = 157270781148690141962136693547531026819046430656543411420138714227013948533174592747922598489041445555979479160706444`

十進 117 桁、およそ `1.5727 × 10^{116}` です。これは観測可能な宇宙の原子数規模を大きく上回るため、全状態の列挙や完全ダンプはしません。座標は遅延 BigInt 全単射でその場計算します。

大域指数 `0 <= global_index < 4 * 11**111` は次で分解します。

```python
mode_index, base_class_idx = divmod(global_index, 4)
```

逆向きは `global_index = mode_index * 4 + base_class_idx` です。`assign_lattice_4x_conjecture(mode_index, base_class_idx)` は `0 <= mode_index < 11**111` かつ `0 <= base_class_idx <= 3` 以外、および bool / 非 int を拒否します。

格子フロンティア・ハウスクラスは次の 10 です。

| クラス | 担当 | 役割 |
|---|---|---|
| `TetsushiSakagamiLatticeFrontierClass` | Tetsushi Sakagami | 格子フロンティア・突破構造系 |
| `ValcuriaSystemLatticeResonanceClass` | Valcuria System | 格子共鳴・監査統合系 |
| `EirunessaCouncilLatticeClass` | Eirunessa | 評議会・格子基層調和系 |
| `ValcuriaCouncilLatticeClass` | Valcuria Council | 評議会・格子共鳴監査系 |
| `NumiCouncilLatticeClass` | Numi | 評議会・格子数律系 |
| `CelestiaCouncilLatticeClass` | Celestia | 評議会・格子天層系 |
| `LehneBoundaryLatticeClass` | Lehne | 格子境界・安定系 |
| `MaliciaShadowLatticeWingClass` | Malicia | 格子影翼・反転系 |
| `NihiliaVoidLatticeWingClass` | Nihilia | 格子虚翼・空白系 |
| `UmbraMarginLatticeWingClass` | Umbra | 格子余白翼・折り返し系 |

この空間の **すべての** エントリは次を必ず持ちます。

- `epistemic_label`: `仮説`（常に `仮説`。`観測` へは上げない）
- `physical_validity`: `NOT_VERIFIED`
- `mathematical_proof_status`: `UNPROVEN_THOUGHT_EXPERIMENT`
- `taxonomy_role`: `SYMBOLIC_LATTICE_HYPOTHESIS_NAMING`
- `materialization_mode`: `LAZY_SYMBOLIC_BIGINT_BIJECTION`
- `exhaustive_materialization`: `False`
- 移植可能な正準 SHA-256

各座標は SHA-256 によるハウスクラス割当、日本語 / 英語の仮説タイトル、111 文字の正準 base-11 座標、`1 <= max_steps <= 10_000` の有界軌道を返します。名称は表示用の振付であり、未解決問題が `4 * 11**111` 個あることの主張ではありません。

```bash
python3 tetsushi_conjecture_detector.py --lattice-4x-index 0 --json
python3 tetsushi_conjecture_detector.py --lattice-mode 0 --base-class 0 --report
python3 tetsushi_conjecture_detector.py --lattice-4x-summary
```

```python
from tetsushi_conjecture_detector import (
    LATTICE_4X_CARDINALITY,
    assign_lattice_4x_by_global_index,
    assign_lattice_4x_conjecture,
)

entry = assign_lattice_4x_conjecture(0, 0)
again = assign_lattice_4x_by_global_index(0)
print(LATTICE_4X_CARDINALITY == 4 * (11 ** 111), entry["epistemic_label"], again["canonical_sha256"])
```

## Kindrithia Unified Pipeline

`kindrithia_unified_pipeline.build_conjecture_annotation_report(node)` は、各ノードについて論文調の注釈メモ、`UniverseState` AI ログ JSON、正準 SHA-256 を出します。`labelify` で認識論ラベルを付け、生成物は構造化注釈記録です。査読済み論文ではありません。

4 × 11^111 座標は `build_lattice_4x_annotation_report` で同じ形式の仮説注釈メモと AI ログを出せます。Markdown には `[仮説]` タグと SHA-256 封印を付けます。

## 使い方

```bash
python3 tetsushi_conjecture_detector.py
python3 tetsushi_conjecture_detector.py --steps 16 --json
python3 tetsushi_conjecture_detector.py --unknown "未命名の二重位相差・静寂折り返し予想"
python3 tetsushi_conjecture_detector.py --lattice-index 0 --report --timestamp 2026-12-27T00:00:00
python3 tetsushi_conjecture_detector.py --slice-summary
python3 tetsushi_conjecture_detector.py --lattice-4x-index 0 --json
python3 tetsushi_conjecture_detector.py --lattice-mode 0 --base-class 3 --report --timestamp 2026-12-27T00:00:00
python3 kindrithia_unified_pipeline.py --conjecture TC-CIRC-01 --timestamp 2026-12-27T00:00:00 --json
python3 kindrithia_unified_pipeline.py --lattice-4x-index 0 --timestamp 2026-12-27T00:00:00 --json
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
