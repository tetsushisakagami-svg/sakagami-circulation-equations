import io
import json
from pathlib import Path
from urllib import error

import pytest

import sakagami_gemini_bridge as bridge


TEST_KEY = "test-key-not-a-real-credential"


class FakeResponse:
    def __init__(self, value):
        self.raw = value if isinstance(value, bytes) else json.dumps(value).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, size):
        return self.raw[:size]


class FakeOpener:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def open(self, req, timeout):
        self.calls.append((req, timeout))
        if isinstance(self.response, Exception):
            raise self.response
        return FakeResponse(self.response)


def install_fake(monkeypatch, response):
    fake = FakeOpener(response)
    monkeypatch.setattr(bridge.request, "build_opener", lambda *_: fake)
    return fake


def test_dry_run_never_calls_api_and_saves_no_content_or_key(monkeypatch, tmp_path):
    fake = install_fake(monkeypatch, {})
    monkeypatch.setenv(bridge.API_KEY_ENV_VAR, TEST_KEY)
    artifact = tmp_path / "input.txt"
    artifact.write_text("private sample", encoding="utf-8")
    output = tmp_path / "report.json"
    assert bridge.main(["--prompt", "test prompt", "--artifact", str(artifact), "--output", str(output)]) == 0
    data = json.loads(output.read_text())
    assert data["mode"] == "DRY_RUN_ENVELOPE"
    assert data["artifact"]["loaded"]
    assert not fake.calls
    assert all(value not in output.read_text() for value in (TEST_KEY, "test prompt", "private sample"))
    assert output.stat().st_mode & 0o777 == 0o600


def test_live_mode_uses_fixed_endpoint_and_only_prints_reply(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv(bridge.API_KEY_ENV_VAR, TEST_KEY)
    fake = install_fake(monkeypatch, {"candidates": [{"content": {"parts": [{"text": "test response"}]}}]})
    output = tmp_path / "report.json"
    assert bridge.main(["--live-api", "--prompt", "test prompt", "--output", str(output)]) == 0
    req, timeout = fake.calls[0]
    assert req.full_url == "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    assert req.get_header("X-goog-api-key") == TEST_KEY
    assert timeout == 30
    assert "test prompt" in json.loads(req.data)["contents"][0]["parts"][0]["text"]
    out = capsys.readouterr()
    assert "test response" in out.out and TEST_KEY not in out.out + out.err
    assert "test response" not in output.read_text()


@pytest.mark.parametrize("fatigue", [0.8, 1.0, float("nan")])
def test_fatigue_hold_and_bad_values_do_not_call_or_write(monkeypatch, tmp_path, fatigue):
    monkeypatch.setenv(bridge.API_KEY_ENV_VAR, TEST_KEY)
    fake = install_fake(monkeypatch, {})
    out = tmp_path / "report.json"
    assert bridge.main(["--live-api", "--fatigue", str(fatigue), "--output", str(out)]) == 1
    assert not fake.calls and not out.exists()


def test_no_key_or_existing_file_never_calls_api(monkeypatch, tmp_path):
    fake = install_fake(monkeypatch, {})
    monkeypatch.delenv(bridge.API_KEY_ENV_VAR, raising=False)
    out = tmp_path / "report.json"
    assert bridge.main(["--live-api", "--output", str(out)]) == 1
    out.write_text("original")
    monkeypatch.setenv(bridge.API_KEY_ENV_VAR, TEST_KEY)
    assert bridge.main(["--live-api", "--output", str(out)]) == 1
    assert out.read_text() == "original" and not fake.calls


@pytest.mark.parametrize("bad_model", ["evil/x", "x?key=oops", "x:generateContent", "https://evil"])
def test_model_cannot_change_endpoint(monkeypatch, bad_model):
    fake = install_fake(monkeypatch, {})
    with pytest.raises(ValueError, match="model"):
        bridge.call_gemini_generate_content(bad_model, "prompt", TEST_KEY)
    assert not fake.calls


def test_error_body_and_echoed_key_are_not_exposed(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv(bridge.API_KEY_ENV_VAR, TEST_KEY)
    http_error = error.HTTPError("https://example.invalid", 403, "failure", {}, io.BytesIO(TEST_KEY.encode()))
    install_fake(monkeypatch, http_error)
    assert bridge.main(["--live-api", "--output", str(tmp_path / "one.json")]) == 1
    assert TEST_KEY not in capsys.readouterr().err
    install_fake(monkeypatch, {"candidates": [{"content": {"parts": [{"text": TEST_KEY}]}}]})
    assert bridge.main(["--live-api", "--output", str(tmp_path / "two.json")]) == 1
    output = capsys.readouterr()
    assert TEST_KEY not in output.out + output.err
    assert not (tmp_path / "two.json").exists()


def test_key_in_artifact_is_not_sent(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv(bridge.API_KEY_ENV_VAR, TEST_KEY)
    fake = install_fake(monkeypatch, {})
    artifact = tmp_path / "a.txt"
    artifact.write_text(TEST_KEY)
    output = tmp_path / "report.json"
    assert bridge.main(["--live-api", "--artifact", str(artifact), "--output", str(output)]) == 1
    assert not fake.calls and not output.exists()
    assert TEST_KEY not in capsys.readouterr().err


@pytest.mark.parametrize("response", [{}, {"candidates": [{"content": {"parts": []}}]}, {"candidates": [1]}, b"\xff"])
def test_invalid_or_empty_response_is_an_error(monkeypatch, response):
    install_fake(monkeypatch, response)
    with pytest.raises(ValueError, match="readable text"):
        bridge.call_gemini_generate_content("gemini-2.5-flash", "prompt", TEST_KEY)


def test_redirects_are_not_followed():
    assert bridge._NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.invalid") is None


def test_artifact_size_and_encoding_are_checked(tmp_path):
    path = tmp_path / "a.txt"
    path.write_bytes(b"x" * (bridge.MAX_ARTIFACT_BYTES + 1))
    with pytest.raises(ValueError, match="limit"):
        bridge.load_artifact_context(path)
    path.write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        bridge.load_artifact_context(path)
