#!/usr/bin/env python3
"""公開用 Gemini ブリッジ。既定はネットワーク送信しない。"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any
from urllib import error, request

VERSION = "1.000-Sakagami-Gemini-Bridge"
DEFAULT_MODEL = "gemini-2.5-flash"
API_KEY_ENV_VAR = "GEMINI_API_KEY"
LABELS = ("観測", "推論", "仮説", "比喩")
MAX_ARTIFACT_BYTES = 1024 * 1024
MAX_RESPONSE_BYTES = 1024 * 1024


@dataclass
class BridgeGovernance:
    fatigue: float = 0.2
    transparency: float = 1.0
    reversibility: float = 1.0
    harmony: float = 1.0
    meaning_inflation: float = 0.1
    side_effect_risk: float = 0.0
    premise_valid: bool = True

    def audit(self) -> dict[str, Any]:
        for name in ("fatigue", "transparency", "reversibility", "harmony", "side_effect_risk"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name} must be finite and in [0, 1]")
        if (isinstance(self.meaning_inflation, bool) or not isinstance(self.meaning_inflation, (int, float))
                or not math.isfinite(self.meaning_inflation) or self.meaning_inflation < 0):
            raise ValueError("meaning_inflation must be finite and nonnegative")
        if not isinstance(self.premise_valid, bool):
            raise ValueError("premise_valid must be a boolean")
        notes = []
        if not self.premise_valid:
            notes.append("Malicia: 前提を確認してください")
        if self.meaning_inflation >= 1 or self.transparency < 0.5:
            notes.append("Nihilia: 意味の膨張・透明性を確認してください")
        if self.fatigue >= 0.8 or self.side_effect_risk >= 0.5 or self.reversibility < 0.5 or self.harmony < 0.5:
            notes.append("Umbra: 疲労・副作用・可逆性・調和を確認してください")
        status = "REST_REQUIRED" if self.fatigue >= 0.8 else ("SAFETY_GUARD_HOLD" if notes else "BRIDGE_READY")
        return {"status": status, "rest_required": self.fatigue >= 0.8, "notes": notes,
                "sustainability": round(self.transparency + self.reversibility + self.harmony - self.fatigue, 4)}


def load_artifact_context(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {"loaded": False, "sha256": None, "preview": None}
    with path.open("rb") as file:
        raw = file.read(MAX_ARTIFACT_BYTES + 1)
    if len(raw) > MAX_ARTIFACT_BYTES:
        raise ValueError("artifact exceeds the 1 MiB limit")
    return {"loaded": True, "sha256": hashlib.sha256(raw).hexdigest(),
            "preview": raw.decode("utf-8")[:1500]}


def build_gemini_prompt(prompt_text: str, label: str, equation_tag: str, artifact: dict[str, Any]) -> str:
    if label not in LABELS:
        raise ValueError("invalid epistemic label")
    if not prompt_text.strip() or not equation_tag.strip():
        raise ValueError("prompt and equation tag must not be empty")
    lines = [
        "[Context Repository] SakagamiCirculationEquations (Public GitHub)",
        f"[Equation / Module Tag] {equation_tag}",
        f"[Epistemic Label] {label}",
        "観測・推論・仮説・比喩を区別してください。物理的意味、独立再現、査読は未検証です。",
        "", "[Prompt]", prompt_text.strip(),
    ]
    if artifact["loaded"]:
        lines += ["", f"[Attached Artifact SHA-256: {artifact['sha256']}]", artifact["preview"]]
    return "\n".join(lines)


class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def call_gemini_generate_content(model: str, prompt: str, api_key: str) -> str:
    clean_model = model.removeprefix("models/")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,100}", clean_model):
        raise ValueError("invalid model identifier")
    if not api_key or any(ch.isspace() for ch in api_key):
        raise ValueError("invalid API key")
    if api_key in prompt:
        raise ValueError("API key must not be included in the prompt")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}, ensure_ascii=False).encode("utf-8")
    req = request.Request(url, data=body, method="POST",
                          headers={"Content-Type": "application/json; charset=utf-8", "x-goog-api-key": api_key})
    try:
        with request.build_opener(_NoRedirect()).open(req, timeout=30) as resp:
            raw = resp.read(MAX_RESPONSE_BYTES + 1)
    except error.HTTPError as exc:
        raise RuntimeError(f"Gemini HTTP error {exc.code}; response body omitted") from None
    except (error.URLError, TimeoutError, OSError):
        raise RuntimeError("Gemini network request failed; details omitted") from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("Gemini response exceeds the 1 MiB limit")
    try:
        parsed = json.loads(raw.decode("utf-8"))
        texts = [
            part["text"]
            for candidate in parsed["candidates"]
            for part in candidate["content"]["parts"]
            if isinstance(part.get("text"), str)
        ]
    except (UnicodeError, ValueError, KeyError, TypeError, AttributeError):
        raise ValueError("Gemini response did not contain readable text") from None
    reply = "\n".join(texts).strip()
    if not reply:
        raise ValueError("Gemini response did not contain readable text")
    if api_key in reply:
        raise ValueError("response contained the API key and was withheld")
    return reply


def save_atomic_json(payload: dict[str, Any], out_path: Path) -> str:
    raw = (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_gemini_", dir=out_path.parent)
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        os.link(tmp_name, out_path)
    finally:
        os.unlink(tmp_name)
    return hashlib.sha256(raw).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", default="阪上循環方程式群の整合と次のステップを整理して")
    parser.add_argument("--label", choices=LABELS, default="仮説")
    parser.add_argument("--equation-tag", default="SakagamiCirculation-v3.01")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--artifact", type=Path, help="送信対象に加えるUTF-8ファイル")
    parser.add_argument("--fatigue", type=float, default=0.2)
    parser.add_argument("--live-api", action="store_true", help="入力内容を Gemini API に送信する")
    parser.add_argument("--output", type=Path, default=Path("sakagami_gemini_bridge_v1_000.json"))
    args = parser.parse_args(argv)
    api_key = os.environ.get(API_KEY_ENV_VAR, "").strip()
    try:
        if api_key and any(api_key in value for value in (args.prompt, args.equation_tag, args.model,
                                                           str(args.output), str(args.artifact or ""))):
            raise ValueError("API key must not appear in arguments or file paths")
        gov = BridgeGovernance(fatigue=args.fatigue)
        audit = gov.audit()
        if audit["status"] != "BRIDGE_READY":
            print(f"Status: {audit['status']} — 送信・保存は行いません。")
            return 1
        if os.path.lexists(args.output):
            raise FileExistsError("output already exists; choose a different output path")
        artifact = load_artifact_context(args.artifact)
        prompt = build_gemini_prompt(args.prompt, args.label, args.equation_tag, artifact)
        if api_key and api_key in prompt:
            raise ValueError("API key must not be included in prompt or artifact")
        reply = None
        if args.live_api:
            if not api_key:
                raise ValueError(f"{API_KEY_ENV_VAR} is required for live API")
            reply = call_gemini_generate_content(args.model, prompt, api_key)
        record = {
            "tool": "SakagamiGeminiBridge", "version": VERSION,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "mode": "LIVE_GEMINI_API" if args.live_api else "DRY_RUN_ENVELOPE",
            "epistemic_label": args.label, "equation_tag": args.equation_tag,
            "model": args.model, "governance": asdict(gov), "audit": audit,
            "artifact": {"loaded": artifact["loaded"], "sha256": artifact["sha256"]},
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "response_sha256": hashlib.sha256(reply.encode("utf-8")).hexdigest() if reply else None,
        }
        digest = save_atomic_json(record, args.output)
        print(f"Mode: {record['mode']} | Output: {args.output} | SHA-256: {digest}")
        if reply is not None:
            print("\n--- Gemini Reply ---")
            print(reply)
        return 0
    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        message = str(exc)
        if api_key:
            message = message.replace(api_key, "[REDACTED]")
        print(f"ERROR: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
