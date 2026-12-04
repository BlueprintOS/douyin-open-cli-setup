$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Set-Location $root

if (-not (Test-Path '.\.venv\Scripts\python.exe')) {
    py -3 -m venv .venv
}
& '.\.venv\Scripts\python.exe' -m pip install --upgrade pip pyinstaller
& '.\.venv\Scripts\pyinstaller.exe' --noconfirm --clean windows.spec

$package = Join-Path $root 'dist\抖音运营助手'
Copy-Item -LiteralPath (Join-Path $root 'uninstall.cmd') -Destination $package -Force
Copy-Item -LiteralPath (Join-Path $root 'uninstall.ps1') -Destination $package -Force
@'
抖音运营助手（便携版）

1. 双击「抖音运营助手.exe」打开。不需要安装 Python。
2. 窗口会先检查。没有安装时，点击「安装」才会开始。
3. 安装好之后，点击「开始使用」，在页面上选择命令。
4. 要卸掉这个助手：先关闭窗口，再删除整个文件夹。
5. 要删除抖音 CLI，在窗口中点击「卸载抖音 CLI」并确认。这不会删除助手。
'@ | Set-Content -LiteralPath (Join-Path $package '使用说明.txt') -Encoding UTF8

Write-Host "便携版已生成：$package"
