"""Command page for the installed Douyin CLI."""

import queue
import shlex
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import cli_commands
import cli_run
import result_view


BG = "#111110"
CARD = "#1c1b19"
LINE = "#d97757"
CREAM = "#f3efe6"
MUTED = "#a39e94"
DIM = "#7d7870"
FIELD = "#262421"


def open_workspace(root, cli_path, fonts, px, running, on_back) -> None:
    from ui import BUTTON, BUTTON_TEXT, GHOST, _Pill

    frame = tk.Frame(root, bg=BG)
    frame.pack(fill="both", expand=True)
    width = min(px(1080), root.winfo_screenwidth() - px(48))
    height = min(px(760), root.winfo_screenheight() - px(96))
    x = max((root.winfo_screenwidth() - width) // 2, 0)
    y = max((root.winfo_screenheight() - height) // 2, 0)
    root.geometry(f"{width}x{height}+{x}+{y}")

    header = tk.Frame(frame, bg=BG)
    header.pack(fill="x", padx=px(28), pady=(px(22), px(8)))
    tk.Frame(header, bg=LINE, width=px(28), height=px(3)).pack(anchor="w")
    titles = tk.Frame(header, bg=BG)
    titles.pack(fill="x", pady=(px(12), 0))
    tk.Label(titles, text="直接使用", bg=BG, fg=CREAM, font=fonts["title"]).pack(side="left")
    back = _Pill(titles, "返回", GHOST, CREAM, fonts["body"], False, px, width=120)
    back.pack(side="right")

    tk.Label(
        frame,
        text="点选命令后填写内容。查询可以直接执行；发布、评论、删除登录等会先请你确认。",
        bg=BG, fg=MUTED, font=fonts["body"], anchor="w",
    ).pack(fill="x", padx=px(28))

    body = tk.Frame(frame, bg=BG)
    body.pack(fill="both", expand=True, padx=px(28), pady=px(16))
    body.grid_columnconfigure(2, weight=1)
    body.grid_rowconfigure(0, weight=1)

    groups = _listbox(body, fonts, 12)
    groups.grid(row=0, column=0, sticky="ns", padx=(0, px(12)))
    commands = _listbox(body, fonts, 16)
    commands.grid(row=0, column=1, sticky="ns", padx=(0, px(16)))

    detail = tk.Frame(body, bg=BG)
    detail.grid(row=0, column=2, sticky="nsew")
    detail.grid_rowconfigure(5, weight=1)
    detail.grid_columnconfigure(0, weight=1)

    heading = tk.StringVar()
    summary = tk.StringVar()
    command_line = tk.StringVar()
    tk.Label(detail, textvariable=heading, bg=BG, fg=CREAM, font=fonts["title"], anchor="w").grid(row=0, column=0, sticky="ew")
    tk.Label(
        detail, textvariable=summary, bg=BG, fg=MUTED, font=fonts["body"],
        anchor="w", justify="left", wraplength=px(560),
    ).grid(row=1, column=0, sticky="ew", pady=(px(6), 0))
    tk.Label(detail, textvariable=command_line, bg=BG, fg=DIM, font=fonts["small"], anchor="w").grid(
        row=2, column=0, sticky="ew", pady=(px(4), px(12))
    )

    form = tk.Frame(detail, bg=BG)
    form.grid(row=3, column=0, sticky="ew")
    buttons = tk.Frame(detail, bg=BG)
    buttons.grid(row=4, column=0, sticky="w", pady=(px(14), px(8)))
    primary = _Pill(buttons, "执行", BUTTON, BUTTON_TEXT, fonts["body"], True, px, width=148)
    primary.pack(side="left")
    secondary = _Pill(buttons, "只预览", GHOST, CREAM, fonts["body"], False, px, width=148)
    secondary.pack(side="left", padx=(px(10), 0))
    stop = _Pill(buttons, "停止", GHOST, CREAM, fonts["body"], False, px, width=108)
    stop.pack(side="left", padx=(px(10), 0))

    output = tk.Text(
        detail, bg="#161513", fg=CREAM, insertbackground=CREAM, relief="flat",
        font=fonts["body"], wrap="word", highlightthickness=0, padx=px(14), pady=px(12),
    )
    output.grid(row=5, column=0, sticky="nsew", pady=(px(8), 0))
    visual = tk.Frame(detail, bg=BG)
    canvas = tk.Canvas(visual, bg=BG, highlightthickness=0, bd=0)
    inner = tk.Frame(canvas, bg=BG)
    window_id = canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.pack(fill="both", expand=True)
    inner.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window_id, width=event.width))

    def _wheel(event) -> None:
        canvas.yview_scroll(int(-event.delta / 120), "units")

    canvas.bind("<Enter>", lambda _event: canvas.bind_all("<MouseWheel>", _wheel))
    canvas.bind("<Leave>", lambda _event: canvas.unbind_all("<MouseWheel>"))

    state = {
        "items": (),
        "readers": [],
        "busy": False,
        "cancel": None,
        "photo": None,
        "events": queue.Queue(),
    }

    def write_output(text: str, image_path: str = "") -> None:
        visual.grid_remove()
        output.grid(row=5, column=0, sticky="nsew", pady=(px(8), 0))
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", text)
        photo = _qr_photo(image_path, px)
        state["photo"] = photo
        if photo is not None:
            output.insert("end", "\n")
            output.image_create("end", image=photo)
        output.configure(state="disabled")
        output.see("1.0")

    def show_visual(blocks) -> None:
        output.grid_remove()
        visual.grid(row=5, column=0, sticky="nsew", pady=(px(8), 0))
        result_view.render(inner, blocks, fonts, px)
        canvas.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.yview_moveto(0)

    def selected() -> cli_commands.Command:
        return state["items"][commands.curselection()[0]]

    def collect() -> dict[str, str]:
        return {flag: reader() for flag, reader in state["readers"]}

    def set_busy(active: bool) -> None:
        state["busy"] = active
        running["value"] = active
        command = selected()
        primary.set_enabled(not active)
        secondary.set_enabled(not active and (command.special == "login" or command.dry_run))
        stop.set_enabled(active)
        back.set_enabled(not active)
        groups.configure(state="disabled" if active else "normal")
        commands.configure(state="disabled" if active else "normal")

    def show_command(command: cli_commands.Command) -> None:
        heading.set(command.title)
        summary.set(command.summary)
        command_line.set("douyin-open-cli " + " ".join(command.argv))
        for child in form.winfo_children():
            child.destroy()
        state["readers"] = []
        for field in command.fields:
            _add_field(form, field, state["readers"], fonts, px)
        if command.special == "login":
            primary.set_text("获取二维码")
            secondary.set_text("我已扫码")
            secondary.pack(side="left", padx=(px(10), 0))
        else:
            primary.set_text("执行")
            secondary.set_text("只预览")
            if command.dry_run:
                secondary.pack(side="left", padx=(px(10), 0))
            else:
                secondary.pack_forget()
        state["photo"] = None
        if command.special == "login":
            write_output("点「获取二维码」，用抖音扫一扫，完成后再点「我已扫码」。")
        else:
            write_output("填写上面的内容后执行。留空的可选项不会传给命令。")
        if not state["busy"]:
            set_busy(False)

    def on_group(_event=None) -> None:
        picked = groups.curselection()
        if not picked:
            return
        items = cli_commands.commands_in(cli_commands.GROUPS[picked[0]][0])
        state["items"] = items
        commands.delete(0, "end")
        for item in items:
            commands.insert("end", item.title)
        if items:
            commands.selection_set(0)
            commands.activate(0)
            show_command(items[0])

    def on_command(_event=None) -> None:
        if commands.curselection() and not state["busy"]:
            show_command(selected())

    def finish_buttons() -> None:
        state["busy"] = False
        running["value"] = False
        if commands.curselection():
            set_busy(False)

    def poll() -> None:
        try:
            while True:
                code, text, image = state["events"].get_nowait()
                finish_buttons()
                if image:
                    write_output("请用抖音扫一扫。扫完后点「我已扫码」。", image)
                else:
                    blocks = result_view.build(text, state.get("command", ""))
                    if blocks:
                        show_visual(blocks)
                    else:
                        prefix = "" if code == 0 else "没有成功。\n\n"
                        write_output(prefix + text)
        except queue.Empty:
            pass
        if frame.winfo_exists() and state["busy"]:
            root.after(150, poll)

    def start(mode: str) -> None:
        if state["busy"] or not commands.curselection():
            return
        command = selected()
        values = collect()
        error = cli_commands.validate(command, values, mode)
        if error:
            write_output(error)
            return
        if cli_commands.needs_confirm(command, values, mode):
            agreed = messagebox.askyesno("抖音运营助手", command.confirm or "确定执行这个操作？")
            if not agreed:
                return
        try:
            args = cli_commands.build_args(command, values, mode)
        except ValueError as exc:
            write_output(str(exc))
            return
        cancel = cli_run.Cancel()
        state["cancel"] = cancel
        state["command"] = command.id
        set_busy(True)
        shown = "douyin-open-cli " + " ".join(shlex.quote(item) for item in args)
        write_output("正在执行\n\n" + shown)

        def worker() -> None:
            try:
                code, text = cli_run.run_command(Path(cli_path), args, command.timeout, cancel)
                image = cli_run.qr_image_path(text) if command.special == "login" and mode == "begin" else ""
            except Exception as exc:
                state["events"].put((1, str(exc), ""))
            else:
                state["events"].put((code, text, image))

        threading.Thread(target=worker, daemon=True).start()
        root.after(150, poll)

    def leave() -> None:
        if state["busy"]:
            messagebox.showinfo("抖音运营助手", "请等当前操作结束，或先点停止。")
            return
        frame.destroy()
        on_back()

    for _group, title in cli_commands.GROUPS:
        groups.insert("end", title)
    groups.selection_set(0)
    groups.bind("<<ListboxSelect>>", on_group)
    commands.bind("<<ListboxSelect>>", on_command)
    primary.configure_command(lambda: start("begin" if selected().special == "login" else "run"))
    secondary.configure_command(lambda: start("complete" if selected().special == "login" else "preview"))
    stop.configure_command(lambda: state["cancel"].stop() if state["cancel"] else None)
    back.configure_command(leave)
    on_group()


