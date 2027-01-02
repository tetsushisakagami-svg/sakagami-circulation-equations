# 変異試験の記録（2027年1月1日）

- **区分:** 観測。検出率など、測定件数から割った値は推論。
- **目的:** 公開リポジトリの照合コードが、意図的に壊した値を受け入れるかどうかを残す。
- **前提:** 対象ファイル・リポジトリ・実行中ジョブは変更していない。計算結果や格納値だけを、読み込んだプロセスのメモリ上で差し替えた。物理的な正しさは `NOT_VERIFIED`。
- **一文要約:** この記録は照合の見逃しと、その後に入れた判定の修正を残す観測メモであり、物理法則の証明ではない。

English summary: On 2027-01-01, selected public checkers were mutated in memory only. Some bad values were accepted. Later public fixes tightened those checks. Near-zero sign flips inside tolerance remain indistinguishable by tolerance. Keyless hashes still accept a rebuilt body, hash, and anchor together; only a separately stored pin / expected SHA-256 catches that case. Physical correctness is `NOT_VERIFIED`.

物理的妥当性は `NOT_VERIFIED` です。この記録は全件合格を主張しません。件数は回帰確認用であり、物理的妥当性の指標ではありません。

## 方法（観測）

2027-01-01 に、公開コードの照合を4段階で試しました。

1. Step A: `verified_compute.py`（01:19–01:21）。格子は軽量化のため `num_points=1000`。許容誤差は既定の `1e-6`。
2. Step B: `reference_check.py`（07:20–07:22）。格子は対象の既定どおり `num_points=10000`。許容誤差は対象の `TOL = 1e-9`。
3. Step C: `sakagami_core_validation_suite.py`（13:22–13:27）。格子は対象の既定どおり `mesh_grid=(128, 128, 128)`。
4. Step D: 署名台帳 / ハッシュ鎖の検証（19:28:45）。調べた範囲では、行ごとの署名、prev hash、ハッシュ鎖を検証する専用コードは見つからなかった。近い照合として `kindrithia_canonical_guard_v1_004.py` の `verify` と `molecular_mapper_report.py` の `load_report` を試した。

微小誤差はいずれも `0.001`。1ずらしは、検証対象の計算結果 ±1 として入れた。格子点数 ±1 は、値が壊れるとは限らないため主集計に入れていない。

判定:

- DETECTED: 変異後に不合格になった、または例外で拒否された。
- MISSED: 変異後も受け入れられた。
- EQUIVALENT: 変異しても値が元と完全に同じで、照合が受け入れた。
- NOT_RUN: その変異を適用できない、または対象にその照合がない。
- 検出率 = DETECTED / (DETECTED + MISSED + CHECK_ERROR)。EQUIVALENT と NOT_RUN は分母に入れない。検出率は推論。

## 主結果の件数（観測。検出率は推論）

| 段階 | 対象 | DETECTED | MISSED | EQUIVALENT | CHECK_ERROR | NOT_RUN | 検出率 |
|---|---|---|---|---|---|---|---|
| A | `verified_compute.py` | 17 | 1 | 0 | 0 | 3 | 17/18 = 0.9444 |
| B | `reference_check.py` | 30 | 5 | 0 | 0 | 13 | 30/35 = 0.8571 |
| C | `sakagami_core_validation_suite.py` | 38 | 20 | 2 | 0 | 12 | 38/58 = 0.6552 |
| D 主結果 | guard と mapper。ハッシュや期待アンカーは書き換えない | 24 | 0 | 3 | 0 | 0 | 24/24 = 1.0000 |

Step D の主結果 24/24 は、ハッシュや期待アンカーをそのまま残した変異に限る。ハッシュまたはアンカーまで作り直した別枠は、DETECTED 2、MISSED 7、EQUIVALENT 0、NOT_RUN 1、検出率 2/9 = 0.2222。主結果と別枠を合わせると DETECTED 26、MISSED 7、EQUIVALENT 3、NOT_RUN 1、検出率 26/33 = 0.7879。

suite 確認など、主集計とは別の確認件数は、各段階の記録に分けてあり、上の表には足していない。

## 見逃し（観測と推論）

### Step A

- 観測: eq5 の符号反転は、値が `-1.1368683772161603e-16` から `+1.1368683772161603e-16` に変わったが、status は VERIFIED のまま。`num_points=100` と `10000` でも VERIFIED のまま。
- 推論: 参照値が 0 で、反転後の絶対値も許容誤差 `1e-6` よりずっと小さいため、符号だけが変わっても誤差判定は通る。値が完全に同じではないので EQUIVALENT にはしていない。

### Step B

