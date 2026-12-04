"""Desktop window for checking and installing the Douyin CLI."""

import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox

import installer


BG = "#111110"
CARD = "#1c1b19"
LINE = "#d97757"
CREAM = "#f3efe6"
MUTED = "#a39e94"
DIM = "#7d7870"
BUTTON = "#f4f1ea"
BUTTON_HOVER = "#e7e2d6"
BUTTON_TEXT = "#1a1916"
GHOST = "#2a2926"
GHOST_HOVER = "#35332f"

_PHASE_TEXT = {
    "checking": "正在检查这台电脑",
    "downloading": "正在下载官方安装程序",
    "installing": "正在安装",
    "verifying": "正在确认安装结果",
}
_PLACEHOLDER = "完成后，这里会显示版本和安装位置。"
_PROGRESS = {
    "checking": 0.12,
    "downloading": 0.36,
    "installing": 0.62,
    "verifying": 0.92,
}


def run() -> None:
    root = tk.Tk()
    root.title("抖音运营助手")
    root.configure(bg=BG)
    root.minsize(640, 520)
    scale = float(root.tk.call("tk", "scaling"))
    factor = max(scale / 1.333333, 1)

    def px(value: int) -> int:
        return int(round(value * factor))

    sans = _pick_font(root, ("Microsoft YaHei UI", "微软雅黑", "PingFang SC", "Noto Sans CJK SC"), 11)
    serif = _pick_font(root, ("华文中宋", "Source Han Serif SC", "Noto Serif SC", "Songti SC", "Georgia"), 26)
    small = (sans[0], 9)
    body = (sans[0], 11)

    holder = tk.Frame(root, bg=BG)
    holder.pack(fill="both", expand=True)
    holder.grid_rowconfigure(0, weight=1)
    holder.grid_rowconfigure(2, weight=1)
    holder.grid_columnconfigure(0, weight=1)
    column = tk.Frame(holder, bg=BG, width=px(560))
    column.grid(row=1, column=0)

    tk.Frame(column, bg=LINE, width=px(36), height=px(3)).pack(pady=(0, px(16)))
    tk.Label(column, text="抖音运营助手", bg=BG, fg=DIM, font=small).pack()
    status = tk.StringVar(value="正在准备")
    tk.Label(
        column, textvariable=status, bg=BG, fg=CREAM, font=serif,
        wraplength=px(520), justify="center",
    ).pack(pady=(px(12), px(8)))
    tk.Label(
        column,
        text="按官方方式安装，不需要自己输入命令。",
        bg=BG, fg=MUTED, font=body, wraplength=px(520), justify="center",
    ).pack()

    progress_row = tk.Frame(column, bg=BG)
    bar = _ProgressBar(progress_row, px)
    bar.pack(side="left", fill="x", expand=True)
    percent = tk.StringVar(value="0%")
    tk.Label(progress_row, textvariable=percent, bg=BG, fg=MUTED, font=small, width=5).pack(
        side="right", padx=(px(12), 0)
    )
    progress_shown = {"value": False}
    motion = {"value": 0.0, "target": 0.0, "creep": False}

    card = _Card(column, body, px)
    card.pack(fill="x", pady=(px(28), 0))
    card.set_text(_PLACEHOLDER, DIM)

    running = {"value": False}
    actions = tk.Frame(column, bg=BG)
    actions.pack(pady=(px(22), 0))
    use = _Pill(actions, "开始使用", BUTTON, BUTTON_TEXT, body, True, px)
    retry = _Pill(actions, "重新检查", BUTTON, BUTTON_TEXT, body, True, px)
    retry.pack(side="left", padx=(0, px(12)))
    close = _Pill(
        actions, "关闭", GHOST, CREAM, body, False, px,
        command=lambda: _close(root, running),
    )
    close.pack(side="left")
    remove_row = tk.Frame(column, bg=BG)
    remove_row.pack(pady=(px(12), 0))
    remove = _Pill(remove_row, "卸载抖音 CLI", GHOST, CREAM, body, False, px, width=188)

    if sys.platform == "win32" and getattr(sys, "frozen", False):
        uninstall_text = "卸掉这个助手：关闭窗口后删除整个文件夹。上面的按钮只删除抖音 CLI。"
    elif sys.platform == "win32":
        uninstall_text = "卸掉这个助手：关闭窗口后双击 uninstall.cmd。上面的按钮只删除抖音 CLI。"
    else:
        uninstall_text = "卸掉这个助手：关闭窗口后运行 uninstall.sh。上面的按钮只删除抖音 CLI。"
    tk.Label(
        column, text=uninstall_text, bg=BG, fg=DIM, font=small,
        wraplength=px(460), justify="center",
    ).pack(pady=(px(18), 0))

    events: queue.Queue = queue.Queue()
    polling = {"on": False}

    action = {"value": "check"}
    found_cli = {"path": None}
    home_geometry = {"value": ""}

    def check() -> None:
        if running["value"]:
            return
        running["value"] = True
        retry.set_enabled(False)
        use.set_enabled(False)
        remove.set_enabled(False)
        _hide_progress()
        status.set("正在检查这台电脑")
        card.set_text("正在检查是否已经安装。", DIM)

        def worker() -> None:
            try:
                detected = installer._detect("skipped")
            except Exception as exc:
                events.put(("check-error", exc))
            else:
                events.put(("ready", detected) if detected else ("missing", None))

        threading.Thread(target=worker, daemon=True).start()
        if not polling["on"]:
            polling["on"] = True
            poll()

    def install() -> None:
        if running["value"]:
            return
        running["value"] = True
        retry.set_enabled(False)
        use.set_enabled(False)
        remove.set_enabled(False)
        status.set("正在准备")
        card.set_text("正在准备安装。", DIM)

        def worker() -> None:
            try:
                result = installer.ensure_cli(lambda phase: events.put(("phase", phase)))
            except Exception as exc:
                events.put(("error", exc))
            else:
                events.put(("done", result))

        threading.Thread(target=worker, daemon=True).start()
        if not polling["on"]:
            polling["on"] = True
            poll()

    def on_primary() -> None:
        if action["value"] == "install":
            install()
        else:
            check()

    def poll() -> None:
        try:
            while True:
                kind, payload = events.get_nowait()
                if kind == "phase":
                    status.set(_PHASE_TEXT.get(payload, "正在处理"))
                    _show_install(payload)
                elif kind == "missing":
                    running["value"] = False
                    _hide_progress()
                    action["value"] = "install"
                    found_cli["path"] = None
                    retry.set_text("安装")
                    _show_use(False)
                    status.set("还没有安装")
                    card.set_text("这台电脑还没有抖音 CLI。\n\n点击下面的「安装」开始。", CREAM)
                    _enable_actions()
                elif kind == "ready":
                    running["value"] = False
                    _show_found(payload, "这台电脑已经安装好了")
                elif kind == "done":
                    running["value"] = False
                    _show_found(payload, "安装完成" if payload.state == "installed" else "这台电脑已经安装好了")
                elif kind == "check-error":
                    running["value"] = False
                    _hide_progress()
                    found_cli["path"] = None
                    status.set("没有检查成功")
                    card.set_text(str(payload), "#e8b9a4")
                    _show_use(False)
                    _enable_actions()
                elif kind == "removed":
                    running["value"] = False
                    removed, detected, failure = payload
                    if not removed.removed:
                        status.set("没有删除")
                        card.set_text(removed.message, "#e8b9a4")
                    elif failure is not None:
                        found_cli["path"] = None
                        _show_use(False)
                        status.set("卸载后仍需检查")
                        card.set_text(f"{removed.message}\n\n{failure}", "#e8b9a4")
                    elif detected is not None:
                        found_cli["path"] = detected.path
                        _show_use(True)
                        status.set("官方安装已删除")
                        card.set_text(
                            f"{removed.message}\n\n另一份仍可使用：\n{_display_path(detected.path)}",
                            CREAM,
                        )
                    else:
                        status.set("抖音 CLI 已删除")
                        found_cli["path"] = None
                        action["value"] = "install"
                        retry.set_text("安装")
                        _show_use(False)
                        card.set_text(f"{removed.message}\n\n点击下面的「安装」可以重新安装。", CREAM)
                    _enable_actions()
                elif kind == "remove-error":
                    running["value"] = False
                    status.set("没有删除")
                    card.set_text(str(payload), "#e8b9a4")
                    _enable_actions()
                else:
                    running["value"] = False
                    _hide_progress()
                    status.set("这次没有安装成功")
                    card.set_text(str(payload), "#e8b9a4")
                    _enable_actions()
        except queue.Empty:
            pass
        if root.winfo_exists():
            root.after(150, poll)

    def _show_found(found, headline: str) -> None:
        _hide_progress()
        action["value"] = "check"
        found_cli["path"] = found.path
        retry.set_text("重新检查")
        _show_use(True)
        status.set(headline)
        card.set_text(f"版本  {found.version}\n\n{_display_path(found.path)}", CREAM)
        _enable_actions()

    def _show_use(show: bool) -> None:
        if show and not use.winfo_ismapped():
            use.pack(side="left", before=retry, padx=(0, px(12)))
        elif not show and use.winfo_ismapped():
            use.pack_forget()

    def _enable_actions() -> None:
        retry.set_enabled(True)
        if use.winfo_ismapped():
            use.set_enabled(True)
        remove.set_enabled(True)
        close.set_enabled(True)

    def open_use() -> None:
        if running["value"] or found_cli["path"] is None:
            return
        import workspace

        home_geometry["value"] = root.geometry()
        holder.pack_forget()

        def back() -> None:
            holder.pack(fill="both", expand=True)
            if home_geometry["value"]:
                root.geometry(home_geometry["value"])

        workspace.open_workspace(
            root,
            found_cli["path"],
            {"title": (serif[0], 22), "body": body, "small": small},
            px,
            running,
            back,
        )

    def _show_install(phase: str) -> None:
        if phase == "checking":
            return
        close.set_enabled(False)
        if not progress_shown["value"]:
            progress_row.pack(fill="x", pady=(px(18), 0), before=card)
            progress_shown["value"] = True
        motion["target"] = _PROGRESS.get(phase, motion["target"])
        motion["creep"] = phase == "installing"
        card.set_text(_install_files(phase), CREAM)

    def _finish_progress() -> None:
        motion["creep"] = False
        motion["target"] = 1.0
        if not progress_shown["value"]:
            progress_row.pack(fill="x", pady=(px(18), 0), before=card)
            progress_shown["value"] = True

    def _hide_progress() -> None:
        motion["creep"] = False
        motion["target"] = 0.0
        motion["value"] = 0.0
        if progress_shown["value"]:
            progress_row.pack_forget()
            progress_shown["value"] = False
        bar.set_ratio(0)
        percent.set("0%")

    def _tick() -> None:
        if motion["creep"]:
            motion["target"] = min(0.88, motion["target"] + 0.004)
        motion["value"] += (motion["target"] - motion["value"]) * 0.2
        if progress_shown["value"]:
            bar.set_ratio(motion["value"])
            percent.set(f"{round(motion['value'] * 100)}%")
        if root.winfo_exists():
            root.after(40, _tick)

    def remove_cli() -> None:
        if running["value"]:
            return
        confirmed = messagebox.askyesno(
            "抖音运营助手",
            "确定删除官方安装的抖音 CLI？\n配套的官方 Skill 会一并删除。这个助手会保留。",
        )
        if not confirmed:
            return
        running["value"] = True
        retry.set_enabled(False)
        use.set_enabled(False)
        remove.set_enabled(False)
        close.set_enabled(False)
        _hide_progress()
        status.set("正在卸载抖音 CLI")

        def worker() -> None:
            try:
                removed = installer.remove_official_cli()
            except Exception as exc:
                events.put(("remove-error", exc))
                return
            detected = None
            failure = None
            try:
                detected = installer._detect("skipped")
            except Exception as exc:
                failure = exc
            events.put(("removed", (removed, detected, failure)))

        threading.Thread(target=worker, daemon=True).start()
        if not polling["on"]:
            polling["on"] = True
            poll()

    use.configure_command(open_use)
    retry.configure_command(on_primary)
    remove.configure_command(remove_cli)
    remove.pack()
    root.protocol("WM_DELETE_WINDOW", lambda: _close(root, running))
    _use_dark_titlebar(root)
    width, height = px(680), px(620)
    x = max((root.winfo_screenwidth() - width) // 2, 0)
    y = max((root.winfo_screenheight() - height) // 2, 0)
    root.geometry(f"{width}x{height}+{x}+{y}")
    root.state("normal")
    root.after(50, root.lift)
    root.after(60, root.focus_force)
    root.after(40, _tick)
    root.after(100, check)
    root.mainloop()


class _Card(tk.Canvas):
    def __init__(self, parent, font, px):
        super().__init__(parent, bg=BG, height=px(108), highlightthickness=0, bd=0)
        self._px = px
        self._label = tk.Label(self, bg=CARD, fg=DIM, font=font, justify="left", anchor="nw")
        self._window = self.create_window(px(28), px(22), window=self._label, anchor="nw")
        self.bind("<Configure>", self._redraw)

    def set_text(self, text: str, fg: str) -> None:
        self._label.configure(text=text, fg=fg, bg=CARD)
        self.update_idletasks()
        self.configure(height=max(self._label.winfo_reqheight() + self._px(44), self._px(108)))
        self._redraw()

    def _redraw(self, _event=None) -> None:
        self.delete("card")
        width = self.winfo_width()
        height = int(self.cget("height"))
        if width < 20:
            return
        _round_rect(self, 1, 1, width - 1, height - 1, self._px(16), fill=CARD, outline="#34322e", tags="card")
        self.tag_lower("card")
        inner = max(width - self._px(56), self._px(80))
        self.itemconfigure(self._window, width=inner)
        self._label.configure(wraplength=inner)


class _ProgressBar(tk.Canvas):
    def __init__(self, parent, px):
        self._height = max(px(8), 6)
        super().__init__(parent, height=self._height, bg=BG, highlightthickness=0, bd=0)
        self._ratio = 0.0
        self.bind("<Configure>", lambda _event: self.set_ratio(self._ratio))

    def set_ratio(self, ratio: float) -> None:
        self._ratio = max(0.0, min(1.0, ratio))
        self.delete("all")
        width = self.winfo_width()
        if width < 4:
            return
        height = self._height
        _round_rect(self, 0, 1, width, height - 1, height / 2, fill="#2a2926", outline="")
        if self._ratio <= 0:
            return
        fill_width = max(height, int(width * self._ratio))
        _round_rect(self, 0, 1, min(fill_width, width), height - 1, height / 2, fill=LINE, outline="")


class _Pill(tk.Canvas):
    def __init__(self, parent, text, fill, fg, font, solid: bool, px, command=None, width=156):
        self._width = px(width)
        self._height = px(44)
        super().__init__(
            parent, width=self._width, height=self._height, bg=BG,
            highlightthickness=0, bd=0, cursor="hand2",
        )
        self._text = text
        self._fill = fill
        self._fg = fg
        self._font = font
        self._solid = solid
        self._command = command
        self._enabled = True
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", lambda _e: self._paint(True))
        self.bind("<Leave>", lambda _e: self._paint(False))
        self._paint(False)

    def configure_command(self, command) -> None:
        self._command = command

    def set_text(self, text: str) -> None:
        self._text = text
        self._paint(False)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._paint(False)

    def _click(self, _event) -> None:
        if self._enabled and self._command:
            self._command()

    def _paint(self, hover: bool) -> None:
        self.delete("all")
        if not self._enabled:
            fill, fg = "#242320", "#6f6b64"
        elif hover and self._solid:
            fill, fg = BUTTON_HOVER, self._fg
        elif hover:
            fill, fg = GHOST_HOVER, self._fg
        else:
            fill, fg = self._fill, self._fg
        _round_rect(
            self, 1, 1, self._width - 1, self._height - 1, self._height // 2,
            fill=fill, outline="" if self._solid or not self._enabled else "#4a4844",
        )
        self.create_text(self._width // 2, self._height // 2, text=self._text, fill=fg, font=self._font)


def _round_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
    radius = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius,
        x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2,
        x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


def _install_files(phase: str) -> str:
    script = "install.ps1" if sys.platform == "win32" else "install.sh"
    cli = installer._default_path()
    skill = Path.home() / ".agents" / "skills" / "douyin-open-cli"
    rows = [
        ("downloading", script),
        ("installing", str(cli)),
        ("installing", str(skill)),
    ]
    current = {"checking": 0, "downloading": 1, "installing": 2, "verifying": 3}.get(phase, 0)
    lines = []
    for step, label in rows:
        step_index = {"downloading": 1, "installing": 2}[step]
        if current > step_index:
            mark = "已完成"
        elif current == step_index:
            mark = "正在安装"
        else:
            mark = "等待"
        lines.append(f"{mark}    {label}")
    if phase == "verifying":
        lines.append(f"正在核对    {cli}")
    return "\n\n".join(lines)


def _display_path(path) -> str:
    text = str(path)
    marker = "\\bin\\"
    if marker in text:
        return text.replace(marker, "\n" + marker, 1)
    return text


def _pick_font(root, names, size):
    families = set(tkfont.families(root))
    for name in names:
        if name in families:
            return (name, size)
    return ("TkDefaultFont", size)


def _use_dark_titlebar(window: tk.Tk) -> None:
    if sys.platform != "win32":
        return
    window.update_idletasks()
    try:
        import ctypes
        hwnd = window.winfo_id()
        parent = ctypes.windll.user32.GetParent(hwnd)
        if parent:
            hwnd = parent
        value = ctypes.c_int(1)
        for attribute in (20, 19):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(value), 4)
    except (AttributeError, OSError):
        return


def _close(root: tk.Tk, running: dict) -> None:
    if running["value"]:
        messagebox.showinfo("抖音运营助手", "请等当前操作结束再关闭窗口。")
        return
    root.destroy()
