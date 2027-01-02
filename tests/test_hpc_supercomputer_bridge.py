import json
import subprocess
import sys
from pathlib import Path

import pytest

from hpc_supercomputer_bridge import (
    DEFAULT_SEED,
    FUGAKU_EXECUTED,
    HPC_EXECUTION_STATUS,
    HPC_TEMPLATE_FILES,
    LABORATORY_VERSION,
    LAMBDA_GRID,
    LATTICE_4X_CARDINALITY,
    LATTICE_4X_CARDINALITY_STR,
    MATHEMATICAL_PROOF_STATUS,
    PACKAGE_VERSION,
    content_digest,
    detect_runtime,
    merge_shards,
    run_shard,
    sample_lattice_4x_entry,
    verify_digest,
    verify_local,
)
from earth_1l_special_bridge import BRIDGE_IDS, standard_1l_limit_verified


ROOT = Path(__file__).resolve().parents[1]


def _clear_scheduler_env(monkeypatch):
    for key in (
        "SLURM_ARRAY_TASK_ID",
        "SLURM_ARRAY_TASK_COUNT",
        "SLURM_ARRAY_TASK_MIN",
        "SLURM_PROCID",
        "SLURM_NTASKS",
        "PBS_ARRAY_INDEX",
        "PBS_ARRAYID",
        "PBS_ARRAY_SIZE",
        "PBS_ARRAY_NUM",
        "PJM_SUBJOBID",
        "PJM_BULKNUM",
        "OMPI_COMM_WORLD_RANK",
        "OMPI_COMM_WORLD_SIZE",
        "PMIX_RANK",
        "PMIX_SIZE",
        "PMI_RANK",
        "PMI_SIZE",
    ):
        monkeypatch.delenv(key, raising=False)


def test_scheduler_auto_detection_slurm_pbs_pjm_and_fallback(monkeypatch):
    _clear_scheduler_env(monkeypatch)
    local = detect_runtime()
    assert local["shard_source"] == "local-default"
    assert local["shard_id"] == 0
    assert local["num_shards"] == 1
    assert local["offline_compatible"] is True
    assert local["fugaku_executed"] is False

    monkeypatch.setenv("SLURM_ARRAY_TASK_ID", "2")
    monkeypatch.setenv("SLURM_ARRAY_TASK_COUNT", "4")
    monkeypatch.setenv("SLURM_ARRAY_TASK_MIN", "0")
    slurm = detect_runtime()
    assert slurm["shard_source"] == "slurm-array"
    assert slurm["shard_id"] == 2
    assert slurm["num_shards"] == 4
    _clear_scheduler_env(monkeypatch)

    monkeypatch.setenv("PBS_ARRAY_INDEX", "3")
    monkeypatch.setenv("PBS_ARRAY_SIZE", "4")
    pbs = detect_runtime()
    assert pbs["shard_source"] == "pbs-array"
    assert pbs["shard_id"] == 3
    assert pbs["num_shards"] == 4
    _clear_scheduler_env(monkeypatch)

    monkeypatch.setenv("PJM_SUBJOBID", "1")
    monkeypatch.setenv("PJM_BULKNUM", "4")
    monkeypatch.setenv("OMPI_COMM_WORLD_RANK", "1")
    monkeypatch.setenv("OMPI_COMM_WORLD_SIZE", "4")
    pjm = detect_runtime()
    assert pjm["shard_source"] == "pjm-bulk"
    assert pjm["shard_id"] == 1
    assert pjm["num_shards"] == 4
    assert "fujitsu_pjm_or_mpi" in pjm["backends"]


def test_cli_shard_overrides_scheduler(monkeypatch):
    monkeypatch.setenv("SLURM_ARRAY_TASK_ID", "3")
    monkeypatch.setenv("SLURM_ARRAY_TASK_COUNT", "8")
    runtime = detect_runtime(shard_id=1, num_shards=4)
    assert runtime["shard_source"] == "cli"
    assert runtime["shard_id"] == 1
    assert runtime["num_shards"] == 4


