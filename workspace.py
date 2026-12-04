"""Command page for the installed Douyin CLI."""

import queue
import shlex
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk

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
    body.grid_columnconfigure(0, weight=0, minsize=px(112))
    body.grid_columnconfigure(1, weight=0, minsize=px(148))
    body.grid_columnconfigure(2, weight=1)
    body.grid_rowconfigure(0, weight=1)

    group_wrap, groups = _scrolling_list(body, fonts, px)
    group_wrap.grid(row=0, column=0, sticky="nsew", padx=(0, px(12)))
    command_wrap, commands = _scrolling_list(body, fonts, px)
    command_wrap.grid(row=0, column=1, sticky="nsew", padx=(0, px(16)))

    detail = tk.Frame(body, bg=BG)
    detail.grid(row=0, column=2, sticky="nsew")
    detail.grid_rowconfigure(0, weight=1)
    detail.grid_columnconfigure(0, weight=1)

    page_canvas = tk.Canvas(detail, bg=BG, highlightthickness=0, bd=0)
    page_bar = tk.Scrollbar(
        detail, command=page_canvas.yview, bg=CARD, troughcolor=BG, activebackground=LINE, width=max(px(10), 8),
    )
    page_canvas.configure(yscrollcommand=page_bar.set)
    page_canvas.grid(row=0, column=0, sticky="nsew")
    page = tk.Frame(page_canvas, bg=BG)
    page_window = page_canvas.create_window((0, 0), window=page, anchor="nw")

    heading = tk.StringVar()
    summary = tk.StringVar()
    command_line = tk.StringVar()
    tk.Label(page, textvariable=heading, bg=BG, fg=CREAM, font=fonts["title"], anchor="w").pack(fill="x")
    tk.Label(
        page, textvariable=summary, bg=BG, fg=MUTED, font=fonts["body"],
        anchor="w", justify="left", wraplength=px(640),
    ).pack(fill="x", pady=(px(6), 0))
    tk.Label(page, textvariable=command_line, bg=BG, fg=DIM, font=fonts["small"], anchor="w").pack(
        fill="x", pady=(px(4), px(12))
    )

    form = tk.Frame(page, bg=BG)
    form.pack(fill="x")
    buttons = tk.Frame(page, bg=BG)
    buttons.pack(anchor="w", pady=(px(14), px(8)))
    primary = _Pill(buttons, "执行", BUTTON, BUTTON_TEXT, fonts["body"], True, px, width=148)
    primary.pack(side="left")
    secondary = _Pill(buttons, "只预览", GHOST, CREAM, fonts["body"], False, px, width=148)
    secondary.pack(side="left", padx=(px(10), 0))
    stop = _Pill(buttons, "停止", GHOST, CREAM, fonts["body"], False, px, width=108)
    stop.pack(side="left", padx=(px(10), 0))

    output = tk.Text(
        page, height=12, bg="#161513", fg=CREAM, insertbackground=CREAM, relief="flat",
        font=fonts["body"], wrap="word", highlightthickness=0, padx=px(14), pady=px(12),
    )
    results = tk.Frame(page, bg=BG)

    def _wheel_page(event):
        current = event.widget
        while current is not None and current != page_canvas:
            if isinstance(current, (ttk.Treeview, tk.Text)):
                first, last = current.yview()
                if last - first < 0.995:
                    current.yview_scroll(_wheel_units(event), "units")
                    return "break"
                break
            current = getattr(current, "master", None)
        page_canvas.yview_scroll(_wheel_units(event), "units")
        return "break"

    def _bind_page_wheel(widget) -> None:
        widget.bind("<MouseWheel>", _wheel_page)
        widget.bind("<Button-4>", _wheel_page)
        widget.bind("<Button-5>", _wheel_page)
        for child in widget.winfo_children():
            _bind_page_wheel(child)

    state = {
        "items": (),
        "readers": [],
        "busy": False,
        "cancel": None,
        "photo": None,
        "events": queue.Queue(),
    }

    def write_output(text: str, image_path: str = "") -> None:
        results.pack_forget()
        for child in results.winfo_children():
            child.destroy()
        output.pack(fill="x", pady=(px(8), 0))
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
        _bind_page_wheel(output)
        root.after_idle(_sync_page)

    def show_visual(blocks) -> None:
        output.pack_forget()
        results.pack(fill="x", pady=(px(8), px(16)))
        result_view.render(results, blocks, fonts, px)
        _bind_page_wheel(results)
        root.after_idle(_reveal_results)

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
        _bind_page_wheel(form)
        root.after_idle(_sync_page)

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
        _fit_lists()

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

    def _fit_lists(_event=None) -> None:
        if state.get("fitting"):
            return
        state["fitting"] = True
        ready = False
        try:
            measure = tkfont.Font(font=fonts["body"])
            line = max(measure.metrics("linespace"), 1)
            char = max(measure.measure("0"), 1)
            ready = True
            for wrap, box in ((group_wrap, groups), (command_wrap, commands)):
                if wrap.winfo_height() < line:
                    ready = False
                    continue
                rows = max(wrap.winfo_height() // line, 6)
                content = 8
                for item in box.get(0, "end"):
                    content = max(content, (measure.measure(item) + px(16)) // char + 1)
                if int(box.cget("height")) != rows or int(box.cget("width")) != content:
                    box.configure(height=rows, width=content)
        finally:
            state["fitting"] = False
        if ready:
            state["fit_tries"] = 0
        elif state.get("fit_tries", 0) < 20:
            state["fit_tries"] = state.get("fit_tries", 0) + 1
            root.after(50, _fit_lists)

    def _sync_page(_event=None) -> None:
        if state.get("syncing"):
            return
        state["syncing"] = True
        try:
            page.update_idletasks()
            page_canvas.itemconfigure(page_window, width=max(page_canvas.winfo_width(), 1))
            page_canvas.configure(scrollregion=page_canvas.bbox("all") or (0, 0, 0, 0))
            overflow = page.winfo_reqheight() > page_canvas.winfo_height() + 2
            if overflow and not page_bar.winfo_ismapped():
                page_bar.grid(row=0, column=1, sticky="ns")
            elif not overflow and page_bar.winfo_ismapped():
                page_bar.grid_remove()
        finally:
            state["syncing"] = False

    def _reveal_results() -> None:
        _sync_page()
        total = max(page.winfo_reqheight(), 1)
        if total <= page_canvas.winfo_height() + 2:
            page_canvas.yview_moveto(0)
        else:
            page_canvas.yview_moveto(min(results.winfo_y() / total, 1))

    body.bind("<Configure>", _fit_lists)
    page.bind("<Configure>", _sync_page)
    page_canvas.bind("<Configure>", _sync_page)
    _bind_page_wheel(page_canvas)
    _bind_page_wheel(page)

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
    root.after_idle(_fit_lists)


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


def _scrolling_list(parent, fonts, px):
    wrap = tk.Frame(parent, bg=CARD)
    box = tk.Listbox(
        wrap, bg=CARD, fg=CREAM, selectbackground=LINE, selectforeground="#1a1916",
        activestyle="none", highlightthickness=0, bd=0, relief="flat", exportselection=False,
        font=fonts["body"],
    )
    bar = tk.Scrollbar(wrap, command=box.yview, bg=CARD, troughcolor=BG, activebackground=LINE, width=max(px(10), 8))

    def show_bar(first, last) -> None:
        bar.set(first, last)
        if float(last) - float(first) >= 0.999:
            bar.pack_forget()
        elif not bar.winfo_ismapped():
            bar.pack(side="right", fill="y")

    box.configure(yscrollcommand=show_bar)
    box.pack(side="left", fill="both", expand=True)

    def wheel(event, target=box):
        target.yview_scroll(_wheel_units(event), "units")
        return "break"

    box.bind("<MouseWheel>", wheel)
    box.bind("<Button-4>", wheel)
    box.bind("<Button-5>", wheel)
    return wrap, box


def _wheel_units(event) -> int:
    if getattr(event, "num", None) == 4:
        return -3
    if getattr(event, "num", None) == 5:
        return 3
    return int(-event.delta / 120) or (-1 if event.delta > 0 else 1)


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
