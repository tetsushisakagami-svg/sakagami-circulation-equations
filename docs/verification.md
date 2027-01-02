# 検証バンドル / Verification bundle

Verification Laboratory v4.106.

**日本語:** 「検証できる」とは、記録した期待値を同じ固定入力で再計算し、公開した許容差の中で一致することです。これは数値の再現性だけを意味します。物理的な正しさ、独立再現、査読は意味しません。`physical_validity` は `NOT_VERIFIED` のままです。`REPRODUCED` は、再計算値が記録値と許容差の中で一致したことだけを意味します。「正しい」「物理的に検証済み」という意味ではありません。

**English:** “Verifiable” means numerical reproducibility: recompute the recorded expected value from the fixed input and compare it within the published tolerance. It does not mean physical correctness, independent replication, or peer review. `physical_validity` remains `NOT_VERIFIED`. `REPRODUCED` means only that the recomputed value matched the recorded value within tolerance. It does not mean the equation is physically correct.

## 公開ファイル / Published files

- JSONL: https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/verification/equations_11111_verification.jsonl
- Manifest: https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/verification/manifest.json
- Catalog manifest: https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/equations_11111_manifest.json
- Generation rules: https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/equations_11111_spec.md

同じ JSONL と manifest はリポジトリの `verification/` にもあります。

The 11^111 lattice is not yet covered by this verification bundle. That coverage is planned for v4.107: an index-to-state spec, fixed and seeded sample vectors, and a stdlib single-index verifier. v4.106 covers eq1–eq11111 only. `equations_11_pow_111_manifest.json` is published on Pages as an identical copy of the root file.

## 再計算 / Recompute

```bash
python3 tools/verify_equation.py eq1234
python3 tools/verify_equation.py eq112 eq130
python3 tools/verify_equation.py --all
```

`--all` は検査件数、`REPRODUCED` 件数、`REPRODUCED_FROM_SPEC` 件数、`MISMATCH` 件数、JSONL の SHA-256、Merkle root、および `verification/numeric_digests_n2000.json` の `num_points` / spec / 14 digest を表示または照合します。不一致があれば終了コードは 0 以外です。切れた JSONL 行は `MISMATCH` と `malformed row` を出し、終了コードは 0 以外です。

期待値は `tools/build_verification_bundle.py` がリポジトリの評価器で作ります。`verify --all` はその評価器で再計算し、さらに `tools/spec_recompute.py` でも照合します。後者は spec から書いた独立経路で、評価器を import しません。カタログ LaTeX が省略されている eq12, eq45, eq57, eq72, eq99, eq109, eq110, eq111 は `REPRODUCED_FROM_SPEC` と表示します。

eq8 の許容差は用途で違います。`PHYSICAL_FLOOR=1e-9` は床定数です。`equation_physics_bridge.py` の eq8 対応検査は `|eq8-1|<1e-5` です。`verified_compute.py` の既定許容差は `1e-6` です。`reference_check.py` の `TOL` は `1e-9` です。格子と用途が違うので、この三つは統一していません。残差が 0 付近の対応検査は絶対値で両側判定します。

この環境での `--all` 実測は次のとおりです。単位は decimal MB（1 MB = 1,000,000 bytes）です。Linux のピーク RSS は KiB で測り、bytes = KiB × 1024 として換算しました。70 MB 予算は 70,000,000 bytes です。

- Python 3.10.22 / NumPy 2.2.6: 約 0.61 秒、ピーク RSS 46100 KiB（47.206 MB）
- Python 3.12.3 / NumPy 2.5.5: 約 0.53 秒、ピーク RSS 41256 KiB（42.246 MB）

件数は回帰確認用であり、物理的妥当性の指標ではありません。

## 許容差 / Tolerance

各行の `atol` と `rtol` は `1e-11` です。`tools/verify_equation.py` は行に書かれた許容差ではなく、この固定値で判定します。行の `atol` または `rtol` が `1e-11` と違う場合は `MISMATCH` です。判定は `abs(observed - expected) <= atol + rtol * abs(expected)` です。期待値は 12 有効数字です。`abs(value) < 1e-12` の値は `0` として保存します。

この作業マシンでは、Python 3.10.22 / NumPy 2.2.6 と Python 3.12.3 / NumPy 2.5.5 の 12 有効数字の行は一致しました。GitHub Actions の Python 3.10 runner では、一部の行の 12 有効数字と 10 有効数字がこの公開ファイルと一致しないことがあります。差は `atol=1e-11` と `rtol=1e-11` の内側です。公開 JSONL と pinned digest は committed file を正とします。binary64 のままでは 300 式が異なり、最大絶対差は `4.45e-16`、最大相対差は `2.92e-16` でした。12 有効数字への丸めは最大で相対 `5.0e-12`、絶対 `5.0e-5` です。`1e-11` はその測定差と保存丸めより大きく、余裕があります。`num_points` を 2000 から 100 に変えると 4011 個の値が変わったので、各行に `num_points` を固定しています。

式本文は行に入れません。生成規則は [docs/equations_11111_spec.md](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/equations_11111_spec.md) に族ごとに書いてあります。カタログの LaTeX 文字列は表示用です。規範となる式は spec の ASCII `expression` です。

eq112–eq11111 の安定参照は、JSONL の行番号（行 N が eqN）と、spec の族アンカーです。例: 行 1234 と `equations_11111_spec.md#golden_blend`。

マージ後は、`llms.txt` の絶対リンクがすべて HTTP 200 を返すことを確認します。Pages に出す根ファイルは `docs/` の同一コピーです。

検証出力は `exact`、`within_tolerance`、`exceeds_tolerance` を数えます。`exact` または `within_tolerance` の行は `REPRODUCED`、それ以外は `MISMATCH` です。`within tolerance` は浮動小数点の再現だけを意味し、数学的恒等や物理的妥当性ではありません。NaN と inf は拒否し、`MISMATCH` にします。`-0.0` は整形前に `0.0` にします。

数値ダイジェストは、凍結した検証仕様と各行の `canonical` だけを、正規 JSON でハッシュします。payload のキーは `spec` と `expected` で、`expected` の各要素は `{"id": ..., "canonical": ...}` です。ダイジェストは 10 有効数字の `canonical` を使い、12 有効数字の `expected_value` は使いません。観測値と status は入れません。

## ラベル / Labels

- eq1–eq8: `観測・数値検算対象` / `SELECTED_INPUT_NUMERICAL_CHECK`
- eq9–eq11111: `仮説` / `HYPOTHESIS`
- すべての行: `physical_validity: NOT_VERIFIED`

## Merkle root

葉は eq1 から eq11111 の順です。葉 i は、`row_sha256` を除いた正規 JSON 行の SHA-256 です。正規 JSON は UTF-8、キー順、区切り `(',', ':')`、末尾改行なしです。親は左 32 バイトと右 32 バイトを連結した SHA-256 です。段の個数が奇数なら、最後のダイジェストを自分自身と組みます。ルートは最終ダイジェストの小文字 hex です。
