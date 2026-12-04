"""Turn Douyin CLI JSON into cards and tables."""

import json
from datetime import datetime
from typing import NamedTuple

import tkinter as tk
from tkinter import font as tkfont, ttk


class Block(NamedTuple):
    kind: str
    title: str
    columns: tuple[str, ...]
    rows: tuple


LABELS = {
    "logged_in": "登录状态",
    "credential_status": "票据状态",
    "open_id": "OpenID",
    "expires_at": "到期时间",
    "token_expired": "令牌已过期",
    "credentials_missing": "没有票据",
    "token_missing": "没有令牌",
    "scope_insufficient": "权限不足",
    "missing_scopes": "缺少的权限",
    "scope_metadata_missing": "权限记录缺失",
    "reauthorization_required": "需要重新授权",
    "required_scopes": "需要的权限",
    "requested_scopes": "申请过的权限",
    "scope_verification": "权限核对",
    "status": "状态",
    "reused": "沿用了原登录",
    "retry_after_seconds": "建议等待秒数",
    "verification_url": "登录链接",
    "nickname": "昵称",
    "nick_name": "昵称",
    "signature": "签名",
    "unique_id": "抖音号",
    "short_id": "短号",
    "title": "标题",
    "desc": "文案",
    "text": "内容",
    "content": "内容",
    "aweme_id": "作品编号",
    "item_id": "作品编号",
    "video_id": "作品编号",
    "comment_id": "评论编号",
    "create_time": "时间",
    "digg_count": "点赞",
    "comment_count": "评论",
    "share_count": "分享",
    "play_count": "播放",
    "collect_count": "收藏",
    "follower_count": "粉丝",
    "following_count": "关注",
    "cursor": "下一页位置",
    "has_more": "还有更多",
    "HasMore": "还有更多",
    "search_id": "搜索编号",
    "total": "总数",
    "list": "列表",
    "business_data": "搜索结果",
    "aweme_list": "作品",
    "OnlineConfigKey": "人设编号",
    "OnlineProfile": "在线人设",
    "BizId": "场景",
    "BizIdList": "已开通场景",
    "ExternalBizIdList": "自建服务的场景",
    "Active": "开通状态",
    "IsDouyinCLIExternalBizId": "服务方式",
    "Changed": "是否发生切换",
    "agreed": "已同意协议",
    "record_text": "录音文案",
    "preview_text": "试听文案",
    "generate_status": "生成状态",
    "has_avatar_voice": "已有音色",
    "resource_path": "资源位置",
    "tos_object_key": "本次资源",
    "audio_url": "试听地址",
    "Exists": "已有代码包",
    "TemplateCodeURL": "模板地址",
    "TemplateCodeURLExpiresAt": "模板到期",
    "CodeArtifactURL": "代码包地址",
    "CodeArtifactSHA256": "代码包校验",
    "CodeArtifactURLExpiresAt": "代码包到期",
    "TeamCode": "团队编号",
    "Publish": "发布",
    "Status": "状态",
    "Message": "说明",
    "Version": "版本",
    "ReleaseID": "发布编号",
    "Error": "错误",
    "code": "错误编号",
    "message": "说明",
    "retryable": "可以稍后重试",
    "retry_after_ms": "建议等待毫秒",
    "BaseResp": "接口状态",
    "StatusCode": "状态码",
    "StatusMessage": "状态说明",
    "err_no": "错误码",
    "logid": "日志编号",
    "log_id": "日志编号",
    "error_code": "错误码",
    "share_url": "链接",
    "cover": "封面",
}

LIST_TITLES = {
    "aweme_list": "作品",
    "video_list": "作品",
    "comments": "评论",
    "comment_list": "评论",
    "user_list": "用户",
    "users": "用户",
    "business_data": "搜索结果",
    "list": "列表",
    "items": "列表",
    "result": "结果",
}