- 観測: `check_odd_function` は、第6式の戻り値 True に +1、符号反転、+0.001、NaN を入れても `passed=True` のまま。True-1 だけ `passed=False` になった。
- 推論: 当時の検査は戻り値が True かどうかではなく、真偽値として真かどうかだけを見ていた。2、-1、1.001、NaN は真なので通り、0 は偽なので落ちる。
- 観測: `check_derivative_of_cos` の第5式平均の符号反転は、`2.7284841053187845e-16` から `-2.7284841053187845e-16` に変わったが、`passed=True` のまま。
- 推論: 参照が 0 付近で、反転後の絶対値も許容誤差 `1e-9` よりずっと小さいため、符号だけでは落ちない。Step A の eq5 符号反転と同じ種類。

### Step C

- 観測: 5つの残差はどれも、結果-1 と符号反転のあと PASS のまま。結果+1、+0.001、NaN は FAIL。当時の判定は `residual <= tolerance` で、絶対値を取っていなかった。
- 推論: 残差は非負の小さい値なので、負になった値はしきい値以下として通る。
- 観測: 格納された `backend_diff` の -1 は `-1.0` になり、PASS のまま。当時の判定は `backend_diff < 1e-14` で、格納値の絶対値を取り直していなかった。
- 推論: 負の差は通る。
- 観測: `operator_consistency` と `reproducibility` は True に +1、符号反転、+0.001、NaN を入れても `all_pass=True`。True-1 だけ `all_pass=False`。
- 推論: 当時の判定は値が True かどうかではなく、真かどうかだけを見ていた。Step B の `check_odd_function` と同じ種類。
- 観測: `t_dot_l` の符号反転は PASS のまま。`t_dot_g` の符号反転と `backend_diff` の符号反転は、元の `0.0` と等しい `-0.0` なので EQUIVALENT。

### Step D

- 観測: 調べた範囲では、行ごとの署名、prev hash、ハッシュ鎖を検証する専用コードは見つからなかった。
- 推論: Step D の結果は、「署名台帳のハッシュ鎖」そのものの検出ではなく、リポジトリ内にあるハッシュ照合の検出である。
- 観測: guard は、本文を変えてマニフェストを作り直し、期待するマニフェスト SHA-256 まで新しい値に置き換えると受け入れた。
- 推論: 期待アンカーは外から渡す値で、アンカー自体が別に固定されていなければ、本文とマニフェストとアンカーを揃えた差し替えは一致として通る。
- 観測: mapper は、数値の +1、-1、符号反転、+0.001、スコアの入れ替え、`nearest_pairs` の変更のあと sha256 を計算し直すと受け入れた。
- 推論: この sha256 は鍵なしなので、中身を変えた人がハッシュも計算し直せば一致する。ハッシュを残したままの変更は、今回の主結果では拒否された。

## その後の修正（公開コード）

変異試験のあと、公開リポジトリでは次の判定を入れた。正しい入力に対する既定の合否は維持し、許容誤差は緩めていない。

- `reference_check.check_odd_function`: 戻り値が本当の `True` のときだけ合格。2、-1、1.001、NaN は不合格。
- `sakagami_core_validation_suite.py`: 残差は有限かつ `0 <= r <=` 上限。`backend_diff` は有限かつ `|diff| <` 上限。真偽フラグは本当の `True` のときだけ合格。
- guard と mapper: 別に渡した控えのアンカー / 期待 SHA-256 があるとき、一致しなければ拒否する。指定しなければ、従来の既定判定のまま。
- `verified_compute.py` と `reference_check.py` の第5式付近: 0 付近の符号反転は許容誤差では区別できない、という注記を残した。動作は変えていない。

この記録を書いた時点では、変異試験そのものは再実行していない。回帰テストは、修正を戻すと落ちるようにしてある。

## 残る限界（観測と推論）

- 観測: 参照が 0 付近の符号反転は、反転後の絶対値が許容誤差より小さいと、許容誤差の判定では区別できない。
- 推論: これは EQUIVALENT-by-tolerance であり、判定の誤りとして新しい物理基準は足していない。値が完全に同じではない見逃しは、EQUIVALENT とは分けて記録する。
- 観測: 鍵なしハッシュは、中身とハッシュとアンカーを揃えて作り直すと一致する。
- 推論: アンカーは別に保管する必要がある。別に保管した控えを渡したときだけ、その作り直しを拒否できる。控えまで一緒に差し替えられた場合は、この方法でも検出できない。
- 観測: Step A〜C の対象には、記録や台帳の照合がなかった。NOT_RUN であり、見逃しには数えていない。

物理的な正しさは `NOT_VERIFIED` です。
