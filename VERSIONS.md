# 阪上循環方程式群 - バージョン管理
## Sakagami Circulation Equations - Version Management

著者：阪上哲史 (Tetsushi Sakagami)  
GitHub: [tetsushisakagami-svg](https://github.com/tetsushisakagami-svg)  
公開リポジトリ: [https://github.com/tetsushisakagami-svg/sakagami-circulation-equations](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations)  
対話型の公式ホームページ: [https://circulation-equations.apps.grok.bot](https://circulation-equations.apps.grok.bot)  
検索向け正規 URL（GitHub Pages）: [https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/)

この文書は **main ブランチに実際に存在する公開コード** の版を記録します。
物理的意味、独立再現、査読は未検証です。数値検算は選択した入力に対する確認であり、全入力の無矛盾性や自然界の法則を証明しません。観測・推論・仮説・比喩を区別します。

過去の不一致記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は削除しません。

---

## 現在の公開版（main）

**Verification Laboratory:** v4.106  
**更新日:** 2027-01-02

| モジュール | ファイル | 版 | 役割 | 限界 |
|---|---|---|---|---|
| 主要8式 | `sakagami_equations.py` | 2.300 | 第1〜8式の数値実装 | 第8式の 1.0 は `c_bias` 正規化による |
| 補講式 | `sakagami_equations_extension.py` | 1.02 | 第9〜12式 | 仮説・数値実験 |
| 111式カタログ | `sakagami_equations_111.py` | 2.300 | 第1〜111式のカタログと評価器 | 第9〜111式は仮説。物理的妥当性は未検証 |
| 11111式カタログ | `sakagami_equations_11111.py` | catalog 2.400 / laboratory 4.106 | 第1〜11111式の仮説補正カタログと評価器 | 第9〜11111式は仮説。物理的妥当性は未検証 |
| 11^111 補正格子 | `sakagami_equations_11_pow_111.py` | catalog 2.500 / laboratory 4.106 | `{0..10}^{111}` の遅延 BigInt 全単射と有界評価器 | 格子状態は仮説。全列挙は不可能。物理的妥当性は未検証 |
| Kindrithia Unified Pipeline | `kindrithia_unified_pipeline.py` | 1.0 / laboratory 4.106 | 4層すべての式・格子状態に対する注釈レポートと AI ログ | 生成物は仮説注釈メモ。査読・物理的証明ではない |
| てっちゃん予想検出器 | `tetsushi_conjecture_detector.py` | 2.100 / laboratory 4.106 | 有界軌道の有限ステップ思考実験、格子結合、4,400 / 44,000 命名スライス、4×11^111 格子フロンティア命名 | 非終端性・物理法則の証明ではない。命名は記号的仮説ラベル |
| 1L地球圏特殊ブリッジ | `earth_1l_special_bridge.py` | 2.900 / laboratory 4.106 | 1L参照式と循環定数を結ぶ補項式ブリッジ | 全エントリは仮説。既存物理の反証ではない。物理的妥当性は未検証 |
| HPC / スパコン互換ブリッジ | `hpc_supercomputer_bridge.py` | 3.000 / laboratory 4.106 | 標準ライブラリの決定論的シャード実行・結合・ローカル検証 | 外部スパコン未実行。仮説出力は NOT_VERIFIED |
| SymPy 記号検証 | `symbolic_verification.py` | 3.100 / laboratory 4.106 | 9 ブリッジの記号極限・O(λ) 展開・次元整合・数値照合 | 代数的恒等の確認。物理的妥当性は未検証 |
| 標準パッケージング | `pyproject.toml` | 4.106 | PEP 621 メタデータ、任意 extras、CLI エントリポイント | インストール手順であり、物理的妥当性の証明ではない |
| 数学仕様 | `MATH_SPEC.md` | laboratory 4.106 | 記号・SI単位・9ブリッジ・検証範囲の仕様 | 比喩を排した仕様書。物理的意味は未検証 |
| CODATA 2022 反証ベンチマーク | `falsification_benchmark.py` | 3.300 / laboratory 4.106 | CODATA 2022 定数、収束次数、λ_max 二分法、除外判定 | 反証基準であり、物理的妥当性の証明ではない |
| 任意精度・区間演算監査 | `precision_and_interval_audit.py` | 4.106 / laboratory 4.106 | 50桁 decimal、区間包囲、float64 誤差境界、C99 カーネル照合 | 数値誤差境界の観測。物理的妥当性の証明ではない |
| C99 参照カーネル | `kernels/sakagami_kernel.c` | 4.106 / laboratory 4.106 | 純 C99 のブリッジ数値評価とローカルベンチマーク | LOCAL_BENCHMARK_ONLY。物理的真理の証明ではない |
| プロパティスケール検査 | `property_scale_harness.py` | 4.106 / laboratory 4.106 | 対称行列・有界軌道・疲労ガード・SHA-256 キーの決定論検査 | 回帰確認であり、物理的妥当性の証明ではない |
| シャード不変条件スケール検査 | `sharded_invariant_scale.py` | 4.106 / laboratory 4.106 | 1,111,111 件を 112 シャードで逐次検査するメモリ効率エンジン | pytest 収集件数とシャード検査件数は別。回帰確認であり物理的妥当性の証明ではない |
| C99 シャード監査カーネル | `kernels/sharded_invariant_kernel.c` | 4.106 / laboratory 4.106 | 純 C99 のマルチスレッド不変条件監査 | pytest 件数・CI シャード件数・任意ローカルベンチマークは別。物理的真理の証明ではない |
| C99 シャード監査ブリッジ | `c99_sharded_audit_bridge.py` | 4.106 / laboratory 4.106 | Python 対 C99 の厳密照合と 11,111,111 件 CI スケール検査 | C/Python 一致は回帰確認。外部スパコン実行ではない |
| スケーリング手順 | `scaling_recipe_bridge.py` | 4.106 / laboratory 4.106 | 閉形式計数、カウンタ添字、整数ダイジェスト、SIMD、Merkle、チェックポイント、GPU ソース、抜き取り再計算 | 10^20 件・GPU・外部スパコンは未実行。見積もりは推論 |
| シャード実行ガード | `sharded_run_guard.py` | 4.106 / laboratory 4.106 | 資源停止と真正不一致の区別、再開拒否、ロック解放 | 回帰確認であり、物理的妥当性の証明ではない |
| 11111式階層索引 | `equations_11111_hierarchy.json` | laboratory 4.106 | 層・族・モード範囲の機械可読索引 | 番地であり、物理的妥当性の主張ではない |
| 式ブリッジ目録 | `equation_physics_bridge.py` | 4.106 / laboratory 4.106 | 記号・定義域・SI次元・対応関係・反証可能性の索引と検査 | 対応関係は書かれた式についての記録。物理的妥当性は未検証 |
| 検索ヒット率改善ガイド | `search_discoverability_playbook.py` | 1.100 / laboratory 4.106 | SEO-01〜SEO-07 の手引きとローカル点検。GitHub Pages 案内・robots・sitemap を点検 | 検索順位・点検スコアは物理的妥当性や査読の指標ではない |
| 統合版 | `sakagami_equations_v3_01.py` | 3.02-TetsushiWeb | 第1〜12式 + ガバナンス入力 | 疲労等は入力値。人間の状態は検知しない |
| 検証付き演算 | `verified_compute.py` | laboratory 4.106 | 解析値・格子比較 | 有限格子の比較であり収束証明ではない |
| 既知恒等式照合 | `reference_check.py` | laboratory 4.106 | Cassini 等との照合 | `UNVERIFIED` は合格ではない |
| 検証スイート | `sakagami_core_validation_suite.py` | 2.100 | モデル問題の残差実測 | ALL_GREEN 固定表示は廃止。C/OpenMP 未実装 |
| Valcuria Engine | `valcuria_engine_v1_100.py` | 1.110 | Hardy Z(t) 探索・幾何 | リーマン予想の証明ではない。ファイル名は互換のため維持 |
| Juno-Val Audit Core | `juno_val_audit_core_v1_200.c` | 1.200 | 文字列指標の監査 | GREEN は設定パターン未検出のみ |
| Kindrithia Charter | `kindrithia_charter_practical_v1_003.py` | 正本 1.003 / compiler 1.003.1 | 正本ファイルのハッシュ照合 | 正本 TXT は変更していない |
| Canonical Guard | `kindrithia_canonical_guard_v1_004.py` | 1.004 | Fail-closed Manifest 検証 | SHA-256 は署名ではない |
| Canonical Finalize | `kindrithia_canonical_finalize_v1_005.py` | 1.005 | pin → hash → verify | 生成物は未実行なら存在しない |
| Public pipeline | `kindrithia_public_validation_pipeline_v1_0.py` | 1.1 | 公開検証手順 | 既定は dry-run |
| Repair patch | `kindrithia_repository_repair_patch_v1_1.py` | 1.2 | 文書・LICENSE 検査 | 数学・物理の証明ではない |
| Status report | `kindrithia_system_status_report_v1_0.py` | 1.1 | ファイル有無の報告 | ハードコードの合格件数は使わない |
| 宇宙論モデル | `tetsushi_cosmology_v3_00.py` | 3.00 | 仮説シミュレーション | 観測結果ではない |
| Gemini bridge | `sakagami_gemini_bridge.py` | 1.000 | 任意の実験用送信 | 既定はドライラン |
| てっちゃん予想（互換） | `てっちゃん予想` | 1.002 | 有限サンプル | 数学的証明ではない。現行検出器は v2.100 |
| Casimir simulator | `sakagami_repulsive_gradient_casimir_simulator.py` | 1.001 | 仮説シミュレーション | 旧名の U+2060 を除去 |
| Warp gap note | `実際問題ワープに足りないアレコレ` | 1.006 | C 診断コード | 物理的肯定ではない |

ファイル名に旧版番号が残っているもの（例: `valcuria_engine_v1_100.py`）は、既存の import / テスト / 文書参照を壊さないための互換名です。実行時の `VERSION` 定数と本表を正とします。

---

## 歴史記録（削除しない）

- `0.81649658 = sqrt(2/3)` は、√3 の検証に √2 を使った入力ミス。状態は `RESOLVED_INPUT_ERROR`。記録は保持する。
- 2026-11-01: 入力ミスの経緯を README に記録。
- 旧 README 表記 `Verification Laboratory v2.100` は v2.200 に更新した。
- 2026-12-27: 公開研究室版を v2.300 とし、第9〜111式を仮説ラベル付きの111式カタログとして追加した。第1〜12式の既存数値結果は維持する。
- 2026-12-27: 公開研究室版を v2.400 とし、第112〜11111式を仮説ラベル付きの補正カタログとして追加した。第1〜111式の既存数値結果は維持する。完全な11111件JSONは git に含めない。
- 2026-12-27: 11111式カタログの SHA-256 ダイジェストを、環境依存の IEEE-754 全桁ではなく構造メタデータと有効数字10桁の値から作るよう修正した。
- 2026-12-27: コミットする `catalog_digest_sha256` を構造カタログ（文字列と整数）だけにし、数値評価ダイジェストは実行時専用にした。
- 2026-12-27: 公開研究室版を v2.500 とし、物質化済み第112〜11111式を `{0..10}^{111}` の遅延 BigInt 補正格子へ埋め込んだ。`11**111` は観測可能な宇宙の原子数規模を超えるため全列挙せず、第1〜11111式の既存数値結果は維持する。
- 2026-12-27: 公開研究室版を v2.600 とし、Kindrithia Unified Pipeline v1.0 により第1〜11111式と任意の 11^111 格子状態へ論文調の仮説注釈レポートと AI ログを付与できるようにした。生成物は構造化注釈記録であり、査読・物理的証明・最終理論ではない。
- 2026-12-27: 公開研究室版を v2.700 とし、てっちゃん予想 v2.000 の有限ステップ有界軌道検出器を4層カタログと Kindrithia Unified Pipeline に接続した。有限サンプルは思考実験であり、非終端性・物理法則・査読の証明ではない。
- 2026-12-27: 公開研究室版を v2.800 とし、てっちゃん予想 v2.100 で 4×11^111 記号仮説空間の格子フロンティア・ハウスクラス10種と Valcuria 決定論的命名を追加した。全エントリは `仮説` / `NOT_VERIFIED` であり、空間の全列挙や完全ダンプは行わない。
- 2026-12-27: 公開研究室版 v2.800 のまま、`search_discoverability_playbook.py` と公式ホームページ https://circulation-equations.apps.grok.bot への正準リンク、`docs/discoverability.html` を追加した。検索用メタデータは引用の手がかりであり、物理的意味・独立再現・査読の証明ではない。
- 2026-12-28: 公開研究室版を v2.900 とし、1L地球圏の標準参照式と阪上循環定数を結ぶ補項式・特殊ブリッジを追加した。全エントリは `仮説` / `HYPOTHESIS_BRIDGE` / `NOT_VERIFIED`。λ=0 で標準式へ戻ることは数値恒等の確認であり、既存物理の反証ではない。
- 2026-12-28: 公開研究室版を v3.000 とし、標準ライブラリのみの HPC シャード実行器と Slurm / PBS / PJM / Apptainer テンプレートを追加した。ローカル検証済みであり、外部 HPC へ配備できる状態である。富岳およびその他の外部スーパーコンピュータでは未実行。仮説・格子出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`。
- 2026-12-28: 公開研究室版 v3.000 の検索向け GitHub Pages 案内として `docs/index.html`、`docs/robots.txt`、`docs/sitemap.xml` を追加した。正規 URL は https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/ 。対話型ホームページ https://circulation-equations.apps.grok.bot は残す。Pages 公開設定は Settings → Pages → Deploy from a branch → `main` → `/docs`。検索用メタデータは引用の手がかりであり、物理的意味・独立再現・査読の証明ではない。
- 2026-12-28: 公開研究室版を v3.100 とし、`symbolic_verification.py` で 9 件の 1L 特殊ブリッジについて SymPy 記号極限、一次 `O(λ)` 展開、次元整合、数値実装との照合を追加した。極限一致は書かれた式の代数的恒等確認（`観測` / `SYMBOLIC_LIMIT_VERIFIED`）であり、ブリッジは `仮説` / `NOT_VERIFIED` のまま。
- 2026-12-28: 公開研究室版を v3.200 とし、PEP 621 の `pyproject.toml` と比喩を排した `MATH_SPEC.md` を追加した。必須ランタイム依存は空のまま、オフライン / HPC の標準ライブラリ互換を維持する。パッケージングと仕様書は再現手順であり、物理的意味・独立再現・査読の証明ではない。
- 2026-12-28: 公開研究室版を v3.300 とし、`falsification_benchmark.py` で CODATA 2022 定数と 9 ブリッジの反証除外帯ベンチマークを追加した。`λ > λ_max` は参照許容差のもとで除外され、`λ < λ_max` はその許容差ではまだ除外されていないだけである。物理的妥当性は `NOT_VERIFIED` のまま。
- 2026-12-28: 公開研究室版を v3.400 とし、`precision_and_interval_audit.py` と純 C99 の `kernels/sakagami_kernel.c` を追加した。50桁任意精度、区間包囲、float64 誤差境界、C 対 Python の数値照合とローカルスループットは `観測` / `NUMERICAL_PRECISION_AUDIT` / `LOCAL_BENCHMARK_ONLY` であり、物理的妥当性は `NOT_VERIFIED` のまま。
- 2026-12-28: 公開研究室版を v3.500 とし、111式カタログ・1Lブリッジ体制・4×11^111 格子境界に対する実質的な pytest 行列を追加した。テスト件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではない。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-28: 公開研究室版を v3.600 とし、`property_scale_harness.py` とカタログ・ブリッジ・格子の dense sweep により、実計算の pytest を 10,000 件超へ拡張した。件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではない。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-28: 公開研究室版を v3.700 とし、`sharded_invariant_scale.py` で 1,111,111 件の不変条件を 112 シャードに分割して検査するエンジンを追加した。pytest の収集件数とシャード検査件数は区別する。件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではない。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-28: 公開研究室版を v3.800 とし、純 C99 のマルチスレッド・シャード不変条件監査カーネルと Python 対 C99 の厳密照合ブリッジを追加した。pytest 収集件数、CI で検証するシャード件数、任意のローカル Xeon ベンチマークは区別する。ローカルベンチマークは毎 PR の CI では実行せず、外部スーパーコンピュータでの実行記録でもない。件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではない。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-29: 公開研究室版を v3.900 とし、シャード監査を将来の 10^20 件実行へ備えるスケーリング手順を追加した。閉形式の rest_gated 計数、カウンタ添字、整数量子化ダイジェスト、SIMD、Merkle、チェックポイント、NOT_EXECUTED の GPU ソース、抜き取り再計算を含む。10^20 件・GPU・外部スーパーコンピュータでは未実行。見積もりは測定スループットからの推論。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-29: この v3.900 の行は、過去の記録をそのまま残すため重複したまま保持しています。
- 2026-12-30: 公開研究室版を v4.000 とし、シャード検証の資源停止と真正不一致を区別し、再開拒否とロック解放を追加した。あわせて 11111 式の層・族・モード階層を構造索引として公開した。記録済みダイジェストと Merkle root は維持する。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-31: 公開研究室版を v4.100 とし、式ブリッジ目録（記号・定義域・SI次元・対応関係・反証可能性）と検索可能な索引を追加した。あわせて iPhone 1.005 の最終観測記録を更新し、後続の試作実行記録を別文書にした。試作の pytest 件数と本リポジトリの pytest 件数は区別する。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2027-01-02: 公開研究室版を v4.101 とし、2027-01-02 の公開監査指摘に合わせて正規 URL、テスト件数、台帳表示、guard ラベル、文書の食い違いを直した。4.100 からの監査修正パッチであり、式ブリッジ目録と検索可能な索引は v4.100 の追加のまま残す。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2027-01-02: 公開研究室版を v4.103 とし、2027-01-01 の変異試験で見つかった判定を回帰テストで固定し、観測記録を GitHub Pages に追加した。公開案内の版表記、引用メタデータ、`llms.txt` の要約も揃えた。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2027-01-02: 公開研究室版を v4.105 とした。`4.102` は公開されていない。README の名称、LibreTexts の Markdown リンク、シャード部分実行の PARTIAL 表示、SIGINT / SIGTERM の中断処理は v4.105 に含める。`--max-shards` の部分実行は要求範囲全体の PASS とは書かない。`--require-complete` は部分実行を終了コード 3 で拒否する。検査失敗は終了コード 1 のまま。直接実行でハンドラ設置後に届いた SIGINT / SIGTERM は `INTERRUPTED` とし、終了コード 130 を返す。`python3 sharded_invariant_scale.py` の起動中に CPython が KeyboardInterrupt を握りつぶした場合は、要求範囲をすべて検査したうえで PASS と終了コード 0 になり得る。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2027-01-02: 公開研究室版を v4.106 とし、eq1–eq11111 の固定入力・期待値・許容差・再計算コマンドを検証バンドルとして公開した。`REPRODUCED` は数値の再現だけを意味し、物理的妥当性は `NOT_VERIFIED` のまま。

---

## 他ブランチの歴史プロジェクト

以下は main の現行コードではなく、別ブランチに残る過去プロジェクトです。リンク先の内容は各ブランチの記録です。

### Smart Warehouse v1.0
- ブランチ: `smart-warehouse-core`
- コード: [smart_warehouse_core.py](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations/blob/smart-warehouse-core/smart_warehouse_core.py)
- 記録日: 2026-08-08

### Smart Warehouse v2.0 Adaptive
- ブランチ: `smart-warehouse-core-v2-adaptive`
- コード: [smart_warehouse_core_v2_adaptive.py](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations/blob/smart-warehouse-core-v2-adaptive/smart_warehouse_core_v2_adaptive.py)
- 記録日: 2026-08-08

### Eco-Circulation v1.0
- ブランチ: `eco-circulation-core`
- コード: [eco_circulation_core.py](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations/blob/eco-circulation-core/eco_circulation_core.py)
- 記録日: 2026-08-08

### Tettyan's Right-Hand Law v1.0
- ブランチ: `tettyan-right-hand-law`
- コード: [tettyan_right_hand_law.py](https://github.com/tetsushisakagami-svg/sakagami-circulation-equations/blob/tettyan-right-hand-law/tettyan_right_hand_law.py)
- 記録日: 2026-08-09

---

## ライセンス

MIT License。本文は [LICENSE](LICENSE) を参照してください。

**最終更新日:** 2026-12-31  
**作者:** 阪上哲史 (Tetsushi Sakagami)

以下は、以前の更新で末尾に重複して残った歴史記録です。削除せず保持します。

- 2026-12-28: 公開研究室版を v3.500 とし、111式カタログ・1Lブリッジ体制・4×11^111 格子境界に対する実質的な pytest 行列を追加した。テスト件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではない。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-28: 公開研究室版を v3.600 とし、`property_scale_harness.py` とカタログ・ブリッジ・格子の dense sweep により、実計算の pytest を 10,000 件超へ拡張した。件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではない。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-28: 公開研究室版を v3.700 とし、`sharded_invariant_scale.py` で 1,111,111 件の不変条件を 112 シャードに分割して検査するエンジンを追加した。pytest の収集件数とシャード検査件数は区別する。件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではない。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-28: 公開研究室版を v3.800 とし、純 C99 のマルチスレッド・シャード不変条件監査カーネルと Python 対 C99 の厳密照合ブリッジを追加した。pytest 収集件数、CI で検証するシャード件数、任意のローカル Xeon ベンチマークは区別する。ローカルベンチマークは毎 PR の CI では実行せず、外部スーパーコンピュータでの実行記録でもない。件数は回帰確認用であり、物理的妥当性・独立再現・査読の指標ではない。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-29: 公開研究室版を v3.900 とし、シャード監査を将来の 10^20 件実行へ備えるスケーリング手順を追加した。閉形式の rest_gated 計数、カウンタ添字、整数量子化ダイジェスト、SIMD、Merkle、チェックポイント、NOT_EXECUTED の GPU ソース、抜き取り再計算を含む。10^20 件・GPU・外部スーパーコンピュータでは未実行。見積もりは測定スループットからの推論。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。
- 2026-12-30: 公開研究室版を v4.000 とし、シャード検証の資源停止と真正不一致を区別し、再開拒否とロック解放を追加した。あわせて 11111 式の層・族・モード階層を構造索引として公開した。記録済みダイジェストと Merkle root は維持する。仮説出力は `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` のまま。