def test_deterministic_reproducibility_and_digest():
    first = run_shard(mode="all", shard_id=0, num_shards=4, seed=DEFAULT_SEED, samples_per_shard=4)
    second = run_shard(mode="all", shard_id=0, num_shards=4, seed=DEFAULT_SEED, samples_per_shard=4)
    assert first["bridge_sweep"]["results"] == second["bridge_sweep"]["results"]
    assert first["lattice_sample"]["samples"] == second["lattice_sample"]["samples"]
    assert verify_digest(first) is True
    assert first["content_sha256"] == content_digest(first)
    assert first["environment"]["offline_compatible"] is True
    assert first["environment"]["network_access"] is False
    assert first["fugaku_executed"] is False
    assert first["hpc_execution_status"] == HPC_EXECUTION_STATUS
    dumped = json.dumps(first, ensure_ascii=False)
    assert "ALL_GREEN" not in dumped
    assert "111%" not in dumped
    assert first["epistemic_label"] == "仮説"
    assert first["physical_validity"] == "NOT_VERIFIED"
    assert first["mathematical_proof_status"] == MATHEMATICAL_PROOF_STATUS
    assert LABORATORY_VERSION == "4.104"
    assert PACKAGE_VERSION == "3.000"
    assert FUGAKU_EXECUTED is False


def test_lambda_zero_recovery_and_positive_guards():
    assert 0.0 in LAMBDA_GRID
    assert any(value > 0.0 for value in LAMBDA_GRID)
    payload = run_shard(mode="bridge-sweep", shard_id=0, num_shards=1, samples_per_shard=1)
    rows = payload["bridge_sweep"]["results"]
    assert payload["all_checks_passed"] is True
    for bridge_id in BRIDGE_IDS:
        assert standard_1l_limit_verified(bridge_id) is True
        zero_rows = [
            row
            for row in rows
            if row["bridge_id"] == bridge_id
            and row["lambda_coupling"] == 0.0
            and row["guarded_boundary"] is False
        ]
        assert zero_rows
        assert zero_rows[0]["checks"]["lambda0_matches_standard"] is True
        guard_rows = [
            row
            for row in rows
            if row["bridge_id"] == bridge_id and row["guarded_boundary"] is True
        ]
        assert guard_rows
        assert all(row["passed"] and row["bridged_value"] is not None for row in guard_rows)
        assert all(row["epistemic_label"] == "仮説" for row in guard_rows)


def test_lazy_bigint_lattice_sampling_labels():
    assert LATTICE_4X_CARDINALITY == 4 * (11 ** 111)
    assert LATTICE_4X_CARDINALITY_STR == str(LATTICE_4X_CARDINALITY)
    assert len(LATTICE_4X_CARDINALITY_STR) == 117
    sample = sample_lattice_4x_entry(DEFAULT_SEED, 0, 0)
    again = sample_lattice_4x_entry(DEFAULT_SEED, 0, 0)
    assert sample == again
    assert 0 <= sample["global_index"] < LATTICE_4X_CARDINALITY
    assert sample["mode_index"] == sample["global_index"] // 4
    assert sample["base_class_idx"] == sample["global_index"] % 4
    assert len(sample["base11_id"]) == 111
    assert sample["epistemic_label"] == "仮説"
    assert sample["physical_validity"] == "NOT_VERIFIED"
    assert sample["mathematical_proof_status"] == "UNPROVEN_THOUGHT_EXPERIMENT"
    assert sample["taxonomy_role"] == "SYMBOLIC_LATTICE_HYPOTHESIS_NAMING"
    assert sample["materialization_mode"] == "LAZY_SYMBOLIC_BIGINT_BIJECTION"
    assert sample["exhaustive_materialization"] is False
    payload = run_shard(mode="lattice-sample", shard_id=1, num_shards=4, samples_per_shard=5)
    assert payload["lattice_sample"]["sample_count"] == 5
    assert payload["lattice_sample"]["exhaustive_materialization"] is False
    for row in payload["lattice_sample"]["samples"]:
        assert row["epistemic_label"] == "仮説"
        assert row["physical_validity"] == "NOT_VERIFIED"


def test_multi_shard_sweep_merge_and_sha256(tmp_path):
    shard_dir = tmp_path / "shards"
    shard_dir.mkdir()
    for shard_id in range(4):
        payload = run_shard(
            mode="all",
            shard_id=shard_id,
            num_shards=4,
            seed=DEFAULT_SEED,
            samples_per_shard=3,
        )
        path = shard_dir / f"shard_{shard_id:04d}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        loaded = json.loads(path.read_text(encoding="utf-8"))
        assert verify_digest(loaded) is True
    merged = merge_shards(shard_dir)
    assert merged["coverage_complete"] is True
    assert merged["shard_ids"] == [0, 1, 2, 3]
    assert merged["all_checks_passed"] is True
    assert verify_digest(merged) is True
    assert len(merged["combined_sha256"]) == 64
    replay = merge_shards(shard_dir)
    assert replay["combined_sha256"] == merged["combined_sha256"]
    assert replay["shard_digests"] == merged["shard_digests"]


