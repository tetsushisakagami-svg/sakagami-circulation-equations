# HPC / Supercomputer templates — Verification Laboratory v4.101

日本語と英語の運用ガイドです。  
Bilingual operations guide for the offline sharded runner.

## 位置づけ / Status

- 実装: `hpc_supercomputer_bridge.py`（Python 3.10+ 標準ライブラリのみ）
- 対象: 1L地球圏特殊ブリッジの決定論的シャード走査、および `4 × 11^111` 仮説格子の遅延 BigInt サンプリング
- HPC テンプレートとシャード実行器は **ローカルで検証済み** であり、外部 HPC へ配備できる状態です
- **富岳およびその他の外部スーパーコンピュータでは、まだ実行していません**
- 仮説・ブリッジ・格子の出力はすべて `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT` です
- 観測・推論・仮説・比喩（詩型）を区別します
- 有限の数値検査は、数学的証明・物理的妥当性・独立再現・査読ではありません

- Implementation: `hpc_supercomputer_bridge.py` (Python 3.10+ standard library only)
- Scope: deterministic shards of the 1L special-bridge sweep and lazy BigInt samples of the `4 × 11^111` hypothesis lattice
- HPC templates and sharded runners are **verified locally** and ready for external HPC deployment
- **This code has not been executed on Fugaku or any other external supercomputer**
- Every hypothesis / bridge / lattice output remains `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`
- Distinguish 観測・推論・仮説・比喩（詩型）
- Finite numerical checks are not mathematical proofs, physical validity, independent replication, or peer review

過去記録 `0.81649658` は `RESOLVED_INPUT_ERROR` として残します。  
`c_bias = 1/(6*sqrt(3))` は第8式を 1 にするための正規化であり、幾何学的由来は未確認です。

The historical value `0.81649658` remains `RESOLVED_INPUT_ERROR`.  
`c_bias = 1/(6*sqrt(3))` is a normalization chosen so that eq8 = 1; its geometric origin is unconfirmed.

## オフライン実行 / Offline usage

計算ノードはネットワーク不要です。第三者パッケージも必須ではありません。任意の `mpi4py` があれば検出し、なければ環境変数とローカル実行へ戻ります。

Compute nodes need no network. No third-party package is mandatory. Optional `mpi4py` is detected when present and otherwise ignored.

```bash
export OMP_NUM_THREADS=1
python3 hpc_supercomputer_bridge.py --verify --json
python3 hpc_supercomputer_bridge.py --mode all --shard-id 0 --num-shards 4 --json
python3 hpc_supercomputer_bridge.py --mode lattice-sample --seed 11111 --samples-per-shard 8 --json
```

`OMP_NUM_THREADS=1` を推奨します。シャード間の決定論を保つため、BLAS / OpenMP の過剰並列を避けてください。

Set `OMP_NUM_THREADS=1`. Avoid extra BLAS / OpenMP parallelism so shard results stay deterministic.

## 決定論とシャード結合 / Determinism and shard merging

各シャード JSON は、タイミング欄を除く正準 JSON の SHA-256 を持ちます。同じ seed / shard-id / num-shards なら、ブリッジ結果と格子サンプルは再現します。

Each shard JSON carries a SHA-256 of canonical content with timing fields excluded. The same seed / shard-id / num-shards reproduces bridge results and lattice samples.

```bash
mkdir -p hpc-shards
for shard in 0 1 2 3; do
  python3 hpc_supercomputer_bridge.py \
    --mode all --shard-id "${shard}" --num-shards 4 \
    --output "hpc-shards/shard_$(printf '%04d' "${shard}").json" --json >/dev/null
done
python3 hpc_supercomputer_bridge.py --merge-shards hpc-shards --json
```

結合器は `0..num_shards-1` の欠落・重複・改ざん・ダイジェスト不一致を拒否します。結合ダイジェストはチェックサムであり、署名や独立再現の証明ではありません。

The reducer rejects missing, duplicate, tampered, or digest-mismatched shards. The combined digest is a checksum, not a signature or a proof of independent replication.

## スケジューラ / Schedulers

| ファイル | 用途 |
|:---|:---|
| `hpc/slurm_array.sbatch` | Slurm ジョブ配列と結合手順 |
| `hpc/pbs_array.pbs` | PBS Pro / Torque 配列ジョブ |
| `hpc/fugaku_pjsub.sh` | Fujitsu PJM / 富岳バルクジョブのテンプレート。富岳では未実行 |
| `hpc/apptainer.def` | オフライン可能な Apptainer / Singularity 定義 |

自動検出する環境変数:

- Slurm: `SLURM_ARRAY_TASK_ID` / `SLURM_ARRAY_TASK_COUNT`, `SLURM_PROCID` / `SLURM_NTASKS`
- PBS: `PBS_ARRAY_INDEX` / `PBS_ARRAY_SIZE`
- Fujitsu PJM / MPI: `PJM_SUBJOBID` / `PJM_BULKNUM`, `OMPI_COMM_WORLD_RANK` / `OMPI_COMM_WORLD_SIZE`, `PMIX_RANK` / `PMIX_SIZE`, `PMI_RANK` / `PMI_SIZE`
- ローカル: `--workers` による `multiprocessing`

## 認識上のガードレール / Epistemic guardrails

- `11**111` および `4 * 11**111` は遅延 BigInt 添字でのみ扱い、全列挙しません
- `λ = 0` で標準 1L 式へ戻ることは数値恒等の確認であり、既存物理の反証ではありません
- `λ > 0` の境界ガードは有限評価のための数値処理です
- ALL_GREEN / 111% を合格の実測として用いません
- テンプレートを投入できることと、外部スパコンで実行済みであることは別です
