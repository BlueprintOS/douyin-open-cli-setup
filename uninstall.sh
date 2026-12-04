#!/bin/sh

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

check_client_file() {
    file=$1
    signature=$2
    if [ -L "$file" ] || { [ -e "$file" ] && { [ ! -f "$file" ] || ! grep -Fxq -- "$signature" "$file"; }; }; then
        fail "检测到其他文件，已取消卸载：$file"
    fi
}

remove_cli() {
    bin_dir=$user_dir/.local/bin
    cli_file=$bin_dir/douyin-open-cli
    receipt=$bin_dir/.douyin-open-cli-install
    if [ ! -f "$receipt" ] || [ -L "$receipt" ]; then
        if [ -e "$cli_file" ] || [ -L "$cli_file" ] || [ -e "$receipt" ] || [ -L "$receipt" ]; then
            printf '无法确认默认目录中的 CLI 由官方脚本安装，请手动处理：%s\n' "$bin_dir" >&2
            manual=1
        fi
        return
    fi
    if [ -L "$cli_file" ] || { [ -e "$cli_file" ] && [ ! -f "$cli_file" ]; }; then
        printf '请手动处理此 CLI 路径：%s\n' "$cli_file" >&2
        manual=1
        return
    fi

    default_skill_dir=$user_dir/.agents/skills
    installed_skill_dir=$(sed -n '2p' "$receipt") || fail "无法读取 CLI 安装记录：$receipt"
    rm -f -- "$cli_file" || fail "无法删除 CLI 文件：$cli_file"
    if [ "$installed_skill_dir" = "$default_skill_dir" ]; then
        skill=$default_skill_dir/douyin-open-cli
        marker=$skill/.douyin-open-cli-managed
        if [ -e "$skill" ] || [ -L "$skill" ]; then
            if [ ! -L "$skill" ] && [ -d "$skill" ] && [ ! -L "$marker" ] && [ -f "$marker" ] &&
                grep -Fxq -- 'Managed by douyin-open-cli install.sh' "$marker"; then
                rm -rf -- "$skill" || fail "无法删除配套 Skill：$skill"
            else
                printf '无法确认配套 Skill 由官方脚本安装，请手动处理：%s\n' "$skill" >&2
                manual=1
            fi
        fi
    elif [ -n "$installed_skill_dir" ]; then
        printf 'CLI 使用自定义 Skill 目录，请按需手动处理：%s\n' "$installed_skill_dir/douyin-open-cli" >&2
        manual=1
    fi
    rm -f -- "$receipt" || fail "无法删除 CLI 安装记录：$receipt"
    printf '已删除默认目录中由官方脚本安装的抖音 CLI。\n'
}

printf '%s\n' '抖音运营助手卸载' \
    '1. 仅卸载客户端' \
    '2. 卸载客户端和抖音 CLI（默认安装）' \
    '0. 取消'
printf '请选择 [1/2/0]：'
IFS= read -r choice || choice=0
case $choice in
    1|2) ;;
    0|'') printf '%s\n' '已取消卸载。'; exit 0 ;;
    *) fail '请输入 1、2 或 0。' ;;
esac

[ "$(uname -s)" = Linux ] || fail '请在 Linux 或 WSL 的 Linux 终端运行此脚本。'
command -v flock >/dev/null 2>&1 || fail '请先安装 util-linux 软件包中的 flock 命令。'
client_dir=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd -P) || fail '无法定位客户端目录。'
user_dir=${HOME:?无法确定当前用户的主目录。}
cache_dir=${XDG_CACHE_HOME:-"$user_dir/.cache"}/douyin-cli-client
python_cache=$client_dir/__pycache__

# Check the known runtime files before removing anything from this directory.
check_client_file "$client_dir/app.py" '"""抖音运营助手桌面入口。"""'
check_client_file "$client_dir/installer.py" '"""Detect and install the official Douyin CLI for the current user."""'
check_client_file "$client_dir/ui.py" '"""Desktop window for checking and installing the Douyin CLI."""'

# Reuse the application's lock and keep the same lock file for any future launch.
umask 077
mkdir -p -- "$cache_dir" || fail "无法访问客户端缓存：$cache_dir"
[ ! -L "$cache_dir/instance.lock" ] || fail '客户端锁文件是符号链接，请先检查该文件。'
exec 9>>"$cache_dir/instance.lock"
flock -n 9 || fail '客户端仍在运行或安装，请关闭窗口并等待任务结束后重试。'

manual=0
if [ "$choice" = 2 ]; then
    remove_cli
    if remaining_cli=$(command -v douyin-open-cli); then
        printf '终端仍可找到另一份 CLI，请按需手动处理：%s\n' "$remaining_cli" >&2
        manual=1
    fi
fi

rm -f -- "$client_dir/app.py" "$client_dir/installer.py" "$client_dir/ui.py" ||
    fail "无法删除客户端文件：$client_dir"
if [ -d "$python_cache" ] && [ ! -L "$python_cache" ]; then
    for module in app installer ui; do
        rm -f -- "$python_cache/$module".cpython-*.pyc || fail "无法清理客户端缓存：$python_cache"
    done
    rmdir -- "$python_cache" 2>/dev/null || :
fi
rm -f -- "$cache_dir/show-window" || fail "无法清理客户端窗口缓存：$cache_dir"
printf '客户端已卸载。\n'
[ "$manual" = 0 ]
