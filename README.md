# 抖音运营助手

给不需要自己输入命令的人使用。窗口可以安装、卸载抖音开放 CLI，也可以在安装完成后直接执行命令。Windows 可直接使用便携版；Linux 以及从源码运行时使用同一套 Python 程序。

## 窗口里可以做什么

打开后先检查这台电脑。已经装好时，页面显示版本和路径。还没有安装时，页面停在「还没有安装」，要点击「安装」才会开始下载。

安装完成后点击「开始使用」。命令按当前 CLI 分成这些组：

- 账号：扫码登录、登录状态、退出登录
- 作品：查看、上传、投稿
- 搜索：综合、视频、图文、用户、以图搜索
- 评论：查看、发表、回复
- 用户：资料、粉丝、喜欢、收藏、关注、互相关注
- 记录：观看、直播、评论、搜索
- 分身：创建、场景、人设、音色
- 自建：代码包与发布
- 更新：检查或安装新版本

选中一条命令后填写页面上的内容，再点「执行」。发布、评论、上传、开通或关闭场景等写入操作会先要求确认。支持预览的命令可以点「只预览」。

扫码登录时，窗口显示 CLI 保存的二维码图片。扫完后点「我已扫码」。

命令返回的 JSON 会按文档中的字段显示成说明、卡片或表格。例如登录状态、作品列表、评论和搜索结果会用中文字段名展示。登录凭据和音色编号不会出现在页面上。不是 JSON 的提示仍按原文显示。

「卸载抖音 CLI」只删除官方默认位置的 CLI 及其带官方标记的配套 Skill，会先要求确认。助手本身还在。没有官方安装记录的文件会保留。

## Windows 便携版

不需要安装 Python。在项目目录生成文件夹：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\build_windows.ps1
```

生成结果在 `dist\抖音运营助手\`。把整个文件夹交给使用者，双击其中的 `抖音运营助手.exe`。同一文件夹里的 `使用说明.txt` 是给使用者的简要步骤。[抖音 CLI 官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)

要卸掉这个助手，先关闭窗口，再删除整个文件夹。

## 从源码运行

`app.py` 是启动入口，卸载脚本在同一目录。客户端需要 **Python 3.10 或以上版本和 Tkinter**，无需安装第三方 Python 包。

### Windows

1. 安装带 Tcl/Tk 的 Python 3，并确认系统自带的 Windows PowerShell 可用。[Python 官方下载](https://www.python.org/downloads/windows/)
2. 打开 Windows PowerShell，进入包含 `app.py` 的目录。运行 `py -3 -m tkinter` 检查是否能打开测试窗口，关闭该窗口后启动客户端。[Tkinter 官方说明](https://docs.python.org/3/library/tkinter.html)

   ```powershell
   py -3 app.py
   ```

   如果终端使用 `python` 命令启动 Python 3，可改用 `python app.py`。

客户端在用户点击「安装」后，调用抖音官方 PowerShell 安装脚本。默认安装到 `%LOCALAPPDATA%\douyin-open-cli\bin\douyin-open-cli.exe`，并将其目录加入当前用户的 PATH。重新打开 PowerShell 后即可在终端使用 `douyin-open-cli --version`。[抖音 CLI 官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)

已创建 **抖音运营助手** 桌面快捷方式的电脑也可以双击启动。

### Linux

1. 在有图形桌面的 Linux 上准备 Python 3、Tkinter、`curl`、`tar` 和 `sha256sum`（或 `shasum`）。Ubuntu 或 Debian 可用以下命令安装依赖。

   ```bash
   sudo apt install python3 python3-tk curl tar ca-certificates
   ```

2. 在包含 `app.py` 的目录打开终端。运行 `python3 -m tkinter` 检查图形环境，关闭测试窗口后启动客户端。

   ```bash
   python3 app.py
   ```

客户端在用户点击「安装」后，调用抖音官方 Shell 安装脚本。默认安装到 `~/.local/bin/douyin-open-cli`。如果终端找不到命令，可以用 `~/.local/bin/douyin-open-cli --version` 验证。[抖音 CLI 官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)

在支持图形应用的 WSL 环境中，从 WSL 终端按 Linux 步骤启动，安装的是 WSL 内的 Linux 版 CLI。

## 安装时会发生什么

- 客户端启动后只检查 PATH 和默认安装目录，并运行 `douyin-open-cli --version`。找到可用版本时页面显示版本和路径。
- 找不到 CLI 时，页面停在「还没有安装」。用户点击「安装」后，才联网下载并运行对应平台的官方脚本，安装 CLI 和配套 Skill，再验证版本。失败时，页面会显示原因并允许重试。
- 如果找到了 CLI 文件，却没有任何一个通过版本验证，页面会显示文件位置和失败原因。

## 卸载

先关闭客户端窗口。如果正在安装或执行命令，请等任务结束，或先在页面上点「停止」。

- **窗口里的「卸载抖音 CLI」** 删除官方默认位置的抖音 CLI，并从 Windows 用户 Path 去掉对应目录。只删除带官方安装记录、且 Skill 带官方标记的配套文件。助手本身不会被这个按钮删除。
- **Windows 便携版** 删除整个 `抖音运营助手` 文件夹即可卸掉助手。
- **Windows 源码目录** 双击 `uninstall.cmd`，同目录需有 `uninstall.ps1`。通过桌面快捷方式部署的电脑，可在文件资源管理器打开 `%LOCALAPPDATA%\Programs\DouyinCliClient`。
- **Linux / WSL** 在客户端目录执行 `./uninstall.sh`。如果文件没有执行权限，使用 `sh ./uninstall.sh`。脚本使用 `flock` 准备卸载，Ubuntu 和 Debian 由 `util-linux` 提供。

在源码目录中，选择 `1` 仅卸载客户端。脚本删除客户端运行文件，Windows 也会移除指向这份客户端的桌面快捷方式。选择 `2` 还会卸载官方脚本在默认位置安装的抖音 CLI 及其管理的配套 Skill。Windows 会移除 CLI 安装目录对应的用户 `Path` 条目。输入 `0` 取消。便携版里的 `uninstall.cmd` 不删除助手文件夹：选择 `1` 保留 CLI，选择 `2` 只卸载 CLI。

卸载后可在同目录查阅 README 或重新运行卸载脚本。自定义安装或没有官方安装记录的 CLI、Skill 可按实际路径手动移除。若需要退出 CLI 登录，可在卸载前于页面中执行「退出登录」，或在终端执行 `douyin-open-cli auth logout`。[抖音 CLI 官方安装指南](https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/douyin-open-cli-installation-guide.md)

## 测试

在项目目录运行 `py -3 -m unittest -v`（Windows）或 `python3 -m unittest -v`（Linux）。
