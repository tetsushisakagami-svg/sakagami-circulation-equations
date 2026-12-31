# C99 sharded audit bridge — Verification Laboratory v4.100

`kernels/sharded_invariant_kernel.c` is a standalone pure-C99, POSIX-threads implementation of the same per-case invariants as `sharded_invariant_scale.py`. `c99_sharded_audit_bridge.py` (`PACKAGE_VERSION = "4.100"`) compiles that kernel into a temporary directory and cross-checks Python and C99 results.

## Counts that must stay distinct

1. **Pytest collected test items**: the number reported by `pytest -q`.
2. **CI-verified sharded cases**: `1,111,111` Python cases plus an exact C99 cross-check, and an `11,111,111`-case C99 CI scale audit (`1,112` shards).
3. **Optional local 8-core Intel Xeon reference benchmark**: `4,444,444,444` cases / `444,445` shards in `103.560s`, about `42.9M` cases/s, peak RSS `28.98 MB`, `batch_digest=483729f41999ade04d4d97655a67926a751fdaf298c0eccf2fca69a75c45a857`.

The local benchmark is a single-run observation. It is not executed on every CI pull request and is not a record of execution on Fugaku or any external supercomputer.

These figures are not interchangeable. None of them is a physical-validity metric.

## Compile and run

```bash
gcc -O3 -Wall -Wextra -Werror -std=c99 -ffp-contract=off -pthread kernels/sharded_invariant_kernel.c -lm
python3 c99_sharded_audit_bridge.py --verify --json
sakagami-c99-sharded-audit --verify --json
pytest -q tests/test_c99_sharded_audit_bridge.py
```

Compiled binaries are written to a temporary path and are not committed.

## Epistemic limits

Results are regression coverage. They are not a proof of physical validity, independent replication, peer review, a proof of the Riemann hypothesis, or a record of execution on Fugaku or any external supercomputer.

Hypothesis outputs remain `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`.

`c_bias = 1/(6*sqrt(3))` is a normalization chosen so that eq8 = 1; its geometric origin is unconfirmed. Past record `0.81649658 = sqrt(2/3)` is kept as `RESOLVED_INPUT_ERROR`.

Do not enumerate `11**111` or `4 * 11**111`.
