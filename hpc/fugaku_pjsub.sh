#!/bin/bash
#PJM -L rscgrp=small
#PJM -L node=1
#PJM -L elapse=00:30:00
#PJM -L jobenv=linux
#PJM --mpi proc=1
#PJM -g <GROUP>
#PJM -x PJM_LLIO_GFSCACHE=/vol000N
#PJM -S
#PJM --bulk --sparam 0-3
#
# TEMPLATE ONLY. This Fujitsu PJM / Fugaku bulk-job script has not yet
# been executed on Fugaku. It is a deployment template for an air-gapped
# compute node. Local verification of the sharded runner is not a Fugaku
# execution record, a physical-validity claim, or a peer-reviewed result.
#
# Replace <GROUP> and the LLIO cache volume before any real submission.
# After every bulk subjob writes its shard JSON, merge on a login node:
#   python3 hpc_supercomputer_bridge.py --merge-shards hpc-shards --json

set -euo pipefail

export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1

REPO_ROOT="${PJM_O_WORKDIR:-$(pwd)}"
cd "${REPO_ROOT}"
mkdir -p hpc-shards

SHARD_ID="${PJM_SUBJOBID:-0}"
NUM_SHARDS="${PJM_BULKNUM:-4}"

python3 hpc_supercomputer_bridge.py \
  --mode all \
  --shard-id "${SHARD_ID}" \
  --num-shards "${NUM_SHARDS}" \
  --seed 11111 \
  --samples-per-shard 8 \
  --workers 1 \
  --output "hpc-shards/shard_$(printf '%04d' "${SHARD_ID}").json" \
  --json >/dev/null
