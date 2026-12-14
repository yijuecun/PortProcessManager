# 进程端口管家 - 安装脚本（由 一键安装.bat 调用）
param(
    [string]$Root = $PSScriptRoot
)

$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path -LiteralPath $Root).Path
$parent = Split-Path $Root -Parent

# 依次在几个常见位置找主程序
$candidates = @(
    (Join-Path $Root '进程端口管家.exe'),
    (Join-Path $Root 'ProcPortManager.exe'),
    (Join-Path $parent 'dist\ProcPortManager.exe'),
    (Join-Path $parent '进程端口管家.exe')
) | Where-Object { $_ -and (Test-Path -LiteralPath $_) }
$src = @($candidates)[0]

$inst = Join-Path $env:LOCALAPPDATA 'Programs\ProcPortManager'
$exe = Join-Path $inst 'ProcPortManager.exe'

Write-Host ""
Write-Host "  进程端口管家 - 安装程序" -ForegroundColor Cyan
Write-Host "  ----------------------------------------"
Write-Host "  安装位置：$inst"
Write-Host ""

if (-not $src) {
    Write-Host "  [错误] 没有找到主程序（进程端口管家.exe / ProcPortManager.exe）" -ForegroundColor Red
    Write-Host "  请先构建或下载 exe，放到以下任一位置后再运行本安装器："
    Write-Host "    $Root\进程端口管家.exe"
    Write-Host "    $parent\dist\ProcPortManager.exe"
    Write-Host ""
    Read-Host "  按回车键退出"
    exit 1
}

Write-Host "  主程序：$src"
Write-Host ""

try {
    New-Item -ItemType Directory -Force -Path $inst | Out-Null
    Copy-Item -LiteralPath $src -Destination $exe -Force
    Copy-Item -LiteralPath (Join-Path $Root 'uninstall.ps1') -Destination $inst -Force
    Copy-Item -LiteralPath (Join-Path $Root '卸载.bat') -Destination $inst -Force
} catch {
    Write-Host "  [错误] 复制文件失败：$($_.Exception.Message)" -ForegroundColor Red
    Read-Host "  按回车键退出"
    exit 1
}

$shell = New-Object -ComObject WScript.Shell
$links = @(
    (Join-Path ([Environment]::GetFolderPath('Desktop')) '进程端口管家.lnk'),
    (Join-Path (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs') '进程端口管家.lnk')
)
$made = 0
foreach ($lnk in $links) {
    try {
        $sc = $shell.CreateShortcut($lnk)
        $sc.TargetPath = $exe
        $sc.WorkingDirectory = $inst
        $sc.IconLocation = "$exe,0"
        $sc.Description = '按端口或程序名查找 PID，一键结束进程'
        $sc.Save()
        $made++
    } catch {
        Write-Host "  [提示] 创建快捷方式失败：$lnk" -ForegroundColor Yellow
    }
}

Write-Host "  [完成] 程序已安装，快捷方式 $made 个（桌面 + 开始菜单）。" -ForegroundColor Green
Write-Host ""
$answer = Read-Host "  现在就启动吗？(Y/N)"
if ($answer -match '^[Yy]') {
    Start-Process -FilePath $exe -WorkingDirectory $inst
}
Write-Host ""
Write-Host "  安装结束。如需卸载：$inst\卸载.bat"
Start-Sleep -Seconds 2
