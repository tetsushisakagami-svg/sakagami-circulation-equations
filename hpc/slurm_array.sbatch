#!/bin/bash
#SBATCH --job-name=sakagami-hpc-v3000
#SBATCH --array=0-3
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=00:30:00
#SBATCH --output=hpc-shard-%A_%a.out
#SBATCH --error=hpc-shard-%A_%a.err
#
# Local template for a Slurm job array. This script is ready for external
# HPC deployment. It is not a record that the job has already run on any
# external supercomputer.
#
# Submit from the repository root:
#   mkdir -p hpc-shards
#   sbatch hpc/slurm_array.sbatch
# After the array finishes, merge:
#   python3 hpc_supercomputer_bridge.py --merge-shards hpc-shards --json

set -euo pipefail

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1

REPO_ROOT="${SLURM_SUBMIT_DIR:-$(pwd)}"
cd "${REPO_ROOT}"
mkdir -p hpc-shards

SHARD_ID="${SLURM_ARRAY_TASK_ID}"
NUM_SHARDS="${SLURM_ARRAY_TASK_COUNT:-4}"
if [[ -n "${SLURM_ARRAY_TASK_MIN:-}" ]]; then
  SHARD_ID=$((SLURM_ARRAY_TASK_ID - SLURM_ARRAY_TASK_MIN))
fi

python3 hpc_supercomputer_bridge.py \
  --mode all \
  --shard-id "${SHARD_ID}" \
  --num-shards "${NUM_SHARDS}" \
  --seed 11111 \
  --samples-per-shard 8 \
  --workers 1 \
  --output "hpc-shards/shard_$(printf '%04d' "${SHARD_ID}").json" \
  --json >/dev/null

# Deterministic merge is intended as a follow-up step after every array
# task has written its shard JSON. Do not treat a local merge as proof of
# physical validity or as evidence of Fugaku execution.
if [[ "${SHARD_ID}" -eq 0 && "${HPC_MERGE_AFTER_SHARD:-0}" == "1" ]]; then
  python3 hpc_supercomputer_bridge.py --merge-shards hpc-shards --json \
    > hpc-shards/merged_manifest.json
fi