COMMAND_TITLES = {
    "auth-status": "登录状态",
    "auth-logout": "退出登录",
    "video-list": "作品",
    "video-get": "作品",
    "video-text": "文案",
    "video-parse": "文案",
    "comment-list": "评论",
    "comment-reply-list": "回复",
    "user-profile": "资料",
    "user-follower-count": "粉丝",
    "user-likes": "喜欢",
    "user-favorites": "收藏",
    "user-following": "关注",
    "user-mutuals": "互相关注",
    "history-video": "观看记录",
    "history-live": "直播记录",
    "history-comment": "评论记录",
    "history-search": "搜索记录",
    "avatar-biz-list": "已开通场景",
    "avatar-profile-get": "在线人设",
    "avatar-voice-query": "音色",
    "avatar-voice-config": "录音文案",
    "search-all": "搜索结果",
    "search-video": "搜索结果",
    "search-image-text": "搜索结果",
    "search-users": "用户",
    "high-code-avatar-get": "代码包",
    "high-code-avatar-publish-status": "发布进度",
}

_PREFERRED = (
    "title", "desc", "text", "content", "nickname", "signature", "unique_id",
    "aweme_id", "item_id", "video_id", "comment_id", "create_time",
    "digg_count", "comment_count", "share_count", "play_count", "collect_count", "follower_count",
)
_HIDDEN = {
    "access_token", "refresh_token", "id_token", "client_secret", "token", "private_key",
    "voice_id", "voice_ids", "voice_type", "http_responses", "schema_version", "qr_image_path",
    "raw", "curl", "cover_width", "cover_height", "width", "height",
}
_BIZ = {
    "comment": "评论",
    "format": "AI 聊天",
    "im_doppe_single_chat": "私聊",
    "im_group_chat": "群聊",
}
_TIME_KEYS = {
    "create_time", "expires_at", "maxtime", "mintime", "start_time", "end_time", "update_time",
    "templatecodeurlexpiresat", "codeartifacturlexpiresat",
}
_BG = "#111110"
_CARD = "#1c1b19"
_CREAM = "#f3efe6"
_MUTED = "#a39e94"
_LINE = "#d97757"


def build(text: str, command_id: str = "") -> list[Block] | None:
    payload = _extract_object(text)
    if payload is None:
        return None
    blocks: list[Block] = []
    note = _status_note(payload)
    if note:
        blocks.append(Block("note", note, (), ()))
    error = payload.get("error")
    if isinstance(error, dict):
        card = _card("原因", error)
        if card is not None:
            blocks.append(card)
    data = payload.get("data") if "data" in payload or "ok" in payload else payload
    data = _unwrap(data)
    if data not in (None, "", {}, []):
        blocks.extend(_blocks_for("结果", data))
    if not blocks:
        return None
    title = COMMAND_TITLES.get(command_id)
    if title:
        solo = len([block for block in blocks if block.kind != "note"]) == 1
        blocks = [_retitle(block, title, solo) for block in blocks]
    return blocks


def render(parent: tk.Frame, blocks: list[Block], fonts, px) -> None:
    for child in parent.winfo_children():
        child.destroy()
    _style_table(px)
    for block in blocks:
        if block.kind == "note":
            tk.Label(
                parent, text=block.title, bg=_BG, fg=_CREAM, font=fonts["body"], anchor="w", justify="left",
            ).pack(fill="x", pady=(0, px(10)))
        elif block.kind == "card":
            _render_card(parent, block, fonts, px)
        elif block.kind == "table":
            _render_table(parent, block, fonts, px)


def _extract_object(text: str):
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


def _unwrap(data):
    if isinstance(data, dict) and "err_no" in data and isinstance(data.get("data"), (dict, list)):
        return data["data"]
    return data


def _status_note(payload: dict) -> str:
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    if str(data.get("status", "")).lower() == "pending":
        return "还在等待确认"
    if payload.get("ok") is False:
        return "没有成功"
    if payload.get("ok") is True:
        return "完成"
    return ""


def _blocks_for(name: str, value) -> list[Block]:
    if isinstance(value, list):
        table = _table(name, value)
        return [table] if table is not None else []
    if not isinstance(value, dict):
        text = _format(name, value)
        return [Block("card", _label(name), (), (( _label(name), text),))] if text else []
    blocks: list[Block] = []
    scalars: list[tuple[str, str]] = []
    for key, item in value.items():
        if _hidden(key) or item == "已隐藏":
            continue
        if isinstance(item, dict):
            nested = _card(_label(key), item)
            if nested is not None:
                blocks.append(nested)
            continue
        if isinstance(item, list) and item and all(isinstance(entry, dict) for entry in item):
            table = _table(key, item)
            if table is not None:
                blocks.append(table)
            continue
        text = _format(key, item)
        if text:
            scalars.append((_label(key), text))
    if scalars:
        blocks.insert(0, Block("card", _label(name) if name != "结果" else "结果", (), tuple(scalars[:20])))
    return blocks


