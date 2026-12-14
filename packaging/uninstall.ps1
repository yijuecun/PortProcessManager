# 进程端口管家 - 卸载脚本
$ErrorActionPreference = 'SilentlyContinue'
$inst = Join-Path $env:LOCALAPPDATA 'Programs\ProcPortManager'

Write-Host ""
Write-Host "  正在卸载 进程端口管家 ..." -ForegroundColor Cyan
Write-Host ""

Get-Process ProcPortManager | Stop-Process -Force

$links = @(
    (Join-Path ([Environment]::GetFolderPath('Desktop')) '进程端口管家.lnk'),
    (Join-Path (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs') '进程端口管家.lnk')
)
foreach ($lnk in $links) {
    if (Test-Path -LiteralPath $lnk) {
        Remove-Item -LiteralPath $lnk -Force
        Write-Host "  已删除：$lnk"
    }
}

Write-Host "  正在清理程序文件 ..."

# 自己所在的目录正在被使用，交给一个临时脚本延迟删除
$tmp = Join-Path $env:TEMP ('uninst_ppmg_' + [guid]::NewGuid().ToString('N') + '.ps1')
$body = @"
Start-Sleep -Seconds 2
Remove-Item -LiteralPath '$inst' -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath '$tmp' -Force -ErrorAction SilentlyContinue
"@
Set-Content -Path $tmp -Value $body -Encoding UTF8
Start-Process powershell -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $tmp -WindowStyle Hidden

Write-Host ""
Write-Host "  卸载完成。" -ForegroundColor Green
Start-Sleep -Seconds 2
