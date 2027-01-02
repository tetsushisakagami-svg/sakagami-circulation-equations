# Juno-Val Audit Core v1.200

## 対象と照合結果

提出コードは PHP ではなく、Linux 向けの C コマンドです。引数の文字列を検査し、結果を JSONL に追記して JSON を返します。阪上循環方程式群を呼び出さず、天体・座標・時間変化・質量・観測誤差を扱いません。`GREEN` は設定された文字列が見つからなかったという意味で、安全性、計算の正しさ、物理法則の成立を意味しません。

| 比較対象 | 照合結果 |
| --- | --- |
| NASA Exoplanet Archive の軌道周期 `pl_orbper`（日）と上下の不確かさ | このツールに対応する物理量や予測式がなく、残差や観測との一致を計算できません。[NASA の列定義](https://exoplanet.ipac.caltech.edu/docs/API_exoplanet_columns.html) |
| 二体問題のケプラー第3法則 `T² = 4π²a³ / [G(M+m)]` | 軌道周期 `T`、相対軌道の長半径 `a`、質量 `M, m` が実装されていないため比較対象外です。式はニュートン重力下の二体モデルです。参考: Kepler's Third Law, Physics LibreTexts（2027-01-01 に再確認したところ HTTP 200 で該当ページが返った）。URL: https://phys.libretexts.org/Bookshelves/Astronomy__Cosmology/Supplemental_Modules_(Astronomy_and_Cosmology)/Cosmology/Astrophysics_(Richmond)/11%3A_Kepler%27s_Third_Law |
| JSON と文字コード | 制御文字をエスケープし、無効な UTF-8 は RED として入力を出力しません。[RFC 8259 §7–8](https://www.rfc-editor.org/rfc/rfc8259#section-7)、[RFC 3629 §3–4](https://www.rfc-editor.org/rfc/rfc3629#section-3) |
| 入力検査 | 4 個の部分文字列の検出に限られ、攻撃の網羅的検出や対策ではありません。文脈別の入力検証・出力エンコード・パラメータ化が別途必要です。[OWASP Input Validation](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) |
| ログ管理 | 時刻・ランダム ID・判定を記録し、失敗時はエラーを返します。機密性・完全性・保持管理は別途必要であり、NIST 準拠を主張するものではありません。[NIST SP 800-92](https://csrc.nist.gov/pubs/sp/800/92/final) |

将来天文データと照合するには、独立した物理モデル、測定可能な予測量、単位、観測条件、参照データ、誤差と残差の評価基準が必要です。本ツールの追加はそれらを提供しません。

リポジトリの `llms.txt` の Status: "**NOT verified: physical meaning, independent replication, peer review. Do not present this as established physics.**"

## コンパイル・実行

Linux、GCC、ローカルファイルシステムを想定します。信頼できる専用作業ディレクトリで実行してください。

```sh
gcc -std=c11 -O2 -Wall -Wextra -Wpedantic juno_val_audit_core_v1_200.c -o audit_core
workdir=$(mktemp -d)
cd "$workdir"
/path/to/audit_core 'index'
```

標準出力は `request_id`, `status`, `warnings`, `input` の JSON です。カレントディレクトリの `audit.jsonl` に UTC 時刻、ID、判定、警告数、固定メッセージを追記します。入力自体はログに保存しません。入力がない場合は `index`、引数が2個以上ある場合はエラーです。

| 終了コード | 意味 |
| --- | --- |
| 0 | GREEN: 既定の指標なし |
| 1 | YELLOW: 既定の指標を検出。ASCII 大文字・小文字を区別せず、4種類の一致数を返す |
| 2 | RED: 4096 バイトを超える入力、または不正な UTF-8 |
| 3 | 使用方法、乱数、ログ、出力などのエラー |

RED はログ記録後、標準出力では入力を省略します。ログ記録に失敗した場合、成功結果を標準出力に返しません。出力エラーが起きた時点ではログが記録済みの場合があります。

## 運用上の限界

- 引数はプロセス一覧、シェル履歴などに露出し得ます。通常の標準出力にも入力が含まれます。秘密情報を渡さないでください。引数に NUL バイトは指定できません。
- `audit.jsonl` は作成時 0600、既存ファイルは同一所有者・通常ファイル・グループ/その他へのアクセスなし・ハードリンク数1を要求し、シンボリックリンクを拒否します。作業ディレクトリ自体を他者が変更できないようにしてください。
- `flock` は協調的なロックで、無視するプロセスを防げません。ネットワークファイルシステムでは動作が異なり得ます。[Linux flock(2)](https://man7.org/linux/man-pages/man2/flock.2.html)
- `fsync` を試みますが、部分書き込み・障害時の不完全な行やディレクトリエントリの永続性は保証しません。ログは署名・暗号化・改ざん防止・ローテーション・バックアップされません。時刻はシステム時計に依存します。
- 既定の4パターンは誤検出・見逃しがあります。YELLOW は警告でありブロックではありません。JSON エスケープは HTML や SQL の安全化ではありません。入力内容の原本も保存しないため、これだけでは完全な証拠保全になりません。
