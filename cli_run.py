"""Run one installed Douyin CLI command and hide credentials in the text."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path


_SECRET_KEYS = {
    "access_token",
    "refresh_token",
    "id_token",
    "client_secret",
    "token",
    "private_key",
}
_SECRET_TEXT = re.compile(
    r'("(?:access_token|refresh_token|id_token|client_secret|token|private_key)"\s*:\s*")[^"]*(")',
    re.IGNORECASE,
)
_PEM = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")


class Cancel:
    def __init__(self) -> None:
        self.proc: subprocess.Popen | None = None
        self.requested = False

    def stop(self) -> None:
        self.requested = True
        proc = self.proc
        if proc is not None and proc.poll() is None:
            proc.kill()


def run_command(executable: Path, args: list[str], timeout: int, cancel: Cancel) -> tuple[int, str]:
    if "--debug-unsafe" in args or any(item.startswith("--debug") for item in args):
        raise RuntimeError("不允许输出凭据。")
    env = os.environ.copy()
    env.setdefault("METRICS_LOG_LEVEL", "none")
    options = {}
    if sys.platform == "win32":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW
    proc = subprocess.Popen(
        [str(executable), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        **options,
    )
    cancel.proc = proc
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        return 124, "等待时间过长，已经停止。"
    if cancel.requested:
        return proc.returncode or 1, "已停止。"
    text = _decode(stdout)
    error = _decode(stderr)
    if text.strip() and error.strip():
        body = text.rstrip() + "\n" + error.strip()
    else:
        body = text.strip() or error.strip()
    if not body:
        body = "命令没有返回内容。"
    return proc.returncode or 0, redact(body)


def qr_image_path(text: str) -> str:
    payload = _extract_json(text)
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return ""
    path = data.get("qr_image_path")
    return path if isinstance(path, str) else ""


def _extract_json(text: str):
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            payload, _end = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload
    return None


def redact(text: str) -> str:
    stripped = text.strip()
    try:
        payload = json.loads(stripped)
    except json.JSONDecodeError:
        return _PEM.sub("已隐藏", _SECRET_TEXT.sub(r"\1已隐藏\2", text))
    return json.dumps(_redact_value(payload), ensure_ascii=False, indent=2)


def _redact_value(value):
    if isinstance(value, dict):
        hidden = {}
        for key, item in value.items():
            hidden[key] = "已隐藏" if str(key).lower() in _SECRET_KEYS else _redact_value(item)
        return hidden
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    if isinstance(value, str):
        return _PEM.sub("已隐藏", value)
    return value


def _decode(raw: bytes) -> str:
    return raw.decode("utf-8", errors="replace")
