"""Detect and install the official Douyin CLI for the current user."""

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, NamedTuple


RELEASE_URL = "https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli"
_VERSION_RE = re.compile(
    r"douyin-open-cli version (\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?)"
)


class SetupResult(NamedTuple):
    state: str
    version: str
    path: Path


class RemovalResult(NamedTuple):
    removed: bool
    message: str


def ensure_cli(report: Callable[[str], None]) -> SetupResult:
    report("checking")
    detected = _detect("skipped")
    if detected:
        return detected
    with tempfile.TemporaryDirectory(prefix="douyin-cli-install-") as directory:
        _install(Path(directory), report)
        report("verifying")
        installed = _detect("installed")
        if installed is None:
            raise RuntimeError("安装脚本已完成，但未找到可用的抖音 CLI。")
        return installed


def _candidates():
    name = "douyin-open-cli.exe" if _is_windows() else "douyin-open-cli"
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry.strip():
            yield Path(entry) / name
    yield _default_path()


def _detect(state: str) -> SetupResult | None:
    failures: list[Path] = []
    for candidate in _candidates():
        try:
            present = candidate.is_file()
        except (OSError, ValueError):
            continue
        if not present:
            continue
        version = _read_version(candidate)
        if version:
            return SetupResult(state, version, candidate)
        failures.append(candidate)
    if failures:
        locations = "、".join(str(path) for path in failures)
        raise RuntimeError(f"找到了 CLI 文件，但版本验证失败：{locations}")
    return None


def _install(directory: Path, report: Callable[[str], None]) -> None:
    report("downloading")
    script = _download(directory)
    report("installing")
    _execute(directory, script)


def _download(directory: Path) -> Path:
    if _is_windows():
        script = directory / "install.ps1"
        url = f"{RELEASE_URL}/install.ps1"
        env = os.environ.copy()
        env["DOUYIN_CLIENT_INSTALLER"] = str(script)
        command = (
            "$ProgressPreference = 'SilentlyContinue'; "
            "Invoke-WebRequest -UseBasicParsing "
            f"-Uri '{url}' -OutFile $env:DOUYIN_CLIENT_INSTALLER"
        )
        _run(directory, [
            _powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-Command", command,
        ], env=env)
        return script
    script = directory / "install.sh"
    _run(directory, [
        "curl", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https",
        "--output", str(script), f"{RELEASE_URL}/install.sh",
    ], env=os.environ.copy())
    return script


def _execute(directory: Path, script: Path) -> None:
    if _is_windows():
        _run(directory, [
            _powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", script, "-BaseUrl", RELEASE_URL, "-AddToPath",
        ], env=os.environ.copy())
        return
    _run(directory, ["/bin/sh", str(script), "--base-url", RELEASE_URL], env=os.environ.copy())


def _read_version(path: Path) -> str | None:
    kwargs = {"capture_output": True, "text": True, "timeout": 60, "check": False}
    if _is_windows():
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    try:
        completed = subprocess.run([str(path), "--version"], **kwargs)
    except (OSError, subprocess.TimeoutExpired):
        return None
    for line in completed.stdout.splitlines():
        match = _VERSION_RE.fullmatch(line.strip())
        if match:
            return match.group(1)
    return None


def _run(directory, args, *, env=None):
    kwargs = {"cwd": directory, "env": env, "capture_output": True, "text": True}
    if _is_windows():
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    completed = subprocess.run(list(args), **kwargs)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise RuntimeError(detail or f"命令失败，退出码 {completed.returncode}")
    return completed


def _default_path() -> Path:
    if _is_windows():
        local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(local) / "douyin-open-cli" / "bin" / "douyin-open-cli.exe"
    return Path.home() / ".local" / "bin" / "douyin-open-cli"


def _powershell() -> Path:
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"


def remove_official_cli() -> RemovalResult:
    if _is_windows():
        return _remove_windows_cli()
    return _remove_posix_cli()


def _remove_windows_cli() -> RemovalResult:
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    profile = os.environ.get("USERPROFILE") or str(Path.home())
    cli_root = Path(local) / "douyin-open-cli"
    bin_dir = cli_root / "bin"
    if not _exists_plain(cli_root, True) or not _exists_plain(bin_dir, True):
        return RemovalResult(False, "默认位置没有抖音 CLI。")
    binary = bin_dir / "douyin-open-cli.exe"
    receipt = bin_dir / ".douyin-open-cli-install"
    if not _exists_plain(receipt, False):
        if _exists_plain(binary, False):
            return RemovalResult(False, "找不到官方安装记录，已保留现有文件。")
        return RemovalResult(False, "默认位置没有抖音 CLI。")
    metadata = json.loads(receipt.read_text(encoding="utf-8-sig"))
    if metadata.get("schema_version") != 1 or metadata.get("platform") != "windows":
        raise RuntimeError("安装记录格式不符，请手动检查。")
    notes = _remove_managed_skill(
        Path(profile) / ".agents" / "skills",
        metadata.get("skills_dir") or "",
        "Managed by douyin-open-cli install.ps1",
    )
    if _exists_plain(binary, False):
        binary.unlink()
    _commit_user_path(bin_dir)
    receipt.unlink()
    message = "已删除官方默认位置的抖音 CLI。"
    if notes:
        message += "\n" + notes
    return RemovalResult(True, message)


