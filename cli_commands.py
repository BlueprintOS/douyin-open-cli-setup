"""Desktop catalog of the installed Douyin CLI commands."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    flag: str
    label: str
    kind: str = "text"
    required: bool = False
    choices: tuple[tuple[str, str], ...] = ()
    default: str = ""
    file_at: bool = False
    always: bool = False
    filetypes: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Command:
    id: str
    group: str
    title: str
    summary: str
    argv: tuple[str, ...]
    fields: tuple[Field, ...] = ()
    write: bool = False
    dry_run: bool = False
    special: str = ""
    confirm: str = ""
    timeout: int = 120


GROUPS = (
    ("auth", "账号"),
    ("video", "作品"),
    ("search", "搜索"),
    ("comment", "评论"),
    ("user", "用户"),
    ("history", "记录"),
    ("avatar", "分身"),
    ("agent", "自建"),
    ("self", "更新"),
)

_VIDEO = (("视频", "*.mp4 *.mov *.mkv"), ("所有文件", "*.*"))
_IMAGE = (("图片", "*.jpg *.jpeg *.png *.webp"), ("所有文件", "*.*"))
_AUDIO = (("音频", "*.m4a *.mp3 *.wav"), ("所有文件", "*.*"))
_ZIP = (("压缩包", "*.zip"), ("所有文件", "*.*"))
_BIZ = (
    ("评论", "comment"),
    ("AI 聊天", "format"),
    ("私聊", "im_doppe_single_chat"),
    ("群聊", "im_group_chat"),
)
_SERVICE = (("抖音内部服务", "false"), ("自建 Agent", "true"))
_SORT = (("综合相关", "0"), ("点赞最多", "1"), ("最新发布", "2"))
_WHEN = (("不限时间", "0"), ("一天内", "1"), ("七天内", "7"), ("半年内", "180"))
_DURATION = (
    ("不限时长", ""),
    ("一分钟内", "0"),
    ("一到五分钟", "1~5"),
    ("五分钟以上", "5~10000"),
)
_FORMAT = (("m4a", "m4a"), ("mp3", "mp3"), ("wav", "wav"))


def _command(group, title, summary, argv, fields=(), **kwargs) -> Command:
    return Command(
        id="-".join(argv) if argv else kwargs.get("special", group),
        group=group,
        title=title,
        summary=summary,
        argv=tuple(argv),
        fields=tuple(fields),
        **kwargs,
    )


def _count(label="条数，可留空") -> Field:
    return Field("--count", label, "int")


def _keyword() -> Field:
    return Field("--keyword", "关键词", required=True)


def _page() -> tuple[Field, Field]:
    return (
        Field("--cursor", "下一页位置，可留空", "int"),
        Field("--search-id", "继续翻页时的搜索编号，可留空"),
    )


def _search(name, title, extra=()) -> Command:
    fields = [_keyword(), _count("每页条数，可留空"), Field("--sort-type", "排序", "choice", choices=_SORT, default="0")]
    fields.extend(extra)
    fields.extend(_page())
    return _command(
        "search", title, "按关键词搜索，结果由当前授权决定。",
        ("search", name), fields, dry_run=True,
    )


COMMANDS = (
    _command(
        "auth", "扫码登录", "用抖音扫一扫完成授权。只会向当前窗口展示二维码。",
        ("auth", "login"),
        (Field("--force", "重新获取二维码", "check"),),
        special="login", timeout=90,
    ),
    _command("auth", "登录状态", "查看当前是否已登录、是否需要重新授权。", ("auth", "status")),
    _command(
        "auth", "退出登录", "退出并删除这台电脑上保存的登录状态。",
        ("auth", "logout"), write=True, confirm="即将退出登录，并删除这台电脑上保存的登录状态。",
    ),
    _command(
        "video", "我的作品", "查看已发布的作品。",
        ("video", "list"), (_count(), Field("--type", "类型，可留空")), dry_run=True,
    ),
    _command(
        "video", "作品详情", "按作品编号查看详情。",
        ("video", "get"), (Field("--video-id", "作品编号", "int", required=True),), dry_run=True,
    ),
    _command(
        "video", "作品文案", "读取作品里的文字。",
        ("video", "text"), (Field("--video-id", "作品编号", "int", required=True),), dry_run=True,
    ),
    _command(
        "video", "解析文案", "和「作品文案」使用同一个接口。",
        ("video", "parse"), (Field("--video-id", "作品编号", "int", required=True),), dry_run=True,
    ),
    _command(
        "video", "上传视频", "把本地视频上传到抖音，先不发布。",
        ("video", "upload"),
        (Field("--file", "视频文件", "file", required=True, filetypes=_VIDEO),),
        write=True, dry_run=True, confirm="即将上传这个视频。", timeout=600,
    ),
    _command(
        "video", "上传封面", "上传一张图片，用作视频封面。",
        ("video", "upload-image"),
        (Field("--file", "图片文件", "file", required=True, filetypes=_IMAGE),),
        write=True, dry_run=True, confirm="即将上传这张封面。", timeout=300,
    ),
    _command(
        "video", "投稿", "发布一条视频。可以选本地文件，或填写已经上传得到的编号。",
        ("video", "publish"),
        (
            Field("--title", "标题", required=True),
            Field("--file", "视频文件，和编号二选一", "file", filetypes=_VIDEO),
            Field("--video-id", "已上传的视频编号，和文件二选一"),
        ),
        write=True, dry_run=True, confirm="即将按页面上的标题和文件投稿。", timeout=600,
    ),
    _search("all", "综合搜索", (
        Field("--publish-time", "发布时间", "choice", choices=_WHEN, default="0"),
        Field("--duration", "时长", "choice", choices=_DURATION),
    )),
    _search("video", "视频搜索", (
        Field("--publish-time", "发布时间", "choice", choices=_WHEN, default="0"),
    )),
    _search("image-text", "图文搜索"),
    _command(
        "search", "用户搜索", "按关键词搜索用户。",
        ("search", "users"),
        (_keyword(), _count("每页条数，可留空"), Field("--filter", "筛选，可留空"), *_page()),
        dry_run=True,
    ),
    _command(
        "search", "以图搜索", "用一张本地图片搜索。",
        ("search", "vision"),
        (
            Field("--image", "图片", "file", required=True, filetypes=_IMAGE),
            Field("--device-context", "设备信息 JSON，可留空", "lines"),
        ),
        write=True, dry_run=True, confirm="即将用这张图片搜索。", timeout=180,
    ),
    _command(
        "comment", "查看评论", "查看某个作品下的评论。",
        ("comment", "list"),
        (
            Field("--video-id", "作品编号", required=True),
            Field("--page-size", "每页条数，可留空", "int"),
            Field("--page-token", "下一页位置，可留空"),
        ),
        dry_run=True,
    ),
    _command(
        "comment", "查看回复", "查看某条评论下的回复。",
        ("comment", "reply-list"),
        (
            Field("--video-id", "作品编号", required=True),
            Field("--comment-id", "评论编号", required=True),
            Field("--page-size", "每页条数，可留空", "int"),
            Field("--page-token", "下一页位置，可留空"),
        ),
        dry_run=True,
    ),
    _command(
        "comment", "发表评论", "给作品写一条评论。",
        ("comment", "create"),
        (Field("--video-id", "作品编号", required=True), Field("--text", "评论内容", "lines", required=True)),
        write=True, dry_run=True, confirm="即将发表这条评论。",
    ),
    _command(
        "comment", "回复评论", "回复某一条评论。",
        ("comment", "reply"),
        (
            Field("--video-id", "作品编号", required=True),
            Field("--comment-id", "评论编号", required=True),
            Field("--text", "回复内容", "lines", required=True),
        ),
        write=True, dry_run=True, confirm="即将发送这条回复。",
    ),
    _command("user", "我的资料", "查看当前授权账号的资料。", ("user", "profile"), dry_run=True),
    _command("user", "粉丝数", "查看当前公开粉丝数。", ("user", "follower-count"), dry_run=True),
    _command("user", "喜欢", "查看喜欢过的作品。", ("user", "likes"), (_count(),), dry_run=True),
    _command("user", "收藏", "查看收藏的作品。", ("user", "favorites"), (_count(),), dry_run=True),
    _command("user", "关注", "查看关注列表。", ("user", "following"), (_count(),), dry_run=True),
    _command(
        "user", "互相关注", "查看互相关注的用户。",
        ("user", "mutuals"), (_count(), Field("--offset", "起始位置，可留空", "int")), dry_run=True,
    ),
    _command("history", "观看记录", "查看视频观看历史。", ("history", "video"), (_count(),), dry_run=True),
    _command(
        "history", "直播记录", "查看直播观看历史。",
        ("history", "live"), (_count(), Field("--cursor", "下一页位置，可留空", "int")), dry_run=True,
    ),
    _command("history", "评论记录", "查看评论历史。", ("history", "comment"), (_count(),), dry_run=True),
    _command("history", "搜索记录", "查看搜索过的词。", ("history", "search"), (_count(),), dry_run=True),
    _command(
        "avatar", "创建分身", "先创建对话，再创建分身。人设可留空，留空时按已发布作品生成。",
        ("avatar", "create"),
        (Field("--profile", "人设，留空则自动生成", "lines"),),
        write=True, dry_run=True,
        confirm="即将创建分身。没有填写人设时会按已发布作品生成，可能需要几分钟。",
        timeout=300,
    ),
    _command(
        "avatar", "同意协议", "在你明确同意创建分身的法律协议之后提交。",
        ("avatar", "agreement", "confirm"),
        (Field("--agreed", "我已阅读并同意创建分身的法律协议", "check", required=True),),
        write=True, dry_run=True, confirm="即将提交你对法律协议的同意。",
    ),
    _command("avatar", "已开通场景", "查看分身已经开通的场景。", ("avatar", "biz", "list"), dry_run=True),
    _command(
        "avatar", "开通场景", "选择场景，以及使用抖音内部服务还是自建 Agent。",
        ("avatar", "biz", "activate"),
        (
            Field("--biz-id", "场景", "choice", required=True, choices=_BIZ),
            Field("--is-douyin-cli-external-biz-id", "服务", "choice", choices=_SERVICE, default="false", always=True),
        ),
        write=True, dry_run=True, confirm="即将开通所选场景。",
    ),
    _command(
        "avatar", "关闭场景", "关闭一个已开通的场景。",
        ("avatar", "biz", "close"),
        (Field("--biz-id", "场景", "choice", required=True, choices=_BIZ),),
        write=True, dry_run=True, confirm="即将关闭所选场景。",
    ),
    _command(
        "avatar", "切换运行方式", "在抖音内部服务和自建 Agent 之间切换，开通状态保持不变。",
        ("avatar", "biz", "runtime", "update"),
        (
            Field("--biz-id", "场景", "choice", required=True, choices=_BIZ),
            Field("--is-douyin-cli-external-biz-id", "服务", "choice", choices=_SERVICE, default="false", always=True),
        ),
        write=True, dry_run=True, confirm="即将切换该场景的运行方式，开通状态会保留。",
    ),
    _command("avatar", "查看人设", "查看当前在线的分身人设。", ("avatar", "profile", "get"), dry_run=True),
    _command(
        "avatar", "更新人设", "用新的人设文字替换在线人设。",
        ("avatar", "profile", "update"),
        (Field("--profile", "人设", "lines", required=True),),
        write=True, dry_run=True, confirm="即将更新分身人设。",
    ),
    _command("avatar", "录音文案", "获取录音和默认试听要用的文字。", ("avatar", "voice", "config"), dry_run=True),
    _command(
        "avatar", "创建音色", "上传一段录音，开始创建音色。创建被接受后还要再查询才算完成。",
        ("avatar", "voice", "create"),
        (
            Field("--audio-data", "录音文件", "file", required=True, file_at=True, filetypes=_AUDIO),
            Field("--audio-format", "格式", "choice", choices=_FORMAT, default="m4a", always=True),
            Field("--audio-text", "录音里读的文字，可留空", "lines"),
        ),
        write=True, dry_run=True, confirm="即将上传录音并创建音色。", timeout=180,
    ),
    _command("avatar", "查询音色", "查看已保存的音色和生成状态。", ("avatar", "voice", "query"), dry_run=True),
    _command(
        "avatar", "试听音色", "用已保存的音色合成一段试听。文案可留空。",
        ("avatar", "voice", "preview"),
        (Field("--input", "试听文案，留空使用默认", "lines"),),
        write=True, dry_run=True, confirm="即将合成试听音频。", timeout=180,
    ),
    _command(
        "agent", "查询代码包", "查看分身，并取得模板或已发布代码包，便于继续开发。",
        ("high-code-avatar", "get"), dry_run=True,
    ),
    _command(
        "agent", "上传代码包", "上传本地 ZIP 代码包，最大 20 MiB。",
        ("high-code-avatar", "code", "upload"),
        (Field("--file", "ZIP 文件", "file", required=True, filetypes=_ZIP),),
        write=True, dry_run=True, confirm="即将上传这个代码包。", timeout=300,
    ),
    _command(
        "agent", "开始发布", "提交发布。部署完成前，进度不会是已完成。",
        ("high-code-avatar", "publish", "start"),
        (Field("--code-artifact-url", "代码包地址", required=True),),
        write=True, dry_run=True, confirm="即将开始发布。部署不会马上完成。",
    ),
    _command("agent", "发布进度", "查看最近一次发布进行到哪一步。", ("high-code-avatar", "publish", "status"), dry_run=True),
    _command(
        "self", "检查或更新", "默认只检查新版本。取消勾选后才会安装更新。",
        ("self", "update"),
        (Field("--check", "只检查，不安装", "check", default="1"),),
        special="update", confirm="即将把抖音 CLI 更新到最新版本。", timeout=300,
    ),
)


def commands_in(group: str) -> tuple[Command, ...]:
    return tuple(item for item in COMMANDS if item.group == group)


def validate(command: Command, values: dict[str, str], mode: str) -> str:
    if command.special == "login" and mode == "complete":
        return ""
    if command.id == "video-publish" and mode != "complete":
        has_file = values.get("--file", "").strip()
        has_id = values.get("--video-id", "").strip()
        if not has_file and not has_id:
            return "请选择视频文件，或填写已经上传的视频编号。"
    for field in command.fields:
        raw = values.get(field.flag, "").strip()
        if field.required and field.kind == "check" and raw != "1":
            return f"请先勾选：{field.label}"
        if field.required and field.kind != "check" and not raw:
            return f"请填写：{field.label}"
        if field.kind == "int" and raw and re.fullmatch(r"\d+", raw) is None:
            return f"{field.label}需要填写数字。"
    return ""


def needs_confirm(command: Command, values: dict[str, str], mode: str) -> bool:
    if mode in {"preview", "complete", "begin"}:
        return False
    if command.special == "update":
        return values.get("--check", "1") != "1"
    return command.write


def build_args(command: Command, values: dict[str, str], mode: str) -> list[str]:
    if command.special == "login":
        if mode == "complete":
            return ["auth", "login", "--complete"]
        args = ["auth", "login", "--begin"]
        if values.get("--force") == "1":
            args.append("--force")
        return args
    if command.special == "update":
        if values.get("--check", "1") == "1":
            return ["self", "update", "--check"]
        return ["self", "update"]

    args = list(command.argv)
    for field in command.fields:
        raw = values.get(field.flag, "").strip()
        if field.kind == "check":
            if raw == "1":
                args.append(field.flag)
            continue
        if not raw and not (field.always and field.kind == "choice"):
            continue
        if field.kind == "int" and re.fullmatch(r"\d+", raw) is None:
            raise ValueError(f"{field.label}需要填写数字。")
        if field.flag == "--profile":
            args.append("--async-generate-profile=false")
        if field.file_at:
            raw = "@" + raw
        args.append(f"{field.flag}={raw}")
    if mode == "preview":
        if not command.dry_run:
            raise ValueError("这个命令不能只预览。")
        args.append("--dry-run")
    elif command.write:
        args.append("--yes")
    if "--debug-unsafe" in args or any(item.startswith("--debug") for item in args):
        raise ValueError("不允许调试参数。")
    return args
