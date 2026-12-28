# SymPy 記号検証 / Symbolic Verification

Verification Laboratory v3.700 の記号検証です。実装は `symbolic_verification.py`（`PACKAGE_VERSION = "3.100"`）です。

`earth_1l_special_bridge.py` の 9 ブリッジについて、書かれた式の代数構造だけを検査します。

## 位置づけ

- 記号極限 `lim_{λ→0} f(x, λ) == f_std(x)` は、標準 1L 式との代数的恒等の確認です。この一致は `観測` / `SYMBOLIC_LIMIT_VERIFIED` として記録します。
- ブリッジ本体のラベルは `仮説` のままです。`physical_validity: NOT_VERIFIED`。
- 検証範囲は `symbolic_scope: ALGEBRAIC_LIMIT_AND_DIMENSIONAL_CONSISTENCY_ONLY` です。
- 物理的意味、独立再現、査読は未検証です。記号極限の一致は既存物理の反証・置換ではありません。
- 観測・推論・仮説・比喩を区別します。
- 過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持します。
- `c_bias = 1/(6*sqrt(3))` は第8式を 1 にするための正規化であり、幾何学的由来は未確認です。
- `11**111` および `4 * 11**111` は全列挙しません。

## 検査内容

1. 各ブリッジの記号極限が、対応する標準 1L 式と恒等であること
2. `λ = 0` まわりの一次 Taylor / 級数展開と、先頭の `O(λ)` 補正項
3. 無次元パラメータ `λ` と、`β = v/c`、`r_s/r`、`δx/L` などの無次元比が次元を変えないこと
4. 代表的な非零 `λ` で、記号式と数値実装の相対誤差が `< 1e-12` であること

偶数冪の補正（たとえば `(λκ)²`）では、一次の `O(λ)` 項は 0 になります。弱場ポテンシャル、クラウジウスエントロピー、ハイゼンベルク下限のように分母へ `λ` が一次で入る式では、非零の `O(λ)` 項を報告します。

## 実行

```bash
pip install -r requirements.txt
python3 symbolic_verification.py --verify --json
```

検査件数や記号極限の一致は、数学的証明・物理的妥当性・独立再現・査読の指標ではありません。
