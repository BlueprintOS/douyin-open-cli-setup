[CmdletBinding()]
param(
    [ValidateSet('Client', 'All', 'Cancel')]
    [string]$Mode,
    [switch]$WhatIf
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$clientSignatures = @{
    'app.py' = '"""抖音运营助手桌面入口。"""'
    'installer.py' = '"""Detect and install the official Douyin CLI for the current user."""'
    'ui.py' = '"""Desktop window for checking and installing the Douyin CLI."""'
}

function Get-PlainItem([string]$Path, [switch]$Directory) {
    try { $item = Get-Item -LiteralPath $Path -Force }
    catch [System.Management.Automation.ItemNotFoundException] { return }
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        ($item.PSIsContainer -ne [bool]$Directory)) {
        throw "路径类型不符，请手动检查：$Path"
    }
    return $item
}

function Remove-ClientFile([string]$Path) {
    if (Get-PlainItem $Path) {
        Remove-Item -LiteralPath $Path -Force -WhatIf:$WhatIf
    }
}

function Remove-Client([string]$ClientDir, [string]$Desktop) {
    $appPath = Join-Path $ClientDir 'app.py'
    $exePath = Join-Path $ClientDir '抖音运营助手.exe'
    if ($Desktop) {
        $shortcut = Join-Path $Desktop '抖音运营助手.lnk'
        if (Get-PlainItem $shortcut) {
            $shell = New-Object -ComObject WScript.Shell
            $link = $shell.CreateShortcut($shortcut)
            $targetsPython = (Split-Path -Leaf $link.TargetPath) -in @('pythonw.exe', 'python.exe', 'pyw.exe', 'py.exe') -and
                ($link.Arguments.Trim() -in @($appPath, ('"' + $appPath + '"')))
            $targetsExe = $false
            if (Get-PlainItem $exePath) {
                try {
                    $targetsExe = [IO.Path]::GetFullPath($link.TargetPath) -ieq [IO.Path]::GetFullPath($exePath)
                } catch [ArgumentException] {} catch [NotSupportedException] {}
            }
            if ($targetsPython -or $targetsExe) { Remove-ClientFile $shortcut }
        }
    }

    $cache = Join-Path $ClientDir '__pycache__'
    if (Get-PlainItem $cache -Directory) {
        foreach ($item in Get-ChildItem -LiteralPath $cache -Force -File) {
            if ($item.Name -match '^(app|installer|ui)\.cpython-\d+([.]opt-[12])?[.]pyc$') {
                Remove-ClientFile $item.FullName
            }
        }
    }
    foreach ($name in $clientSignatures.Keys) {
        Remove-ClientFile (Join-Path $ClientDir $name)
    }
}