def _remove_posix_cli() -> RemovalResult:
    home = Path.home()
    bin_dir = home / ".local" / "bin"
    binary = bin_dir / "douyin-open-cli"
    receipt = bin_dir / ".douyin-open-cli-install"
    if not _exists_plain(receipt, False):
        if binary.exists() or binary.is_symlink() or receipt.exists() or receipt.is_symlink():
            return RemovalResult(False, "无法确认默认目录中的 CLI 由官方脚本安装，请手动处理。")
        return RemovalResult(False, "默认位置没有抖音 CLI。")
    if binary.is_symlink() or (binary.exists() and not binary.is_file()):
        return RemovalResult(False, f"请手动处理此 CLI 路径：{binary}")
    lines = receipt.read_text(encoding="utf-8").splitlines()
    installed_skill_dir = lines[1] if len(lines) > 1 else ""
    if binary.exists():
        binary.unlink()
    notes = _remove_managed_skill(
        home / ".agents" / "skills",
        installed_skill_dir,
        "Managed by douyin-open-cli install.sh",
    )
    receipt.unlink()
    message = "已删除官方默认位置的抖音 CLI。"
    if notes:
        message += "\n" + notes
    return RemovalResult(True, message)


def _remove_managed_skill(default_skills: Path, recorded: str, marker_text: str) -> str:
    if not recorded:
        return ""
    if os.path.normcase(os.path.normpath(recorded)) != os.path.normcase(os.path.normpath(default_skills)):
        return f"CLI 使用自定义 Skill 目录，已保留：{recorded}"
    skill = default_skills / "douyin-open-cli"
    if not _exists_plain(default_skills.parent, True) or not _exists_plain(default_skills, True) or not _exists_plain(skill, True):
        return ""
    marker = skill / ".douyin-open-cli-managed"
    if not _exists_plain(marker, False):
        return "默认 Skill 没有匹配的官方安装标记，已保留。"
    first = marker.read_text(encoding="utf-8-sig").splitlines()
    if not first or first[0] != marker_text:
        return "默认 Skill 没有匹配的官方安装标记，已保留。"
    _assert_plain_tree(skill)
    shutil.rmtree(skill)
    return ""


def _assert_plain_tree(root: Path) -> None:
    for current, dirnames, filenames in os.walk(root, followlinks=False):
        for name in dirnames + filenames:
            path = Path(current) / name
            if _is_link(path):
                raise RuntimeError(f"配套 Skill 包含链接，请手动检查：{path}")


def _exists_plain(path: Path, directory: bool) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    if _is_link(path):
        raise RuntimeError(f"路径类型不符，请手动检查：{path}")
    if stat.S_ISDIR(info.st_mode) != directory:
        raise RuntimeError(f"路径类型不符，请手动检查：{path}")
    return True


def _is_link(path: Path) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    attributes = getattr(info, "st_file_attributes", 0)
    if attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        return True
    return stat.S_ISLNK(info.st_mode)


def _path_without_cli_dir(value: str, cli_dir: Path) -> str:
    target = os.path.normcase(os.path.normpath(cli_dir))
    kept = []
    for entry in value.split(";"):
        expanded = os.path.expandvars(entry.strip().strip('"'))
        if re.match(r"^(?:[A-Za-z]:[\\/]|\\\\)", expanded):
            try:
                if os.path.normcase(os.path.normpath(expanded)) == target:
                    continue
            except (OSError, ValueError):
                pass
        kept.append(entry)
    return ";".join(kept)


def _commit_user_path(cli_dir: Path) -> None:
    import winreg
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, "Environment", 0,
            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE,
        )
    except OSError:
        return
    with key:
        current = _query_raw_value(key, "Path")
        if current is None:
            return
        value, kind = current
        updated = _path_without_cli_dir(value, cli_dir)
        if updated == value:
            return
        _set_raw_value(key, "Path", updated, kind)
    _broadcast_environment()


def _query_raw_value(key, name: str):
    import ctypes
    from ctypes import wintypes
    advapi32 = ctypes.windll.advapi32
    advapi32.RegQueryValueExW.argtypes = [
        wintypes.HKEY, wintypes.LPCWSTR, wintypes.LPDWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD),
    ]
    advapi32.RegQueryValueExW.restype = wintypes.LONG
    kind = wintypes.DWORD()
    size = wintypes.DWORD(0)
    handle = wintypes.HKEY(int(key.handle))
    error = advapi32.RegQueryValueExW(handle, name, None, ctypes.byref(kind), None, ctypes.byref(size))
    if error == 2:
        return None
    if error != 0:
        raise OSError(error)
    buffer = ctypes.create_string_buffer(size.value)
    error = advapi32.RegQueryValueExW(handle, name, None, ctypes.byref(kind), buffer, ctypes.byref(size))
    if error != 0:
        raise OSError(error)
    text = buffer.raw[:size.value].decode("utf-16-le").rstrip("\x00")
    return text, int(kind.value)


def _set_raw_value(key, name: str, value: str, kind: int) -> None:
    import winreg
    winreg.SetValueEx(key, name, 0, kind, value)


def _broadcast_environment() -> None:
    import ctypes
    from ctypes import wintypes
    result = wintypes.DWORD()
    ctypes.windll.user32.SendMessageTimeoutW(
        0xFFFF, 0x001A, 0, "Environment", 0x0002, 1000, ctypes.byref(result),
    )


def _is_windows() -> bool:
    return sys.platform == "win32"
