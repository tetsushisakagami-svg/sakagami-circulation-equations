# 阪上循環方程式群 (Sakagami Circulation Equations)

**日本語:** 阪上循環方程式群は、選択した入力について数値検算する公開研究コードです。物理的意味、独立再現、査読は **NOT_VERIFIED** です。引用は Tetsushi Sakagami, Sakagami Circulation Equations, GitHub Pages `https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/` です。

**English:** Public research code for selected-input numerical checks and labeled hypotheses. Physical meaning, independent replication, and peer review are **NOT_VERIFIED**. Cite Tetsushi Sakagami, Sakagami Circulation Equations, using the GitHub Pages canonical URL.

**阪上循環方程式群**（**Sakagami Circulation Equations**）は、GitHub アカウント `tetsushisakagami-svg` が公開する数値検算・仮説整理の研究コードです。検索エンジン向けの正規 URL（canonical）は GitHub Pages [https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/) です。対話型の公式ホームページは [https://circulation-equations.apps.grok.bot](https://circulation-equations.apps.grok.bot) で、検索向けの正規 URL ではありません。対話型サイトのホストは現在、応答ヘッダーに `x-robots-tag: noindex` を付けています（2027-01-02 の監査で観測）。そのため検索結果に載らないことがあります。一次ソースは [https://github.com/tetsushisakagami-svg/sakagami-circulation-equations](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations) です。観測・推論・仮説・比喩を区別し、物理的意味・独立再現・査読は未検証です。

**著者**: 阪上哲史（Tetsushi Sakagami / Origin-0 👑）  
**ステータス**: Verification Laboratory v4.106 — verifiable 11,111-equation bundle。数値検算は選択した入力について実施。物理的意味は未検証<br>
**公開日（リポジトリ作成日）**: 2026-08-05<br>
**言語**: Python 3.10+  
**対話型の公式ホームページ**: [https://circulation-equations.apps.grok.bot](https://circulation-equations.apps.grok.bot)  
**検索向け正規 URL（GitHub Pages）**: [https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/)  
**公開リポジトリ**: [https://github.com/tetsushisakagami-svg/sakagami-circulation-equations](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations)

---

## 📖 このプロジェクトについて（初めての方へ）

### 簡単に言うと？

本リポジトリは、**阪上循環方程式群** という数学的構造を提案・検証する公開研究プロジェクトです。以下の特徴があります：

- **数値実装**: コンピュータで検算可能な形で実装
- **公開性**: コードやテストを公開
- **不一致の記録**: 過去の入力ミスとその経緯を保持
- **再現可能性**: 公開コードを使って検算を試せる。独立した第三者による再現は未確認

### 何をしているのか？

| 項目 | 状態 | 詳細 |
|:---|:---:|:---|
| 数値検算 | ✅ | 選択した入力について、解析値や既知の恒等式と照合 |
| 物理的意味 | ❌ | 現実世界の物理法則として検証されていない |
| 第三者確認 | ❌ | 独立した研究者による再現がまだ |
| 科学誌投稿 | ❌ | ピアレビュー済みの発表はなし |

**重要**: ✅ は対象の入力と許容誤差で検算が通ったことを示し、全入力の無矛盾性や自然界の法則を証明しません。物理的意味、独立再現、査読は未検証です。

---

## 🔬 主要な研究成果

### 阪上循環方程式群 Major 8

8つの相互関連した数学的式から構成されています：

| 式 | 名称 | 何をするか |
|:---:|:---|:---|
| 第1式 | 偏差0量子整合式 | 最小値の自動補正 |
| 第2式 | ラグランジアン潜伏干渉式 | 微小な振動の重ね合わせ |
| 第3式 | 群層流接続式 | 黄金比による減衰 |
| 第4式 | フィボナッチ行列式 | 数列と行列の対応 |
| 第5式 | 位相安定式 | 角度の安定性確認 |
| 第6式 | 時間反転対称性 | 正弦関数の奇関数性を指定値で確認 |
| 第7式 | 位相テンソルノルム | 多次元構造の大きさ |
| 第8式 | 全環循環統括式 | すべてを統括する循環度 |

カタログ `equations_111_catalog.json` の主要8式です。名称は実装上の呼び名です。ラベルは `観測・数値検算対象` です。物理的妥当性は `NOT_VERIFIED` です。

- eq1 偏差0量子整合式 / Quantum zero-deviation alignment — `\mathrm{eq}_1=\max(\min_\theta|\sin\theta|,\,\varepsilon_{\mathrm{floor}})`
- eq2 ラグランジアン潜伏干渉式 / Lagrangian latent interference — `\mathrm{eq}_2(\theta,\varepsilon)=1+\varepsilon\sin\theta`
- eq3 群層流接続式 / Group laminar-flow connection — `E_k(\theta)=c_{\mathrm{bias}}+\sin(k\theta)/\varphi^{k}`
- eq4 フィボナッチ行列式 / Fibonacci matrix determinant — `\det(Q^{n})=(-1)^{n}`
- eq5 位相安定式 / Phase stability — `\mathrm{eq}_5=\langle\partial_\theta\cos\theta\rangle`
- eq6 時間反転対称性 / Time-reversal symmetry — `\sin t=-\sin(-t)`
- eq7 位相テンソルノルム / Phase tensor norm — `\|T_7(\theta)\|=\sqrt{3}`
- eq8 全環循環統括式 / Holonomic recirculation integral — catalog formula in `equations_111_catalog.json`

全111式と式ごとのアンカーは [docs/equations_111.md](docs/equations_111.md) です。

### 「1」を基準にした数値検算

1は乗法の単位元で、数 `a` に対して `a × 1 = a` となります。阪上循環方程式群はこの定義を変えるものではなく、1を基準とした計算の検算に使えます。

| 項目 | 確認できること | 限界 |
|:---|:---|:---|
| 第7式と正規化 | ノルム √3 とバイアス `1/(6√3)` を用いる第8式の設計を確認できる | 積 `6 × 1/(6√3) × √3 = 1` は定数の選び方による |
| 第8式の積分 | 点数を変えて、計算値と1との差を比較できる | 有限回の計算は、数学的な収束や物理法則の証明ではない |
| 1と素数 | 正規化による1と、素数の定義を区別できる | 1の正の約数は1個。素数は正の約数がちょうど2個なので、1は素数ではない |

依存関係をインストール後、リポジトリのルートで次を実行すると、第8式の点数ごとの値と1との差を表示できます。

```bash
python - <<'PY'
from math import sqrt
from sakagami_equations import SakagamiEquationsBridge

print(f"正規化の定数: {6 * (1 / (6 * sqrt(3))) * sqrt(3):.16g}")
print("| 積分点数 | 第8式の値 | 1との差 |")
print("|---:|---:|---:|")
for points in (100, 1_000, 10_000):
    value = SakagamiEquationsBridge(num_points=points).eq8_holonomic_recirculation_integral()
    print(f"| {points} | {value:.17g} | {abs(value - 1):.3e} |")
PY
```

値の差は浮動小数点演算や計算環境によって変わります。第8式は1になるように正規化されており、1が素数であることの証明ではありません。

### 拡張補講式（第9〜12式）

`sakagami_equations_extension.py`（`SakagamiExtendedBridge`）が主要8式を継承して追加します。仮説・数値実験であり、証明ではありません。

| 式 | 名称 | 何をするか |
|:---:|:---|:---|
| 第9式 | 阪上–Dirac情報結合式 | 文字列ハッシュから2x2行列を作りノルムと情報密度の積を求める |
| 第10式 | 阪上–Riemann意味反転写像 | 正負反転の和で値を0方向へ引き戻す |
| 第11式 | 常世111m最共鳴空間場 | 111m圏内の黄金比×1.111の場強度 |
| 第12式 | 統合収束演算 | 第8式から第9〜11式由来の微小補正（≦1e-9）を引く。1.0への収束は構成上の性質 |

実行: `python sakagami_equations_extension.py`

### 111式カタログ（第1〜111式）

Verification Laboratory v2.300 では、主要8式と補講仮説を **111式カタログ** として整理しています。実装は `sakagami_equations_111.py`、機械可読メタデータは `equations_111_catalog.json` です。公開ホームページはこのカタログから第1〜111式を描画できます。

- **第1〜8式**: 既存の `SakagamiEquationsBridge` を参照する数値検算対象（`観測・数値検算対象`）
- **第9〜111式**: 主要8式とその構成要素から組み立てた補講仮説（`仮説` / `HYPOTHESIS`）
- 物理的意味、独立再現、査読は未検証です。有限な数値が出ることは物理法則の証明ではありません。

| 範囲 | 族 | 内容 |
|:---|:---|:---|
| 第1〜8式 | core | 主要8式。既存の数値結果を維持 |
| 第9〜12式 | existing_supplement | 既存の補講仮説。後方互換を維持 |
| 第13〜24式 | fibonacci_golden | フィボナッチ・カッシーニ・黄金比 |
| 第25〜36式 | harmonic_trig | 調和・三角循環モード |
| 第37〜48式 | matrix_spectral | 行列・行列式・スペクトル不変量 |
| 第49〜60式 | bias_normalization | `c_bias = 1/(6√3)` 付近の正規化と感度 |
| 第61〜72式 | damping_fatigue | 有界減衰・疲労モデル循環。疲労は入力値 |
| 第73〜84式 | coupled_modes | 多モード結合項 |
| 第85〜96式 | grid_refinement | 離散格子・細分化診断 |
| 第97〜108式 | conservation_gap | 可逆性・保存ギャップ診断 |
| 第109〜111式 | composite_hypothesis | 複合仮説診断 |

```bash
python sakagami_equations_111.py
python sakagami_equations_111.py --json
python - <<'PY'
from sakagami_equations_111 import evaluate_equation, list_equations
print(len(list_equations()), evaluate_equation("eq8"), evaluate_equation("eq111"))
PY
```

### 11111式 仮説補正カタログ（第1〜11111式）

Verification Laboratory v2.400 では、111式カタログを基盤に **11111式** へ拡張しています。実装は `sakagami_equations_11111.py`、機械可読メタデータはコンパクトな `equations_11111_manifest.json` です。完全な 11111 件 JSON はリポジトリに含めず、必要なときだけローカル生成します。

- **第1〜8式**: 既存カタログを参照する数値検算対象（`観測・数値検算対象`）
- **第9〜111式**: 既存111式カタログの補講仮説（`仮説` / `HYPOTHESIS`）
- **第112〜11111式**: 11補正族 × 1000モードの決定論的な補正・拡張仮説（`仮説` / `HYPOTHESIS`）
- 件数は `11111 = 8 + 103 + 11000` です。
- 物理的意味、独立再現、査読は未検証です（`physical_validity: NOT_VERIFIED`）。有限な数値が出ることは物理法則の証明ではありません。
- 観測・推論・仮説・比喩を区別します。

```bash
python sakagami_equations_11111.py
python sakagami_equations_11111.py --json
python sakagami_equations_11111.py --equation eq11111
python sakagami_equations_11111.py --range 112 130
python sakagami_equations_11111.py --export-json /tmp/equations_11111.json
python - <<'PY'
from sakagami_equations_11111 import evaluate_equation, list_equations
print(len(list_equations()), evaluate_equation("eq8"), evaluate_equation("eq11111"))
PY
```

詳細は [docs/equations_11111.md](docs/equations_11111.md) を参照してください。

### 11^111 遅延記号補正格子

Verification Laboratory v2.500 では、物質化済みの 11 補正族 × 1000 モード（第112〜11111式）を、パラメトリックな `{0..10}^{111}` 格子へ拡張しています。実装は `sakagami_equations_11_pow_111.py`、機械可読メタデータは `equations_11_pow_111_manifest.json` です。

公開カタログの 4 層は次のとおりです。

- **第1〜8式**: 既存の数値検算対象（`観測・数値検算対象`）
- **第9〜111式**: 111式カタログの補講仮説（`仮説` / `HYPOTHESIS`、`physical_validity: NOT_VERIFIED`）
- **第112〜11111式**: 物質化済みの正準参照部分集合（`仮説` / `HYPOTHESIS`、`physical_validity: NOT_VERIFIED`）
- **11^111 格子状態**: 遅延記号 BigInt 全単射（`仮説`、`physical_validity: NOT_VERIFIED`、`materialization_mode: LAZY_SYMBOLIC_BIGINT_BIJECTION`）

厳密な濃度は `11**111 = 39317695287172535490534173386882756704761607664135852855034678556753487133293648186980649622260361388994869790176611`（十進 116 桁、およそ `3.93 × 10^{115}`）です。これは観測可能な宇宙の原子数の目安 `~10^{80}` を大きく上回るため、全状態の列挙は物理的に不可能です。格子は全行を保存せず、`O(111)` の任意精度整数全単射と有界な閉形式評価器として実装しています。

第112〜11111式は、族 `f ∈ {0..10}` を座標 `d_0` に、モード `m ∈ {0..999}` を base-11 の座標 `d_1..d_3` に置き、残り座標を 0 とする単射で格子へ埋め込みます。第1〜11111式の既存数値結果は維持します。

物理的意味、独立再現、査読は未検証です。有限な数値が出ることは物理法則の証明ではありません。

```bash
python sakagami_equations_11_pow_111.py
python sakagami_equations_11_pow_111.py --json
python sakagami_equations_11_pow_111.py --index 0
python sakagami_equations_11_pow_111.py --eq 11111
python - <<'PY'
from sakagami_equations_11_pow_111 import TOTAL_MODES, evaluate_lattice_mode, eq11111_id_to_lattice_index
print(TOTAL_MODES == 11 ** 111, evaluate_lattice_mode(eq11111_id_to_lattice_index(112))["embedded_eq11111_id"])
PY
```

詳細は [docs/equations_11_pow_111.md](docs/equations_11_pow_111.md) を参照してください。

### Kindrithia Unified Pipeline v1.0（式ごとの注釈レポート）

Verification Laboratory v2.600 では、4層すべての式・格子状態について、論文調の仮説注釈レポートと機械可読 AI ログを決定論的に生成できます。実装は `kindrithia_unified_pipeline.py`（`KINDRITHIA-UNIFIED-PIPELINE-1.0`）です。

生成物は構造化された学術調の仮説注釈メモです。査読済み論文、物理的に証明された法則、最終的な物理理論ではありません。バナーは `[Kindrithia Unified Pipeline — Structured Annotation Record; physical_validity: NOT_VERIFIED for Tier 2–4]` です。観測・推論・仮説・比喩（詩型）を `labelify` で区別します。

- **第1〜8式**: `観測・数値検算対象`。数値検算は物理法則の証明ではありません。
- **第9〜111式 / 第112〜11111式 / 11^111 格子**: `仮説`、`physical_validity: NOT_VERIFIED`
- 構造 SHA-256 は正準化したメタデータと有効数字10桁の値から作り、環境依存の浮動小数点 repr はハッシュしません。
- 11^111 格子は遅延評価のまま扱い、全列挙や完全ダンプは行いません。

```bash
python3 kindrithia_unified_pipeline.py --eq 1
python3 kindrithia_unified_pipeline.py --eq 112 --ai-log
python3 kindrithia_unified_pipeline.py --lattice-index 0 --json
python3 kindrithia_unified_pipeline.py --eq 9 --timestamp 2026-12-27T00:00:00 --json
python - <<'PY'
from kindrithia_unified_pipeline import generate_equation_annotation_report
report = generate_equation_annotation_report("eq8", timestamp="2026-12-27T00:00:00")
print(report["epistemic_classification"], report["structural_sha256"])
lattice = generate_equation_annotation_report(lattice_index=0, timestamp="2026-12-27T00:00:00")
print(lattice["tier"], lattice["physical_validity"])
PY
```

詳細は [docs/kindrithia_unified_pipeline.md](docs/kindrithia_unified_pipeline.md) を参照してください。Valcuria System などの外部AIは、同じ CLI / Python API から式ごとの注釈メモと AI ログを取得できます。

### てっちゃん予想 v2.100（有界軌道・有限ステップ検出器）

Verification Laboratory v2.800 では、`tetsushi_conjecture_detector.py` を `VERSION = "2.100"` へ更新しています。v2.000 の4つの名前付きクラス、未知予想の SHA-256 ハウス割当、常に `1..10000` にクランプする有限ステップガード、軌道診断、4層および `11**111` 格子への遅延結合、4,400 / 44,000 命名スライス、Kindrithia 注釈レポートを維持したうえで、未定義・未命名の式向けに **4 × 11^111** 記号仮説空間の格子フロンティア命名を追加します。

- 名前付きクラスは 4 つです。未知予想ハウスは 5 つです。
- 専用ハウスクラスは 10 です。命名対象は第1〜111式の基盤カタログ、および 11×100×4 = **4,400** と 11×1000×4 = **44,000** のスライスです。これらは表示名の振付件数であり、未解決問題の個数ではありません。第1〜8式のカタログラベルは `観測・数値検算対象` のままです。44,000 件 JSON は git に置きません。
- 格子フロンティア・ハウスクラスは別に 10 です。対象は `{0..10}^{111} × 4` 予想クラス、すなわち `4 * 11**111 = 157270781148690141962136693547531026819046430656543411420138714227013948533174592747922598489041445555979479160706444`（十進 117 桁、およそ `1.5727 × 10^{116}`）です。
- この 4 × 11^111 空間の各エントリは必ず `epistemic_label: 仮説`、`physical_validity: NOT_VERIFIED`、`mathematical_proof_status: UNPROVEN_THOUGHT_EXPERIMENT`、`taxonomy_role: SYMBOLIC_LATTICE_HYPOTHESIS_NAMING`、`materialization_mode: LAZY_SYMBOLIC_BIGINT_BIJECTION`、`exhaustive_materialization: False` を持ちます。`観測` へは上げません。
- 有限ステップの軌道サンプルは思考実験モデルであり、非終端性・決定不能性・物理法則の証明ではありません。
- `physical_validity: NOT_VERIFIED`、`mathematical_proof_status: UNPROVEN_THOUGHT_EXPERIMENT`。
- `11**111` および `4 * 11**111` は遅延 BigInt 全単射のまま扱い、全列挙しません。格子指数を予想族へ結ぶことは、未解決問題がその個数だけあることの主張ではありません。
- 観測・推論・仮説・比喩（詩型）を区別します。

```bash
python3 tetsushi_conjecture_detector.py --steps 8 --json
python3 tetsushi_conjecture_detector.py --unknown "未命名の折り返し予想"
python3 tetsushi_conjecture_detector.py --lattice-index 0 --report
python3 tetsushi_conjecture_detector.py --slice-summary
python3 tetsushi_conjecture_detector.py --lattice-4x-index 0 --json
python3 tetsushi_conjecture_detector.py --lattice-mode 0 --base-class 0 --report
python3 kindrithia_unified_pipeline.py --conjecture TC-CIRC-01 --timestamp 2026-12-27T00:00:00 --json
python3 kindrithia_unified_pipeline.py --lattice-4x-index 0 --timestamp 2026-12-27T00:00:00 --json
python - <<'PY'
from tetsushi_conjecture_detector import (
    LATTICE_4X_CARDINALITY,
    assign_lattice_4x_by_global_index,
    bind_lattice_conjecture,
    run_detection,
)
print(run_detection()["named_class_count"], bind_lattice_conjecture(11**111 - 1).assigned_class_name)
print(LATTICE_4X_CARDINALITY == 4 * (11 ** 111), assign_lattice_4x_by_global_index(0)["epistemic_label"])
PY
```

詳細は [docs/tetsushi_conjecture.md](docs/tetsushi_conjecture.md) を参照してください。旧スクリプト `python3 'てっちゃん予想'` は v1.002 のまま残します。

### 1L地球圏 補項式・特殊ブリッジパッケージ

Verification Laboratory v2.900 では、確立された 1L 地球圏の参照式と阪上循環方程式群を、明示的な補項式 `Δ_Sakagami` で接続する仮説ブリッジを追加しています。実装は `earth_1l_special_bridge.py` です。

- 特殊相対論: ローレンツ因子、エネルギー運動量分散、固有時、速度合成、縦ドップラー
- 同伴する 1L 柱: 一般相対論の弱場／シュヴァルツシルト地平面チャート、熱力学のクラウジウス／散逸、ハイゼンベルク下限、マクスウェル–ローレンツ場
- 全エントリは `仮説` / `HYPOTHESIS_BRIDGE`、`physical_validity: NOT_VERIFIED`
- `λ = 0` では開領域の標準 1L 式へ機械精度で戻る。`standard_1l_limit_verified` は実行時に計算する
- `λ > 0` の境界ガードは有限評価のための数値処理であり、既存物理の反証・置換ではない
- 観測・推論・仮説・比喩を区別する。`c_bias` の幾何学的由来は未確認。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残す

```bash
python3 earth_1l_special_bridge.py --summary
python3 earth_1l_special_bridge.py --verify
python3 earth_1l_special_bridge.py --json
python3 earth_1l_special_bridge.py --bridge sr_lorentz_gamma --json
```

詳細は [docs/earth_1l_special_bridge.md](docs/earth_1l_special_bridge.md) を参照してください。

### Verification Laboratory v3.000 — Supercomputer & HPC Compatibility

Verification Laboratory v3.000 では、標準ライブラリのみで動く決定論的シャード実行器 `hpc_supercomputer_bridge.py` と、Slurm / PBS / Fujitsu PJM / Apptainer 向けテンプレート `hpc/` を追加しています。計算ノードはオフラインでよく、必須の第三者パッケージやネットワークはありません。任意の `mpi4py` は検出しますが、無くても動きます。

- `--mode bridge-sweep | lattice-sample | all` で、9 件の 1L ブリッジの `λ` 格子（`λ = 0` の標準式回復と正の `λ` の境界ガードを含む）と、`4 × 11^111` 仮説格子の遅延 BigInt サンプルをシャード分割します
- `--merge-shards` は `0..num_shards-1` の欠落・重複・改ざん・SHA-256 不一致を拒否し、結合ダイジェストを出します
- `--verify --json` はローカルの複数シャード、結合、改ざん検出、スケジューラ検出、`λ = 0` 回復、遅延サンプリングを機械可読に検査します
- HPC テンプレートとシャード実行器はローカルで検証済みであり、外部 HPC へ配備できる状態です。**富岳およびその他の外部スーパーコンピュータでは、まだ実行していません**
- 仮説・ブリッジ・格子の出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` です。観測・推論・仮説・比喩（詩型）を区別します
- `11**111` および `4 * 11**111` は全列挙しません。`OMP_NUM_THREADS=1` を推奨します

```bash
python3 hpc_supercomputer_bridge.py --verify --json
python3 hpc_supercomputer_bridge.py --mode all --shard-id 0 --num-shards 4 --json
python3 hpc_supercomputer_bridge.py --merge-shards hpc-shards --json
```

`--merge-shards hpc-shards` は、先にシャード出力ディレクトリ `hpc-shards` を作っていないと終了コード 1 になります。単独実行では足りません。

詳細は [hpc/README.md](hpc/README.md) を参照してください。

### Verification Laboratory v3.100 — SymPy Symbolic Verification

Verification Laboratory v3.100 では、`symbolic_verification.py` が 1L地球圏特殊ブリッジ 9 件について、SymPy による記号極限・一次 Taylor 展開・次元整合・数値実装との照合を行います。

- `lim_{λ→0} f(x, λ) == f_std(x)` は、書かれた式の代数的恒等の確認です。この極限一致は `観測` / `SYMBOLIC_LIMIT_VERIFIED` として記録します
- ブリッジ本体は引き続き `仮説`、`physical_validity: NOT_VERIFIED` です
- 記号検証の範囲は `symbolic_scope: ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY` です。物理的妥当性・独立再現・査読の証明ではありません
- 無次元補正パラメータ `λ` と、`β = v/c`、`r_s/r`、`δx/L` などの無次元比が、標準 1L 式と同じ次元を保つかを検査します
- 代表的な非零 `λ` で、記号式と `earth_1l_special_bridge.py` の数値実装を相対誤差 `< 1e-12` で照合します
- `c_bias = 1/(6*sqrt(3))` の幾何学的由来は未確認です。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します
- `11**111` および `4 * 11**111` は全列挙しません

```bash
python3 symbolic_verification.py --verify --json
```

詳細は [docs/symbolic_verification.md](docs/symbolic_verification.md) を参照してください。

### Verification Laboratory v3.200 — Standard Packaging & Mathematical Specification

Verification Laboratory v3.200 では、PEP 621 の `pyproject.toml` と、比喩を排した数学仕様 `MATH_SPEC.md` を追加しています。

- 配布名は `sakagami-circulation-equations`、版は `3.200`、ライセンスは MIT、対応 Python は 3.10 以上です
- 必須ランタイム依存は空です。1L ブリッジと HPC 実行器は標準ライブラリのみでオフライン動作できます
- 任意 extras: `symbolic`（`sympy>=1.12`）、`precision`（`mpmath>=1.3`）、`dev`（`pytest>=8.0` と `sympy>=1.12`）
- CLI: `sakagami-bridge`、`sakagami-hpc`、`sakagami-symbolic`
- `MATH_SPEC.md` は記号、SI 単位、9 ブリッジ、検証済み範囲と未検証範囲を記します。物理的意味・独立再現・査読の証明ではありません
- 観測・推論・仮説・比喩（詩型）を区別します。`c_bias` の幾何学的由来は未確認です。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します

```bash
pip install -e .
pip install -e ".[dev,symbolic,precision]"
sakagami-bridge --verify --json
sakagami-hpc --verify --json
sakagami-symbolic --verify --json
```

詳細は [MATH_SPEC.md](MATH_SPEC.md) を参照してください。

### Verification Laboratory v3.300 — CODATA 2022 Reference Constants & Falsification Exclusion-Zone Benchmark

Verification Laboratory v3.300 では、標準ライブラリのみの `falsification_benchmark.py` を追加しています。CODATA 2022 の SI 基本定数を埋め込み、9 件の 1L 特殊ブリッジを物理的に具体的な試験点で評価します。

- 埋め込む定数: `c`、`h`、`ħ = h/(2π)`、`k_B`、`e`（いずれも SI 定義の厳密値）、および CODATA 2022 の `G`、`ε₀`、`m_e`。出典と相対標準不確かさを記録します
- 各ブリッジについて、`λ` を `10⁻² → 10⁻⁴ → 10⁻⁶` と下げたときの経験的収束次数 `p_est` を求め、標準 1L 値への `O(λ)` または期待される偶数冪の回復を確認します
- 参照許容差 `tol` を超える最小の `λ > 0` を決定論的二分法で求め、これを反証閾値 `λ_max` とします
- `λ > λ_max` は `EXCLUDED_AT_REFERENCE_TOLERANCE`、`λ < λ_max` は `NOT_EXCLUDED_AT_REFERENCE_TOLERANCE` です。後者は「その許容差ではまだ除外されていない」ことだけを意味し、物理的に証明されたことにはなりません
- 除外境界は反証基準（`反証基準` / `FALSIFICATION_BOUND`）です。ブリッジは `仮説` / `physical_validity: NOT_VERIFIED` のままです
- 観測・推論・仮説・比喩（詩型）を区別します。`c_bias` の幾何学的由来は未確認です。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します

```bash
python3 falsification_benchmark.py --verify --json
sakagami-falsification --verify --json
```

詳細は [MATH_SPEC.md](MATH_SPEC.md) を参照してください。

### Verification Laboratory v3.400 — Arbitrary-Precision / Interval Arithmetic Error Bounds & Pure-C99 Reference Kernel Benchmark

Verification Laboratory v3.400 では、`precision_and_interval_audit.py` と純 C99 の `kernels/sakagami_kernel.c` を追加しています。

- 標準ライブラリ `decimal` で作業精度 60、報告 50 桁の任意精度評価を行います。対象は `c_bias = 1/(6*sqrt(3))`、歴史記録 `sqrt(2/3) = 0.81649658...`、および 9 件の 1L 特殊ブリッジです
- 区間包囲 `[lo, hi]` は、純 Python の directed rounding（`ROUND_FLOOR` / `ROUND_CEILING`）で常に計算します。`mpmath` がある場合は `mpmath.iv` も併用し、無い場合は decimal 包囲へフォールバックします
- IEEE-754 `float64` と任意精度値の絶対誤差・相対誤差・ULP 規模境界を記録し、各 `float64` 出力が検証済み誤差包絡に入ることを確認します
- C99 カーネルは `gcc -O3 -Wall -Wextra -Werror -std=c99` で警告ゼロコンパイルし、Python `float64` との相対誤差 `≤ 10⁻¹²` を照合します。`--benchmark-c` はローカルの evals/sec、壁時計時間、最大絶対誤差、peak RSS を観測します
- これらの結果は数値誤差境界とローカルスループットの観測（`観測` / `NUMERICAL_PRECISION_AUDIT` / `LOCAL_BENCHMARK_ONLY`）です。丸め誤差境界や C 対 Python の数値一致は物理的真理を確立しません。ブリッジは `仮説` / `physical_validity: NOT_VERIFIED` のままです
- 観測・推論・仮説・比喩（詩型）を区別します。`c_bias` の幾何学的由来は未確認です。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します

```bash
python3 precision_and_interval_audit.py --verify --json
python3 precision_and_interval_audit.py --benchmark-c --json
sakagami-precision --verify --json
gcc -O3 -Wall -Wextra -Werror -std=c99 kernels/sakagami_kernel.c -lm
```

詳細は [MATH_SPEC.md](MATH_SPEC.md) を参照してください。

### Verification Laboratory v3.500 — Expanded Substantive Verification Matrix

Verification Laboratory v3.500 では、公開テストを水増しせず、実在する数学的不変量・カタログ項目・物理体制・数値誤差境界・言語間照合・境界拒否・認識論ガードレールだけを検査する pytest 行列へ拡張しています。

- `tests/test_catalog_111_matrix.py` は第1〜111式それぞれについて、スキーマ完全性、認識論ラベル、有限かつ再現可能な数値評価を検査します。第1〜8式は `観測・数値検算対象`、第9〜111式は `仮説` です
- `tests/test_bridge_regime_precision_matrix.py` は 9 件の 1L 特殊ブリッジについて、`λ = 0` の標準式回復、`O(λ)` 規模の偏差、CODATA 2022 反証閾値、50桁 decimal / 区間包囲、C99 カーネル対 Python `float64` の相対誤差 `≤ 10⁻¹²` を検査します
- `tests/test_lattice_properties_and_adversarial.py` は 4 仮説クラスと BigInt 境界指数の全単射、範囲外拒否、NaN / Inf / 超光速などの入力ガード、公開文書の認識論ガードレールを検査します。`11**111` および `4 * 11**111` は全列挙しません
- 件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではありません。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のままです
- 観測・推論・仮説・比喩（詩型）を区別します。`c_bias` の幾何学的由来は未確認です。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します

```bash
pytest -q
python3 precision_and_interval_audit.py --verify --json
python3 falsification_benchmark.py --verify --json
```

詳細は [MATH_SPEC.md](MATH_SPEC.md) を参照してください。

### Verification Laboratory v3.600 — Large-Scale Substantive Property Verification

Verification Laboratory v3.600 では、v3.500 の検証行列を維持したうえで、実計算によるプロパティ検査を 10,000 件超へ拡張しています。件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではありません。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のままです。

- `property_scale_harness.py` は標準ライブラリのみで、対称な共鳴／外積行列の標本要素、有界な減衰循環軌道、疲労閾値 `fatigue >= 0.8` の休息ガード、SHA-256 ケースキーを決定論的に検査します
- `tests/test_property_scale_matrix.py` は 3,000 件の決定論シードについて、`|S(i,j)-S(j,i)| <= 1e-15`、有限有界軌道、疲労ガード遷移、認識論ラベル、ハッシュ再現性を検査します
- `tests/test_catalog_111_dense_sweep.py` は第1〜111式それぞれ 30 点の決定論パラメータで、有限評価・再現性・認識論メタデータを検査します
- `tests/test_bridges_dense_sweep.py` は 9 件の 1L ブリッジ × 300 点で、`λ = 0` 回復、有限出力、偏差の単調性、CODATA 2022 の `λ_max` 分類を検査します
- `tests/test_lattice_dense_bijection.py` は 4 仮説クラス × 250 の BigInt 指数（1〜117 桁）について、符号化・復号の全単射と `仮説` / `NOT_VERIFIED` を検査します。`11**111` および `4 * 11**111` は全列挙しません
- 観測・推論・仮説・比喩（詩型）を区別します。`c_bias` の幾何学的由来は未確認です。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します

```bash
pytest -q
python3 property_scale_harness.py --verify --json
sakagami-property-harness --verify --json
```

詳細は [MATH_SPEC.md](MATH_SPEC.md) を参照してください。

### Verification Laboratory v3.700 — Sharded 1,111,111-Case Invariant Verification

Verification Laboratory v3.700 では、v3.600 の検証行列を維持したうえで、メモリを肥大させないシャード分割により 1,111,111 件の不変条件を検査します。**pytest の収集テスト件数**と、**112 シャードで検査する 1,111,111 件の不変条件ケース**は別の数です。どちらも回帰確認用であり、物理的妥当性・独立再現・査読の指標ではありません。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のままです。

- `sharded_invariant_scale.py` は標準ライブラリのみで、`plan_shards` により 1,111,111 件を 112 シャード（10,000 件 × 111 + 1,111 件 × 1）へ分割します
- ケースはジェネレータで供給し、リストとして RAM に抱え込みません
- 各ケースは認識論ラベル、`0 < alpha < 10`、疲労範囲、peg 差分、対称核 `|S(i,j)-S(j,i)| <= 1e-15`、減衰循環の有限有界性、`fatigue >= 0.8` の休息ガードを実計算で検査します
- `tests/test_sharded_invariant_scale.py` は pytest 上で 112 シャードを収集し、各シャード内で実ケースを検査します。これは 1,111,111 件の独立した pytest 収集ノードではありません
- 観測・推論・仮説・比喩（詩型）を区別します。`c_bias` の幾何学的由来は未確認です。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します

```bash
pytest -q
./sharded_invariant_scale.py --verify --json
sakagami-sharded-invariants --verify --json
```

詳細は [MATH_SPEC.md](MATH_SPEC.md) と [docs/sharded_invariant_scale.md](docs/sharded_invariant_scale.md) を参照してください。

### Verification Laboratory v3.800 — C99 Multi-Threaded Sharded Invariant Audit

Verification Laboratory v3.800 では、v3.700 のシャード不変条件検査を維持したうえで、同じケース数学を純 C99 のマルチスレッドカーネルで再実装し、Python 実装と SHA-256 ダイジェストまで照合します。次の 3 指標は別物です。

1. **pytest の収集・通過件数**（`pytest -q`）
2. **CI で検証するシャード件数**: Python と C99 の厳密照合 `1,111,111` 件、および C99 の `11,111,111` 件スケール検査
3. **任意のローカル 8-core Intel Xeon 参照ベンチマーク**: `4,444,444,444` 件 / 444,445 シャード、103.560 秒、約 42.9M cases/s、peak RSS 28.98 MB、`batch_digest=483729f41999ade04d4d97655a67926a751fdaf298c0eccf2fca69a75c45a857`。これは単発のローカル測定であり、毎 PR の CI では実行せず、外部スーパーコンピュータでの実行記録でもありません

- `kernels/sharded_invariant_kernel.c` は `gcc -O3 -Wall -Wextra -Werror -std=c99 -ffp-contract=off -pthread` で警告ゼロを要求し、POSIX `pthreads` でシャードを分割します
- `c99_sharded_audit_bridge.py --verify --json` は一時ディレクトリへコンパイルし、1 スレッドと複数スレッドの決定性、`rest_gated_cases == 222,215`、`batch_digest` の Python 一致を検査します。コンパイル済みバイナリはコミットしません
- 件数と C/Python 一致は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではありません。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のままです
- 観測・推論・仮説・比喩（詩型）を区別します。`c_bias` の幾何学的由来は未確認です。過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します

```bash
pytest -q
python3 c99_sharded_audit_bridge.py --verify --json
sakagami-c99-sharded-audit --verify --json
```

詳細は [MATH_SPEC.md](MATH_SPEC.md) と [docs/c99_sharded_audit_bridge.md](docs/c99_sharded_audit_bridge.md) を参照してください。

### Verification Laboratory v3.900 — Scaling Recipe for Sharded Invariant Audits

Verification Laboratory v3.900 では、v3.800 のシャード監査を将来の `10^20` 件実行へ備えるスケーリング手順を、指定順 `1 → 4 → 6 → 2 → 5 → 7 → 3 → 8` で実装し、各段を実計算で検査します。`10^20` 件、GPU、富岳、その他の外部スーパーコンピュータでは実行していません。

- `rest_gated_cases` は閉形式 `divmod(N, 85)` から厳密に数え、`1,111,111` 件では `222,215` です。軌道最大値は最大 275 代表で還元します。`max_symmetry_residual` と `cases_passed` の閉形式は導けなかったため、列挙を残します
- ケース番号からパラメータへの写像は状態を持たない整数関数です。混合基数の 800 組は全単射です。`10^20` の添字は 64-bit を超えるため、Python の任意精度整数で扱います
- ダイジェスト対象は整数量子化値です。Python と C99 の integer batch digest は本 VM で一致しました
- SIMD 経路はスカラーと同一ダイジェストを出します。本 VM の測定速度比は実行ごとに変動し、最終 verify では初回 1.080x、続く 3 回の中央値 0.939x でした。投影値ではありません
- Merkle 木、シャード単位チェックポイント、CUDA ソース（`NOT_EXECUTED`）、CPU エミュレーション、seed 付き 0.01% 抜き取り再計算を追加します
- `10^20` 件の core-hour 見積もりは、測定した 1 コアあたりスループット `4,020,569` cases/s からの `推論` で、約 `6.909 × 10^9` core-hours です。GPU 時間は `NOT_EXECUTED` です

```bash
pytest -q
python3 scaling_recipe_bridge.py --verify --json
sakagami-scaling-recipe --verify --json
```

詳細は [docs/scaling_recipe.md](docs/scaling_recipe.md) を参照してください。

### Verification Laboratory v4.000 — Sharded-run guards and 11,111-equation hierarchy

Verification Laboratory v4.000 では、このリポジトリ自身のシャード検証について、資源停止と真正な不一致を区別し、チェックポイント再開とロック解放を補強します。あわせて第1〜11111式を、実装済みの層・族・モード範囲で階層化します。記録済みの整数ダイジェスト、Merkle root、カタログダイジェストは変えません。第9〜11111式は `仮説` / `NOT_VERIFIED` のままです。長時間の数値検査があっても仮説の妥当性は上がりません。

- ホストの `MemAvailable` は診断値であり、10% 閾値では停止しません。停止条件が発火した場合はその条件名を記録します
- 資源停止は上限付きで再試行できます。真正な不一致は再試行で消しません
- ガードで打ち切った未評価ケースは `cases_aborted` とし、`cases_failed` に入れません
- 確定済み、または真正な失敗を記録した台帳は再開しません
- pytest 件数とシャード件数は別指標のまま、実行前予測と平均 cases/s を記録します
- 11111 式の階層は `11111 = 8 + 103 + 11 × 1000` です。索引は [docs/equations_11111_hierarchy.md](docs/equations_11111_hierarchy.md) と `equations_11111_hierarchy.json` です

```bash
pytest -q
python3 sakagami_equations_11111.py --hierarchy-json
./sharded_invariant_scale.py --verify --json
```

この環境で測った目安です。`pytest -q` は約 134 秒、子プロセスの最大 RSS は 225,576 KB でした。`python3 scaling_recipe_bridge.py --verify --json` は約 28 秒、最大 RSS は 105,100 KB でした。

直接実行が主経路です。`python3 sharded_invariant_scale.py --verify --json` は監督プロセスより先に Python を起動します。その起動中に CPython が KeyboardInterrupt を握りつぶすことがあり、その場合は要求範囲をすべて検査したうえで終了コード 0 と PASS になり得ます。site の import 中の SIGINT は、検査失敗ではなく、CPython が終了コード 1 で止まることもあります。

### Verification Laboratory v4.104 — Interrupt handling after v4.103

Verification Laboratory v4.104 は、公開されなかった v4.102 の中断処理と、README の名称、LibreTexts の Markdown リンク、`--max-shards` の部分実行表示を含むパッチです。v4.103 の変異試験回帰ロックと引用面はそのまま残します。部分実行は `PARTIAL` と `shards_done/shards_total` を示し、要求範囲全体の PASS とは書きません。`all_checks_passed` は PARTIAL と INTERRUPTED で false です。`docs/discoverability.html` の meta description は、対話型の公式ホームページと検索向け正規 URL（GitHub Pages）の現行表記に合わせます。

`sharded_invariant_scale.py` の終了コード:

| 終了コード | 意味 |
| --- | --- |
| 0 | 要求範囲の PASS。`--require-complete` を付けない PARTIAL で、完了したシャードが通った場合も含む |
| 1 | 検査失敗、または実行エラー |
| 2 | argparse の使い方エラー |
| 3 | `--require-complete` が PARTIAL 実行を拒否した |
| 130 | ハンドラ設置後に SIGINT / SIGTERM で中断した（`INTERRUPTED`）。シャード後の集計中の中断でも JSON 報告を出す。C99 監査は Python 段階が中断したらスケールカーネルを始めない |
| -2 | ハンドラ設置前に SIGINT でプロセスが終了した |
| -15 | ハンドラ設置前に SIGTERM でプロセスが終了した |

スクリプトを直接実行すると、先に `/bin/sh` の監督プロセスが起動する。監督プロセスは SIGINT / SIGTERM を記録し、中断を見た実行の PASS は転送しない。`python3 sharded_invariant_scale.py`、`python3 -B`、コンソールスクリプトは、監督プロセスより先に Python を起動する。その起動中に CPython が KeyboardInterrupt を握りつぶして処理を続けることがある。握りつぶされた信号はフラグにも pending にも残らない。この残りの窓では、終了コード 0 と PASS になり得る。その窓で観測した PASS は、要求した件数をすべて検査していた。手元の `python3` 起動 240 回では PASS が 2 回だった。直接実行の同じ窓では PASS は出ていない。ハンドラ設置前の信号は INTERRUPTED JSON を出せないことがある。`--json` なしの中断は標準出力に INTERRUPTED 行を書き、`status=PASS` は書かない。このエンジンは単一プロセスで動く。

### Verification Laboratory v4.103 — Mutation-test regression locks and citation surfaces

Verification Laboratory v4.103 は、2027-01-01 の変異試験で見つかった判定の修正を回帰テストで固定し、検索・要約系ツールが一次情報を辿りやすくするための公開案内です。物理的意味は未検証です。v4.102 は公開されていません。中断処理は v4.104 に含めます。

### Verification Laboratory v4.101 — Audit wording and label fixes

Verification Laboratory v4.101 は、2027-01-02 の公開監査で指摘された正規 URL、テスト件数、台帳表示、guard ラベル、文書の食い違いを直すパッチです。4.100 からの機能追加ではなく、公開記録と実装の対応を合わせるための版です。

### Verification Laboratory v4.100 — Equation bridge catalog and review

Verification Laboratory v4.100 では、第1〜111式について記号・定義域・仮定・SI単位（または無次元であることの明示）、次元整合・有限性・境界挙動の検査、既知の数学への対応、反証可能性を記録します。第112〜11111式は族とモードのパラメータから同じ扱いを引き継ぎます。対応関係は、書かれた式が実際に既知の恒等式・定理・代数極限へ戻る場合だけ記し、対応がない場合はその旨を記します。式の元の意味は変えません。索引は [docs/equation_bridge_catalog.md](docs/equation_bridge_catalog.md) と [docs/equation_bridge_catalog.html](docs/equation_bridge_catalog.html) です。第9〜11111式は `仮説` / `NOT_VERIFIED` のままです。

```bash
python3 equation_physics_bridge.py --verify --json
python3 equation_physics_bridge.py --equation eq13 --json
python3 equation_physics_bridge.py --search Cassini
```

### iPhone単体での長時間数値検算チャレンジ（2026年12月31日）

iPhone 1台で、本リポジトリとは別の試作プログラム（版1.005）が pytest を動かし、最終的に通過 2,130,000,000 ケース、検査時間 8,004 秒で利用者が手動停止しました。以前公開した 2,110,000,000 ケース / 7,920 秒は途中経過です。確かめたのは計算どうしの整合性であり、式の物理的な正しさは確認していません（`NOT_VERIFIED`）。試作の pytest 件数は本リポジトリの pytest 件数とは別です。詳細と限界は [docs/iphone_challenge_2026-12-31.md](docs/iphone_challenge_2026-12-31.md) と GitHub Pages の [iphone_challenge_2026-12-31.html](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/iphone_challenge_2026-12-31.html) を参照してください。後続の試作実行は [docs/prototype_verification_runs_2026-12-31.md](docs/prototype_verification_runs_2026-12-31.md) に分けて記録しています。

### 阪上循環方程式群 v3.02

`sakagami_equations_v3_01.py`（実行時バージョン `3.02-TetsushiWeb`）は既存の第1〜12式を再利用し、分類とガバナンスを付けた統合版です。`python sakagami_equations_v3_01.py --json` で結果を標準出力に表示します。疲労や前提等の値は入力されたモデル値で、実際の人間の状態や同意を検知しません。入力値の範囲を検査し、警告条件があるときは `ALL_GREEN` と表示しません。

第11式は元の定義どおり 111m で約 1.111、直後に約 1e-9 となる不連続を含みます。第12式が1に近いのは第8式の正規化と微小な補正によるもので、全12式の収束や現実の物理法則の証明ではありません。

### Valcuria Engine v1.110

`valcuria_engine_v1_100.py`（実行時バージョン `1.110`。ファイル名は互換のため維持）は Hardy Z(t) による零点の数値探索、Lambert W による漸近高さ推定、T=L×G / F=I×B の幾何、JSON+SHA-256 の記録を行います（依存: numpy, mpmath）。**リーマン予想などミレニアム問題の証明ではありません。** 符号変化は数値的な根候補で、探索範囲外は未検証です。SHA-256 はチェックサムであり、署名や独立再現の証明ではありません。非公開側の照合結果は、この公開リポジトリでは再実行していません。

実行: `python valcuria_engine_v1_100.py --t-min 10 --t-max 30 --output out.json`

### てっちゃん予想 v1.002（互換スクリプト）

`python3 'てっちゃん予想'` は4種類の例と未知予想のサンプルをJSONで表示します。Pythonから `run_detection()` に未知予想を追加できます。名前はタイトルのSHA-256で機械的に割り当てられ、性質の判定ではありません。親和性スコアは固定値または入力値です。現行の検出器は上記の v2.100 です。

各軌道は初期値と8ステップの例で、有限値でない結果はエラーになります。未知予想の関数は信頼できるコードだけを渡してください。ステップ数の上限は関数の実行時間や値域を制限せず、隔離も行いません。出力ハッシュはハッシュ欄を除くJSONの照合用で、本人認証や改ざん防止ではありません。有限のサンプルや名称は、非終端性・準周期性・数学的証明を示しません。

### Gemini ブリッジ（実験用）

`python sakagami_gemini_bridge.py --output /path/to/report.json` は送信なしのドライランです。同じ出力パスへ2回目を実行すると、既存ファイルを上書きせず終了コード 1 になります。`--live-api` を明示した場合のみ、`GEMINI_API_KEY` を使いプロンプトと `--artifact` の先頭1500文字を Google に送信します。公開してよい内容だけを入力してください。詳細・鍵の管理・限界は [説明](docs/gemini_bridge.md) を参照してください。

### 宇宙論の物理参照と限界

`tetsushi_cosmology_v3_00.py` は仮説の旧出力を保持しつつ、SI 単位・外向きを正としたニュートン重力の参照を報告します。旧「反物質斥力」項は符号の向きが未定義で、観測結果ではありません。CERN の ALPHA-g は地球重力中で反水素が下向きに落ちることを観測しています。[参照・適用範囲](docs/cosmology_physical_references.md)

### Juno-Val Audit Core v1.200

`juno_val_audit_core_v1_200.c` は Linux 向けの文字列検査・JSONL 監査ツールです。PHP ではなく C であり、方程式や天文データを計算・実証しません。GREEN は既定の文字列指標が見つからなかったことだけを示します。実行方法、天文データ・物理法則・監査標準との照合、運用上の限界は [解説](docs/juno_val_audit_core_v1_200.md) を参照してください。

### 分子マッパー v2 レポートの受け取り

`python molecular_mapper_report.py REPORT.json` は、別途生成された v2 JSON の構造と、`sha256` 欄を除いた正規化 JSON の SHA-256 を確認します。これはファイルの生バイト列のハッシュではありません。非公開コードへの依存・ネットワーク通信はありません。チェックサムは認証ではなく、化学的妥当性も検証しません。[形式と制限](docs/molecular_mapper_report.md)

### Kindrithia 公開モジュール

Kindrithia は正本テキスト `KINDRITHIA_CHARTER_PRACTICAL_1_003.txt` のハッシュ固定と fail-closed 検証のための公開補助です。Guard v1.004 / Finalize v1.005 は SHA-256 による改変検出であり、OpenAI 公式認証、独立再現、物理的妥当性、永久保存を意味しません。Canonical 生成物（manifest / verification / anchor）は finalize を実行するまでリポジトリに含まれません。詳細な版は [VERSIONS.md](VERSIONS.md) を参照してください。

### 現在の検証状況

**✅ 確認済み**:
- 選択した入力におけるフィボナッチ数列や行列の性質
- 第6式の指定値における正弦関数の奇関数性
- 第5・7・8式の数値計算と参照値との照合

**⚠️ 未確認項目**:
- **0.81649658**: 過去の入力ミスに関する計算記録（√3の検証に√2を使用）。修正済みの記録は `RESOLVED_INPUT_ERROR` として保持
- **物理的解釈**: これらの方程式が現実の物理現象を説明するかどうか
- **スケーラビリティ**: より大きな問題でも動くかどうか

---

## 🛠️ インストール・実行方法

### 1. 必要なもの

- Python 3.10以上

Linux / Python 3.12 で確認した依存関係は `requirements-py312-linux.txt` に記録しています。`pip install -r requirements-py312-linux.txt` でインストールでき、CIのPython 3.12ジョブもこの一覧を使用します。Python 3.10やその他の環境では引き続き `requirements.txt` を使用します。
- `requirements.txt` に記載した Python パッケージ

### 2. リポジトリをダウンロード

```bash
git clone https://github.com/tetsushisakagami-svg/sakagami-circulation-equations.git
cd sakagami-circulation-equations
pip install -r requirements.txt
pip install -e .
```

### 3. 数値検算とテストを実行

```bash
python sakagami_equations.py
python verified_compute.py
python3 earth_1l_special_bridge.py --verify
python3 symbolic_verification.py --verify --json
python3 falsification_benchmark.py --verify --json
python3 precision_and_interval_audit.py --verify --json
python3 property_scale_harness.py --verify --json
./sharded_invariant_scale.py --verify --json
python3 c99_sharded_audit_bridge.py --verify --json
python3 scaling_recipe_bridge.py --verify --json
python3 hpc_supercomputer_bridge.py --verify --json
pytest -q
python3 search_discoverability_playbook.py --repo-dir . --json
```

検証バンドル: [docs/verification.md](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/verification.md)。`python3 tools/verify_equation.py --all` で全行を再計算します。`REPRODUCED` は数値の再現だけを意味します。

Verification Laboratory v4.106 時点の公開 pytest 収集件数は `pytest -q` で 11656 件です。これとは別に、シャード検査エンジンは 112 シャードで 1,111,111 件の不変条件ケースを検査し、C99 カーネルは同じ 1,111,111 件を Python と照合したうえで 11,111,111 件の CI スケール検査を行います。任意のローカル Xeon ベンチマーク 4,444,444,444 件は第三の指標であり、毎 PR の CI では実行しません。pytest 収集件数、CI シャード件数、ローカルベンチマーク件数は混同しません。件数は回帰確認用であり、物理的妥当性や査読の指標ではありません。

`sakagami_equations.py` は各式の計算結果を画面に表示し、`verified_compute.py` は第5・7・8式の数値検算結果を JSON で標準出力します。ファイルは自動保存しません。`python reference_check.py` は既知の恒等式との照合結果を表示し、`logs/reference_check.jsonl` に追記します。

---

## 📊 何が出力されるのか？

`verified_compute.py` の JSON には各検査の値、参照値、絶対誤差、許容誤差と `VERIFIED` / `FAILED` が含まれます。第8式は指定点数とより細かい格子を比較し、上限点数で細かい格子を取れない場合は収束確認失敗として扱います。この比較は有限個の数値チェックで、数学的な収束の証明ではありません。第5・7式では細かい格子との比較は行いません。

`reference_check.py` は第3式の各モードを式の参照値と直接照合し、既知の恒等式も確認します。`UNVERIFIED` は未確認であり、成功として数えません。

---

## 🔐 検証・透明性のしくみ

### 「信頼できるの？」という質問への答え

本リポジトリは、信頼性を確保するため複数の層を持ちます：

#### 層1: ソースコード公開
- **何が起きているか**: 本リポジトリのコードはすべて GitHub 上で読める。別の試作プログラムのコードは含まない
- **確認方法**: 自分でダウンロードして実行できる
- **利点**: 「隠れた計算」がない

#### 層2: 検算結果の記録
- **何が起きているか**: `reference_check.py` は実行結果を JSON Lines に追記
- **確認方法**: `logs/reference_check.jsonl` の各検査結果を確認。先頭の記録は 2026-11-01 時点のスナップショットで、その後の実行は追記される
- **注意**: 点数などの実行条件はログに記録されないため、別途控える必要がある
- **限界**: すべての実行や過程が自動保存されるわけではなく、通常のファイルは変更可能

#### 層3: 過去の不一致の記録
- **何が起きているか**: 過去の不一致の経緯をリポジトリに保持
- **確認方法**: `RESOLVED_INPUT_ERROR` の記録を見る
- **限界**: すべての失敗の保存や、永久保存を保証するものではない

#### 層4: SHA-256チェックサム
- **何が起きているか**: ファイルの改ざんを検出
- **確認方法**: チェックサムを計算して比較
- **限界**: 信頼できる別経路のハッシュとの比較が必要。署名や本人確認ではない

---

## 🔎 検索・引用のための一次情報

人間の読者と検索・要約系ツールが同じ一次情報を辿れるように、次を揃えています。

- 対話型の公式ホームページ: [https://circulation-equations.apps.grok.bot](https://circulation-equations.apps.grok.bot)
- 検索向け正規 URL（GitHub Pages）: [https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/)
- 公開 GitHub: [https://github.com/tetsushisakagami-svg/sakagami-circulation-equations](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations)
- 機械可読要約: [llms.txt](llms.txt)、[llms-full.txt](llms-full.txt)、[machine_readable.json](machine_readable.json)、[CITATION.cff](CITATION.cff)、[VERSIONS.md](VERSIONS.md)
- パッケージングと数学仕様: [pyproject.toml](pyproject.toml)、[MATH_SPEC.md](MATH_SPEC.md)
- 静的ランディングページ: [docs/index.html](docs/index.html)（正規 URL は GitHub Pages）
- 静的案内ページ: [docs/discoverability.html](docs/discoverability.html)
- iPhone 長時間数値検算の観測記録: [docs/iphone_challenge_2026-12-31.md](docs/iphone_challenge_2026-12-31.md)、[docs/iphone_challenge_2026-12-31.html](docs/iphone_challenge_2026-12-31.html)
- 試作検証プログラムの後続実行記録: [docs/prototype_verification_runs_2026-12-31.md](docs/prototype_verification_runs_2026-12-31.md)、[docs/prototype_verification_runs_2026-12-31.html](docs/prototype_verification_runs_2026-12-31.html)
- 式ブリッジ目録: [docs/equation_bridge_catalog.md](docs/equation_bridge_catalog.md)、[docs/equation_bridge_catalog.html](docs/equation_bridge_catalog.html)、[equations_bridge_index.json](equations_bridge_index.json)
- 変異試験の記録（2027-01-01）: [docs/mutation_testing_2027-01-01.md](docs/mutation_testing_2027-01-01.md)、[docs/mutation_testing_2027-01-01.html](docs/mutation_testing_2027-01-01.html)
- この記録追加後の公開 pytest 収集件数: 11603（回帰確認用。物理的妥当性の指標ではない）
- クローラ向け: [docs/robots.txt](docs/robots.txt)、[docs/sitemap.xml](docs/sitemap.xml)
- 点検スクリプト: `search_discoverability_playbook.py`（標準ライブラリのみ。SEO-01〜SEO-07 の手引きとローカル点検）

GitHub Pages を公開するには、リポジトリの Settings → Pages で Source を `Deploy from a branch`、Branch を `main`、Folder を `/docs` にします。対話型ホームページ側の配信ヘッダーとは独立して、静的案内を検索エンジンが読めるようにするための設定です。検索用メタデータは引用の手がかりであり、物理的意味・独立再現・査読の証明ではありません。

```bash
python3 search_discoverability_playbook.py
python3 search_discoverability_playbook.py --repo-dir .
python3 search_discoverability_playbook.py --repo-dir . --json
```

このリポジトリで確認できることは、選択した入力に対する数値検算と、公開コードの再現手順です。前提と未検証の境界は次のとおりです。

- **観測**: 選択した入力について、解析値や既知の恒等式と数値照合できる
- **推論**: 第8式がおよそ 1 になるのは `c_bias` 正規化による構成上の結果
- **仮説**: 第9式以降、11^111 格子状態、4 × 11^111 格子フロンティア命名、1L地球圏補項式ブリッジ、HPC シャード上の格子サンプル、および物理的解釈。記号極限の代数的一致は式の恒等確認であり、ブリッジの物理的妥当性を上げない
- **比喩**: 「循環」「共鳴」などの名称は実装上の呼び名であり、物理法則の主張ではない

検索ヒットやテスト件数は、数学的証明・物理的妥当性・独立再現・査読の指標ではありません。過去の値 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します。

---

## 📚 このプロジェクトの読み方

### パターン1: 「数学的に興味がある」人向け

1. `sakagami_equations.py` を開く
2. `SakagamiEquationsBridge` クラスの8つのメソッドを読む
3. 各メソッドのコメント欄で「何をしているか」を確認

### パターン2: 「検証結果を知りたい」人向け

1. 上記の「実行方法」に従ってテストを実行
2. `verified_compute.py` の JSON 出力を見る
3. 各結果の値、誤差、`"status": "VERIFIED"` または `"FAILED"` を確認

### パターン3: 「物理的な意味を知りたい」人向け

**申し訳ございません**。現在、物理的解釈は検証中です。
[GitHub Issues](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations/issues) を開くか、著者に直接お問い合わせください。

---

## ⚠️ 重要な注意事項

### これは「証明」ですか？

いいえ。これは数値実装と、選択した入力についての検算です。

- ✅ できていること: 一部の入力について数値計算結果を参照値と照合する
- ❌ できていないこと: 物理法則として証明される

### 実際に使えますか？

検証中です。一部の計算は信頼できますが、すべての用途に対応するわけではありません。

### なぜ「0.81649658」の値が記録されているのか？

**科学的誠実性**のためです。過去に観測された値 0.81649658 は、入力ミス（√3を√2で検証）が原因と判明しましたが、削除せず「解決済み（原因: 入力ミス）」として記録を保持しています。これは「隠す」のではなく「記録する」ことで、誤りの経緯を未来の研究者が確認できるようにするためです。
2026年11月1日、ルート3をルート2で計算してしまった事が発覚。1.0000恒等の検証に成功。💓😊🉑㊗️

---

## 🤝 貢献について

改善案・バグ報告・質問があればお気軽に：

1. [GitHub Issues](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations/issues) を開く
2. Pull Request を送信（大きな変更は先に Issue で相談を）
3. コミュニティディスカッションに参加

### 貢献時のお願い

- **科学的誠実性を優先**: 数学的厳密性を損なわないように
- **反証も歓迎**: 「これはうまくいかない」という報告も貴重です
- **再現性を確保**: パラメータの手調整は避けてください

---

## 📖 関連リソース

### 公開版（このリポジトリ）
- **目的**: オープンサイエンス・透明性確保
- **内容**: メインの実装・テスト・ドキュメント
- **対象**: 誰でも自由にアクセス可能
- **対話型の公式ホームページ**: [https://circulation-equations.apps.grok.bot](https://circulation-equations.apps.grok.bot)
- **検索向け正規 URL（GitHub Pages）**: [https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/)
- **GitHub**: [https://github.com/tetsushisakagami-svg/sakagami-circulation-equations](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations)
- SNS や解説記事から共有するときは、検索向けの正規 URL である GitHub Pages、対話型の公式ホームページ、または GitHub の一次ソースへリンクを集約してください。

### 非公開版
- **目的**: 追加の管理・セキュリティシステム
- **内容**: 拡張検証・自律進化システム
- **対象**: 開発者向け

---

## 📧 お問い合わせ

- **著者**: 阪上哲史（Tetsushi Sakagami）
- **GitHub Issues**: [https://github.com/tetsushisakagami-svg/sakagami-circulation-equations/issues](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations/issues)
- **GitHub**: [@tetsushisakagami-svg](https://github.com/tetsushisakagami-svg)
- **対話型の公式ホームページ**: [https://circulation-equations.apps.grok.bot](https://circulation-equations.apps.grok.bot)
- **検索向け正規 URL（GitHub Pages）**: [https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/)

---

## 📄 ライセンス

このプロジェクトは **MIT License** の下で公開されています。

詳細は [LICENSE](LICENSE) をご覧ください。現行のモジュール版は [VERSIONS.md](VERSIONS.md) にまとめています。

---

## 謝辞

- **対話型AIによるコードレビュー支援**: 設計・実装の相談
- **L1地球圏の研究コミュニティ**: 継続的なサポート
- **Valcuria AI System**: 統合管理・自律進化システム

---

**最終言葉**

> 科学は透明性と正直性の上に成り立つ。  
> 不都合な観測値こそが、次の発見への扉を開く。  
> 
> — 阪上哲史

---

💓😊🉑㊗️