def test_missing_and_tampered_shards_are_rejected(tmp_path):
    shard_dir = tmp_path / "shards"
    shard_dir.mkdir()
    payloads = []
    for shard_id in range(3):
        payload = run_shard(mode="lattice-sample", shard_id=shard_id, num_shards=3, samples_per_shard=2)
        payloads.append(payload)
        (shard_dir / f"shard_{shard_id:04d}.json").write_text(
            json.dumps(payload, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    (shard_dir / "shard_0002.json").unlink()
    with pytest.raises(ValueError, match="incomplete shard coverage"):
        merge_shards(shard_dir)

    (shard_dir / "shard_0002.json").write_text(
        json.dumps(payloads[2], ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    tampered = dict(payloads[0])
    tampered["passed_checks"] = int(tampered["passed_checks"]) + 7
    (shard_dir / "shard_0000.json").write_text(json.dumps(tampered) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        merge_shards(shard_dir)

    (shard_dir / "shard_0000.json").write_text(
        json.dumps(payloads[0], ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (shard_dir / "shard_dup.json").write_text(
        json.dumps(payloads[1], ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate shard_id"):
        merge_shards(shard_dir)


def test_hpc_templates_are_present_and_non_empty():
    for relative in HPC_TEMPLATE_FILES:
        path = ROOT / relative
        assert path.is_file(), relative
        text = path.read_text(encoding="utf-8")
        assert text.strip(), relative
        if "ALL_GREEN" in text or "111%" in text:
            assert "用いません" in text or "not live measurements" in text
    fugaku = (ROOT / "hpc/fugaku_pjsub.sh").read_text(encoding="utf-8")
    assert "has not yet" in fugaku and "executed on Fugaku" in fugaku
    readme = (ROOT / "hpc/README.md").read_text(encoding="utf-8")
    assert "OMP_NUM_THREADS=1" in readme
    assert "NOT_VERIFIED" in readme
    assert "仮説" in readme
    slurm = (ROOT / "hpc/slurm_array.sbatch").read_text(encoding="utf-8")
    assert "--merge-shards" in slurm
    apptainer = (ROOT / "hpc/apptainer.def").read_text(encoding="utf-8")
    assert "hpc_supercomputer_bridge.py" in apptainer


def test_cli_verify_json_and_merge(tmp_path):
    verify = subprocess.run(
        [sys.executable, str(ROOT / "hpc_supercomputer_bridge.py"), "--verify", "--json"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert verify.returncode == 0, verify.stderr
    report = json.loads(verify.stdout)
    assert report["all_checks_passed"] is True
    assert report["passed_checks"] == report["total_checks"]
    assert report["physical_validity"] == "NOT_VERIFIED"
    assert report["fugaku_executed"] is False
    assert report["laboratory_version"] == "4.104"
    assert "ALL_GREEN" not in verify.stdout
    assert "111%" not in verify.stdout

    shard_dir = tmp_path / "cli-shards"
    shard_dir.mkdir()
    for shard_id in range(2):
        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "hpc_supercomputer_bridge.py"),
                "--mode",
                "bridge-sweep",
                "--shard-id",
                str(shard_id),
                "--num-shards",
                "2",
                "--output",
                str(shard_dir / f"shard_{shard_id:04d}.json"),
                "--json",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        assert completed.returncode == 0, completed.stderr
    merged = subprocess.run(
        [
            sys.executable,
            str(ROOT / "hpc_supercomputer_bridge.py"),
            "--merge-shards",
            str(shard_dir),
            "--json",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert merged.returncode == 0, merged.stderr
    payload = json.loads(merged.stdout)
    assert payload["coverage_complete"] is True
    assert payload["num_shards"] == 2


def test_verify_local_report_is_measured():
    report = verify_local()
    assert report["all_checks_passed"] is True
    assert report["passed_checks"] == report["total_checks"]
    assert report["total_checks"] >= 20
    names = {item["name"] for item in report["checks"]}
    assert "tamper_detection" in names
    assert "lambda0_recovery_all_bridges" in names
    assert "scheduler_detect_slurm" in names
    assert "lattice_sample_lazy_bigint" in names