def _card(title: str, value: dict) -> Block | None:
    rows = []
    for key, item in value.items():
        if _hidden(key) or isinstance(item, (dict, list)) or item == "已隐藏":
            continue
        text = _format(key, item)
        if text:
            rows.append((_label(key), text))
    if not rows:
        return None
    return Block("card", title, (), tuple(rows[:20]))


def _table(name: str, items: list) -> Block | None:
    projected = [project for item in items if isinstance(item, dict) and (project := _project(item))]
    if not projected:
        return Block("note", f"{_list_title(name)}：没有记录", (), ())
    columns: list[str] = []
    for key in _PREFERRED:
        if any(key in row for row in projected):
            columns.append(key)
    if len(columns) < 4:
        for row in projected:
            for key in row:
                if key not in columns and key in LABELS:
                    columns.append(key)
                if len(columns) == 6:
                    break
            if len(columns) == 6:
                break
    shown = projected[:30]
    records = [tuple(_format(key, row.get(key, "")) for key in columns) for row in shown]
    title = _list_title(name)
    if len(items) > len(shown):
        title = f"{title}  前 {len(shown)} 条"
    else:
        title = f"{title}  共 {len(projected)} 条"
    return Block("table", title, tuple(_label(key) for key in columns), tuple(records))


def _project(item: dict) -> dict:
    source = _row_source(item)
    flat = {}
    for key, value in source.items():
        if _hidden(key):
            continue
        if isinstance(value, dict):
            if key.lower() in {"author", "user", "owner", "user_info"}:
                name = value.get("nickname") or value.get("nick_name") or value.get("unique_id")
                if name:
                    flat["nickname"] = name
            elif key.lower() in {"statistics", "stats"}:
                for stat in ("digg_count", "comment_count", "share_count", "play_count", "collect_count"):
                    if stat in value and not _hidden(stat):
                        flat[stat] = value[stat]
        elif not isinstance(value, list):
            flat[key] = value
    return flat


def _row_source(item: dict) -> dict:
    for key in ("aweme_info", "aweme", "comment", "user_info"):
        inner = item.get(key)
        if isinstance(inner, dict):
            return inner
    data = item.get("data")
    if isinstance(data, dict):
        return _row_source(data)
    return item


def _format(key: str, value) -> str:
    if value is None or value == "":
        return ""
    if isinstance(value, bool) or key in {"logged_in", "token_expired", "has_more", "HasMore", "agreed", "has_avatar_voice", "Exists", "Active", "Changed", "reused"}:
        if key == "logged_in":
            return "已登录" if value else "未登录"
        if key == "token_expired":
            return "已过期" if value else "未过期"
        if key == "IsDouyinCLIExternalBizId":
            return "自建 Agent" if value else "抖音内部服务"
        if key == "Active":
            return "已开通" if value else "未开通"
        if key == "Changed":
            return "已切换" if value else "原本就是这种方式"
        if key in {"has_more", "HasMore"}:
            return "还有" if value else "没有了"
        if isinstance(value, bool):
            return "是" if value else "否"
    if key == "generate_status":
        return {0: "未开始", 1: "正在生成", 2: "已生成"}.get(value, str(value))
    if key == "Status":
        return {"DEPLOYED": "已部署", "DEPLOYING": "部署中", "FAILED": "失败"}.get(str(value), str(value))
    if key in {"BizId", "biz_id"} and str(value) in _BIZ:
        return _BIZ[str(value)]
    if isinstance(value, list):
        parts = [_BIZ.get(str(item), str(item)) for item in value if item not in (None, "")]
        return "、".join(parts)
    if key == "StatusCode" and value == 0:
        return "成功"
    if _is_time(key, value):
        return _clock(value)
    text = str(value).strip()
    if len(text) > 160:
        return text[:157] + "..."
    return text


def _is_time(key: str, value) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    return key.lower() in _TIME_KEYS or key.lower().endswith("_time")