def _qr_photo(path: str, px):
    if not path or not Path(path).is_file():
        return None
    try:
        image = tk.PhotoImage(file=path)
    except tk.TclError:
        return None
    target = px(320)
    width = image.width()
    if width > target:
        image = image.subsample(max(width // target, 1), max(width // target, 1))
    elif width * 2 <= target:
        image = image.zoom(max(target // width, 1), max(target // width, 1))
    return image


def _listbox(parent, fonts, width: int) -> tk.Listbox:
    return tk.Listbox(
        parent, width=width, bg=CARD, fg=CREAM, selectbackground=LINE, selectforeground="#1a1916",
        activestyle="none", highlightthickness=0, bd=0, relief="flat", exportselection=False,
        font=fonts["body"],
    )


def _add_field(form, field: cli_commands.Field, readers: list, fonts, px) -> None:
    row = tk.Frame(form, bg=BG)
    row.pack(fill="x", pady=(0, px(8)))
    if field.kind == "check":
        variable = tk.IntVar(value=1 if field.default == "1" else 0)
        tk.Checkbutton(
            row, text=field.label, variable=variable, bg=BG, fg=CREAM, selectcolor=FIELD,
            activebackground=BG, activeforeground=CREAM, font=fonts["body"], anchor="w",
        ).pack(anchor="w")
        readers.append((field.flag, lambda variable=variable: "1" if variable.get() else "0"))
        return
    tk.Label(row, text=field.label, bg=BG, fg=MUTED, font=fonts["small"], anchor="w").pack(fill="x")
    if field.kind == "choice":
        labels = [label for label, _value in field.choices]
        mapping = {label: value for label, value in field.choices}
        current = next((label for label, value in field.choices if value == field.default), labels[0])
        variable = tk.StringVar(value=current)
        menu = tk.OptionMenu(row, variable, *labels)
        menu.configure(
            bg=CARD, fg=CREAM, activebackground="#35332f", activeforeground=CREAM,
            highlightthickness=0, relief="flat", font=fonts["body"], anchor="w",
        )
        menu["menu"].configure(bg=CARD, fg=CREAM, activebackground=LINE, activeforeground="#1a1916", font=fonts["body"])
        menu.pack(anchor="w", pady=(px(4), 0))
        readers.append((field.flag, lambda variable=variable, mapping=mapping: mapping[variable.get()]))
        return
    if field.kind == "lines":
        text = tk.Text(
            row, height=3, bg=FIELD, fg=CREAM, insertbackground=CREAM, relief="flat",
            font=fonts["body"], highlightthickness=1, highlightbackground="#34322e", highlightcolor=LINE, wrap="word",
        )
        text.pack(fill="x", pady=(px(4), 0))
        readers.append((field.flag, lambda text=text: text.get("1.0", "end-1c").strip()))
        return
    variable = tk.StringVar()
    line = tk.Frame(row, bg=BG)
    line.pack(fill="x", pady=(px(4), 0))
    entry = tk.Entry(
        line, textvariable=variable, bg=FIELD, fg=CREAM, insertbackground=CREAM, relief="flat",
        font=fonts["body"], highlightthickness=1, highlightbackground="#34322e", highlightcolor=LINE,
    )
    entry.pack(side="left", fill="x", expand=True, ipady=px(4))
    if field.kind == "file":
        def browse(variable=variable, field=field) -> None:
            picked = filedialog.askopenfilename(
                parent=row.winfo_toplevel(),
                filetypes=field.filetypes or (("所有文件", "*.*"),),
            )
            if picked:
                variable.set(picked)
        tk.Button(
            line, text="选择", command=browse, bg=CARD, fg=CREAM, activebackground="#35332f",
            activeforeground=CREAM, relief="flat", font=fonts["small"], padx=px(10),
        ).pack(side="left", padx=(px(8), 0))
    readers.append((field.flag, lambda variable=variable: variable.get().strip()))
