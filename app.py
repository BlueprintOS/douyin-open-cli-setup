"""抖音运营助手桌面入口。"""

import os
import sys
from pathlib import Path


def main() -> None:
    _enable_dpi()
    lock = _hold_lock()
    if lock is None:
        _say_already_open()
        return
    try:
        from ui import run
        run()
    finally:
        lock.close()


def _hold_lock():
    directory = _cache_dir()
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    handle = (directory / "instance.lock").open("a+b")
    handle.seek(0)
    try:
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def _cache_dir() -> Path:
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(local) / "douyin-cli-client"
    base = os.environ.get("XDG_CACHE_HOME")
    return Path(base) / "douyin-cli-client" if base else Path.home() / ".cache" / "douyin-cli-client"


def _enable_dpi() -> None:
    if sys.platform != "win32":
        return
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        try:
            from ctypes import windll
            windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            return


def _say_already_open() -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox
    except ImportError:
        print("抖音运营助手已经打开，请先使用现有窗口。")
        return
    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo("抖音运营助手", "抖音运营助手已经打开，请先使用现有窗口。")
    root.destroy()


if __name__ == "__main__":
    main()
