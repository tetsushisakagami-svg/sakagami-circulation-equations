# Sharded invariant scale — Verification Laboratory v4.106

`sharded_invariant_scale.py` (`PACKAGE_VERSION = "4.106"`) is a standard-library engine that verifies deterministic numerical and governance invariants across a large case space without holding every case in RAM.

## Counts that must stay distinct

- **Pytest collected test items**: the number reported by `pytest -q`. Laboratory v3.700 parametrizes one collected item per shard in `tests/test_sharded_invariant_scale.py`, plus ordinary unit and adversarial tests.
- **Sharded verified invariant cases**: `1,111,111` cases across `112` shards (`111` shards of `10,000` plus one shard of `1,111`).

These two figures are not interchangeable. Neither figure is a physical-validity metric.

## What each case checks

Each streamed case `(case_id, alpha, dim, fatigue, label, peg)` is accepted only when:

- `label` is one of `観測`, `推論`, `仮説`, `比喩`
- `dim > 0`
- `alpha` is finite and `0 < alpha < 10`
- `fatigue` is finite and `0 <= fatigue <= 1`
- the peg delta is finite and satisfies the expected sign/bound
- the symmetric kernel obeys `|S(i, j) - S(j, i)| <= 1e-15`
- a damped circulation recurrence stays finite and inside a strict absolute bound
- `fatigue >= 0.8` is recorded as `REST_GUARD_ACTIVE`; otherwise `NORMAL`

## Epistemic limits

Results are regression coverage. They are not a proof of physical validity, independent replication, peer review, a proof of the Riemann hypothesis, or a record of execution on Fugaku or any external supercomputer.

Hypothesis outputs remain `仮説` / `NOT_VERIFIED` / `UNPROVEN_THOUGHT_EXPERIMENT`.

`c_bias = 1/(6*sqrt(3))` is a normalization chosen so that eq8 = 1; its geometric origin is unconfirmed. Past record `0.81649658 = sqrt(2/3)` is kept as `RESOLVED_INPUT_ERROR`.

Do not enumerate `11**111` or `4 * 11**111`.

## Run

Laboratory v3.800 adds a C99 reimplementation and Python-vs-C99 digest cross-check. See [c99_sharded_audit_bridge.md](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/c99_sharded_audit_bridge.md). Laboratory v3.900 adds the scaling recipe in [scaling_recipe.md](https://tetsushisakagami-svg.github.io/sakagami-circulation-equations/scaling_recipe.md). Laboratory v4.000 records a pre-run prediction, average cases per second, and resource-guard observations. Pytest collected items, CI-verified sharded cases, and the optional local Xeon benchmark remain distinct metrics.

A run limited with `--max-shards` reports `status=PARTIAL` and `shards_done/shards_total`. That partial result is not a PASS for the whole requested range, and `all_checks_passed` stays false. `checks_passed_in_completed_shards` records whether the finished shards passed. The default exit code stays 0 when the selected shards pass. `--require-complete` rejects a partial run with exit code 3 and prints a rejection line to stderr. A check failure still exits 1. SIGINT or SIGTERM stops the run with `status=INTERRUPTED`, `partial=true`, `all_checks_passed=false`, the cases actually checked, and exit code 130. `cases_aborted` counts only the cases not yet checked in the unfinished shard: shard size minus the cases already verified inside it. An interrupt during post-shard accounting still emits that INTERRUPTED JSON report. The C99 audit does not start the scale kernel after an interrupted Python phase.

The primary run command is direct execution, `./sharded_invariant_scale.py --verify --json`. Direct execution starts a `/bin/sh` supervisor before Python. The supervisor records SIGINT and SIGTERM and does not forward a PASS report if it saw the interrupt. `python3 sharded_invariant_scale.py`, `python3 -B`, and the console script start Python before that supervisor. CPython can swallow a KeyboardInterrupt raised during that startup and continue. The swallowed signal leaves no flag and no pending signal, so the supervisor cannot see it. In that residual window the run can exit 0 with a PASS report. The PASS reports observed in that window had checked the full requested range. In one local `python3` sample, 2 of 240 trials in the 0.005–0.020 s window exited 0 with PASS. Direct execution of the same window did not report PASS in that sample. A signal before the handlers are installed may omit the INTERRUPTED JSON report. On the `python3` route, a very early stop can print a CPython traceback before the supervisor starts. Under `dash`, a forwarded SIGTERM can also print a `Terminated` line. The interrupted JSON includes `shards_done`, `shards_total`, `cases_checked`, and `cases_aborted`. The temporary report file is removed after the message is written, including when `TMPDIR` is set. An interrupt without `--json` writes an INTERRUPTED line to stdout and does not write `status=PASS`.

| Exit code | Meaning |
| --- | --- |
| 0 | PASS for the requested range, or PARTIAL when `--require-complete` is not set and the completed shards passed |
| 1 | Check failure or error |
| 2 | argparse usage error |
| 3 | `--require-complete` rejected a PARTIAL run |
| 130 | Interrupted by SIGINT or SIGTERM after handlers are installed |
| -2 | SIGINT ended the process before handlers were installed |
| -15 | SIGTERM ended the process before handlers were installed |

```bash
./sharded_invariant_scale.py --verify --json
sakagami-sharded-invariants --verify --json
python3 c99_sharded_audit_bridge.py --verify --json
pytest -q tests/test_sharded_invariant_scale.py
```