function Get-PathWithoutCliDirectory([string]$Value, [string]$CliDir) {
    $target = [IO.Path]::GetFullPath($CliDir).TrimEnd('\', '/')
    $keep = foreach ($entry in $Value.Split(';')) {
        $expanded = [Environment]::ExpandEnvironmentVariables($entry.Trim().Trim('"'))
        if ($expanded -match '^(?:[A-Za-z]:[\\/]|\\\\)') {
            try {
                if ([IO.Path]::GetFullPath($expanded).TrimEnd('\', '/') -ieq $target) { continue }
            } catch [ArgumentException] {} catch [NotSupportedException] {}
        }
        $entry
    }
    return ($keep -join ';')
}

function Remove-CliFromUserPath([string]$CliDir) {
    $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', -not $WhatIf)
    if ($null -eq $key) { return }
    try {
        $old = $key.GetValue('Path', $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
        if ($old -isnot [string]) { return }
        $updated = Get-PathWithoutCliDirectory $old $CliDir
        if ($old -ceq $updated) { return }
        if ($WhatIf) {
            Write-Host "将从当前用户的 Path 移除 $CliDir"
        } else {
            $key.SetValue('Path', $updated, $key.GetValueKind('Path'))
        }
    } finally { $key.Dispose() }
}

function Assert-PlainSkillTree([string]$Root) {
    foreach ($item in Get-ChildItem -LiteralPath $Root -Force) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "配套 Skill 包含链接，请手动检查：$($item.FullName)"
        }
        if ($item.PSIsContainer) { Assert-PlainSkillTree $item.FullName }
    }
}

function Remove-OfficialSkill([string]$Profile, [string]$RecordedSkillsDir) {
    $agents = Join-Path $Profile '.agents'
    $skills = Join-Path $agents 'skills'
    if (-not $RecordedSkillsDir -or
        [IO.Path]::GetFullPath($RecordedSkillsDir).TrimEnd('\', '/') -ine $skills) {
        Write-Warning '安装记录未指向默认 Skill 目录。请按 README 手动检查。'
        return
    }
    $skill = Join-Path $skills 'douyin-open-cli'
    if (-not (Get-PlainItem $agents -Directory) -or -not (Get-PlainItem $skills -Directory) -or
        -not (Get-PlainItem $skill -Directory)) {
        return
    }
    $marker = Join-Path $skill '.douyin-open-cli-managed'
    if (-not (Get-PlainItem $marker) -or
        (Get-Content -LiteralPath $marker -TotalCount 1 -Encoding UTF8) -cne 'Managed by douyin-open-cli install.ps1') {
        Write-Warning '默认 Skill 没有匹配的官方安装标记。请按 README 手动检查。'
        return
    }
    Assert-PlainSkillTree $skill
    Remove-Item -LiteralPath $skill -Force -Recurse -WhatIf:$WhatIf
}

function Remove-OfficialCli([string]$LocalAppData, [string]$Profile) {
    $cliRoot = Join-Path $LocalAppData 'douyin-open-cli'
    $bin = Join-Path $cliRoot 'bin'
    if (-not (Get-PlainItem $cliRoot -Directory) -or -not (Get-PlainItem $bin -Directory)) {
        Write-Host '默认位置没有抖音 CLI。'
        return
    }
    $binary = Join-Path $bin 'douyin-open-cli.exe'
    $receipt = Join-Path $bin '.douyin-open-cli-install'
    if (-not (Get-PlainItem $receipt)) {
        if (Get-PlainItem $binary) { Write-Warning '找不到官方安装记录。请按 README 手动卸载 CLI。' }
        return
    }
    $metadata = Get-Content -LiteralPath $receipt -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($metadata.schema_version -ne 1 -or $metadata.platform -ne 'windows') {
        throw '安装记录格式不符，请按 README 手动检查。'
    }
    Remove-OfficialSkill $Profile $metadata.skills_dir
    Remove-ClientFile $binary
    Remove-CliFromUserPath $bin
    Remove-ClientFile $receipt
}

function Invoke-Uninstall([string]$ClientDir, [string]$LocalAppData, [string]$Profile, [string]$Desktop) {
    Get-PlainItem $ClientDir -Directory | Out-Null
    foreach ($name in $clientSignatures.Keys) {
        $path = Join-Path $ClientDir $name
        if ((Get-PlainItem $path) -and
            ((Get-Content -LiteralPath $path -TotalCount 2 -Encoding UTF8) -cnotcontains $clientSignatures[$name])) {
            throw "请从抖音运营助手部署目录运行卸载脚本。文件不匹配：$path"
        }
    }
    $instanceDir = Join-Path $LocalAppData 'douyin-cli-client'
    $lockPath = Join-Path $instanceDir 'instance.lock'
    $lock = $null
    try {
        if ((Get-PlainItem $instanceDir -Directory) -and (Get-PlainItem $lockPath)) {
            $lock = [IO.File]::Open($lockPath, 'Open', 'ReadWrite', 'ReadWrite')
            try { $lock.Lock(0, 1) }
            catch [IO.IOException] { throw '请先关闭抖音运营助手，等安装任务结束后重试。' }
        } elseif (-not $WhatIf) {
            [IO.Directory]::CreateDirectory($instanceDir) | Out-Null
            $lock = [IO.File]::Open($lockPath, 'OpenOrCreate', 'ReadWrite', 'ReadWrite')
            try { $lock.Lock(0, 1) }
            catch [IO.IOException] { throw '请先关闭抖音运营助手，等安装任务结束后重试。' }
        }
        if ($Mode -eq 'All') { Remove-OfficialCli $LocalAppData $Profile }
        Remove-Client $ClientDir $Desktop
    } finally {
        if ($null -ne $lock) { $lock.Dispose() }
    }
}

$portableExe = Join-Path $PSScriptRoot '抖音运营助手.exe'
$portable = $null -ne (Get-PlainItem $portableExe)
if (-not $Mode) {
    Write-Host '抖音运营助手卸载'
    if ($portable) {
        Write-Host '这是便携版。关闭窗口后，直接删除整个文件夹即可卸掉助手。'
        Write-Host '删除文件夹不会卸载已经安装的抖音 CLI。'
        Write-Host '1  保留抖音 CLI'
        Write-Host '2  卸载官方默认位置的抖音 CLI'
    } else {
        Write-Host '1  仅卸载客户端'
        Write-Host '2  卸载客户端和官方默认位置的抖音 CLI'
    }
    Write-Host '0  取消'
    $Mode = switch ((Read-Host '请选择').Trim()) {
        '1' { 'Client' }
        '2' { 'All' }
        default { 'Cancel' }
    }
}
if ($portable -and $Mode -eq 'Client') {
    Write-Host '已保留抖音 CLI。关闭助手后，删除整个文件夹即可卸掉助手。'
    return
}
if ($Mode -eq 'Cancel') {
    Write-Host '已取消。'
    return
}

try {
    $localAppData = [Environment]::GetFolderPath('LocalApplicationData')
    $profileDirectory = [Environment]::GetFolderPath('UserProfile')
    $desktopDirectory = [Environment]::GetFolderPath('DesktopDirectory')
    if (-not $localAppData -or -not $profileDirectory) { throw '无法确定当前 Windows 用户目录。' }
    Invoke-Uninstall $PSScriptRoot $localAppData $profileDirectory $desktopDirectory
    if ($WhatIf) { Write-Host '卸载预览结束。' } else { Write-Host '卸载完成。' }
    if ($portable) { Write-Host '助手本身还在这个文件夹里。关闭程序后，删除整个文件夹即可卸掉助手。' }
} catch {
    [Console]::Error.WriteLine("卸载失败：$($_.Exception.Message)")
    exit 1
}