def _clock(value) -> str:
    stamp = float(value)
    if stamp > 10_000_000_000:
        stamp /= 1000
    try:
        return datetime.fromtimestamp(stamp).strftime("%Y-%m-%d %H:%M")
    except (OverflowError, OSError, ValueError):
        return str(value)


def _label(key: str) -> str:
    return LABELS.get(key, key)


def _list_title(key: str) -> str:
    return LIST_TITLES.get(key, _label(key))


def _hidden(key: str) -> bool:
    return str(key).lower() in _HIDDEN or str(key).startswith("_")


def _retitle(block: Block, title: str, solo: bool) -> Block:
    if block.kind == "note":
        return block
    base = block.title.split("  ", 1)[0]
    if block.kind == "table" and base in {"列表", "结果"}:
        suffix = block.title.split("  ", 1)[1] if "  " in block.title else ""
        return block._replace(title=f"{title}  {suffix}".strip())
    if block.kind == "card" and block.title == "结果":
        return block._replace(title=title if solo else "概况")
    return block


_styled = False


def _style_table(px) -> None:
    global _styled
    style = ttk.Style()
    if not _styled and "clam" in style.theme_names():
        style.theme_use("clam")
        _styled = True
    style.configure(
        "Douyin.Treeview",
        background=_CARD, fieldbackground=_CARD, foreground=_CREAM,
        borderwidth=0, relief="flat", rowheight=max(px(28), 24),
        bordercolor=_CARD, lightcolor=_CARD, darkcolor=_CARD,
    )
    style.configure(
        "Douyin.Treeview.Heading",
        background="#2a2926", foreground=_MUTED, borderwidth=0, relief="flat",
    )
    style.map("Douyin.Treeview", background=[("selected", _LINE)], foreground=[("selected", "#1a1916")])


def _render_card(parent, block: Block, fonts, px) -> None:
    card = tk.Frame(parent, bg=_CARD, padx=px(16), pady=px(12))
    card.pack(fill="x", pady=(0, px(12)))
    tk.Label(card, text=block.title, bg=_CARD, fg=_MUTED, font=fonts["small"], anchor="w").pack(fill="x")
    for label, value in block.rows:
        line = tk.Frame(card, bg=_CARD)
        line.pack(fill="x", pady=(px(6), 0))
        tk.Label(line, text=label, bg=_CARD, fg=_MUTED, font=fonts["small"], width=12, anchor="w").pack(side="left")
        tk.Label(
            line, text=value, bg=_CARD, fg=_CREAM, font=fonts["body"], anchor="w", justify="left", wraplength=px(420),
        ).pack(side="left", fill="x", expand=True)


def _render_table(parent, block: Block, fonts, px) -> None:
    tk.Label(parent, text=block.title, bg=_BG, fg=_MUTED, font=fonts["small"], anchor="w").pack(fill="x", pady=(0, px(6)))
    holder = tk.Frame(parent, bg=_BG)
    holder.pack(fill="both", expand=True, pady=(0, px(12)))
    holder.grid_columnconfigure(0, weight=1)
    holder.grid_rowconfigure(0, weight=1)
    columns = [f"c{index}" for index in range(len(block.columns))]
    table = ttk.Treeview(
        holder, columns=columns, show="headings", style="Douyin.Treeview",
        height=max(min(len(block.rows), 20), 1),
    )
    ybar = tk.Scrollbar(holder, command=table.yview, bg=_CARD, troughcolor=_BG, activebackground=_LINE, width=max(px(10), 8))
    xbar = tk.Scrollbar(
        holder, orient="horizontal", command=table.xview, bg=_CARD, troughcolor=_BG, activebackground=_LINE, width=max(px(10), 8),
    )
    table.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
    measure = tkfont.Font(font=fonts["body"])
    for index, (column, heading) in enumerate(zip(columns, block.columns)):
        width = measure.measure(heading) + px(28)
        for record in block.rows[:8]:
            width = max(width, measure.measure(str(record[index])) + px(20))
        width = min(max(width, px(88)), px(320))
        table.heading(column, text=heading)
        table.column(column, width=width, minwidth=px(72), anchor="w", stretch=index == 0)
    for record in block.rows:
        table.insert("", "end", values=record)
    table.grid(row=0, column=0, sticky="nsew")
    ybar.grid(row=0, column=1, sticky="ns")
    xbar.grid(row=1, column=0, sticky="ew")
