import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest


pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux audit core")
SOURCE = Path(__file__).resolve().parents[1] / "juno_val_audit_core_v1_200.c"


@pytest.fixture(scope="module")
def audit_binary(tmp_path_factory):
    binary = tmp_path_factory.mktemp("juno-audit") / "audit_core"
    subprocess.run(
        ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic",
         "-Werror", str(SOURCE), "-o", str(binary)],
        check=True,
    )
    return binary


def run_audit(binary, cwd, *arguments):
    return subprocess.run(
        [os.fsencode(binary), *arguments], cwd=cwd,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10,
    )


def read_log(directory):
    return [json.loads(line) for line in (directory / "audit.jsonl").read_text(
        encoding="utf-8"
    ).splitlines()]


def test_green_yellow_and_json_roundtrip(audit_binary, tmp_path):
    text = '観測 "🌌"\n\\'
    clean = run_audit(audit_binary, tmp_path, text.encode("utf-8"))
    assert clean.returncode == 0
    result = json.loads(clean.stdout)
    assert result["status"] == "GREEN"
    assert result["input"] == text
    assert re.fullmatch(r"[0-9a-f]{32}", result["request_id"])
    yellow = run_audit(audit_binary, tmp_path, b"<SCRIPT> EVAL( union select")
    assert yellow.returncode == 1
    assert json.loads(yellow.stdout)["warnings"] == 3
    records = read_log(tmp_path)
    assert [r["status"] for r in records] == ["GREEN", "YELLOW"]
    assert records[0]["request_id"] == result["request_id"]
    assert text not in (tmp_path / "audit.jsonl").read_text()
    assert (tmp_path / "audit.jsonl").stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("data", [b"\xff", b"\xc0\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80", b"\xe3\x81"])
def test_invalid_utf8_is_logged_and_not_echoed(audit_binary, tmp_path, data):
    proc = run_audit(audit_binary, tmp_path, data)
    assert proc.returncode == 2
    assert json.loads(proc.stdout)["input"] == "[input omitted]"
    assert read_log(tmp_path)[0]["message"] == "Input is not valid UTF-8"


def test_size_boundary(audit_binary, tmp_path):
    assert run_audit(audit_binary, tmp_path, b"a" * 4096).returncode == 0
    controls = run_audit(audit_binary, tmp_path, b"\x01" * 4096)
    assert controls.returncode == 0
    assert json.loads(controls.stdout)["input"] == "\x01" * 4096
    oversized = run_audit(audit_binary, tmp_path, b"a" * 4097)
    assert oversized.returncode == 2
    assert json.loads(oversized.stdout)["input"] == "[input omitted]"
    assert read_log(tmp_path)[2]["message"] == "Input exceeds maximum size"


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "permissions", "fifo"])
def test_unsafe_log_file_fails_without_output(audit_binary, tmp_path, kind):
    log = tmp_path / "audit.jsonl"
    victim = tmp_path / "victim"
    if kind in ("symlink", "hardlink"):
        victim.write_text("unchanged", encoding="utf-8")
        victim.chmod(0o600)
        if kind == "symlink":
            log.symlink_to(victim)
        else:
            os.link(victim, log)
    elif kind == "fifo":
        os.mkfifo(log, 0o600)
    else:
        log.write_text("unchanged", encoding="utf-8")
        log.chmod(0o644)
    result = run_audit(audit_binary, tmp_path, b"example")
    assert result.returncode == 3
    assert result.stdout == b""
    assert b"Audit logging failed" in result.stderr
    if kind in ("symlink", "hardlink"):
        assert victim.read_text(encoding="utf-8") == "unchanged"
    elif kind == "permissions":
        assert log.read_text(encoding="utf-8") == "unchanged"


def test_concurrent_writers_preserve_records(audit_binary, tmp_path):
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(
            lambda _: run_audit(audit_binary, tmp_path, b"index"), range(24)
        ))
    assert all(result.returncode == 0 for result in results)
    records = read_log(tmp_path)
    assert len(records) == 24
    assert len({record["request_id"] for record in records}) == 24


def test_buffered_stdout_failure_is_reported(audit_binary, tmp_path):
    with open("/dev/full", "wb") as full:
        result = subprocess.run(
            [audit_binary, "index"], cwd=tmp_path, stdout=full,
            stderr=subprocess.PIPE, timeout=10,
        )
    assert result.returncode == 3
    assert b"Output write failed" in result.stderr
    assert len(read_log(tmp_path)) == 1


def test_closed_pipe_is_reported(audit_binary, tmp_path):
    reader, writer = os.pipe()
    os.close(reader)
    try:
        result = subprocess.run(
            [audit_binary, "index"], cwd=tmp_path, stdout=writer,
            stderr=subprocess.PIPE, timeout=10,
        )
    finally:
        os.close(writer)
    assert result.returncode == 3
    assert b"Output write failed" in result.stderr
    assert len(read_log(tmp_path)) == 1
