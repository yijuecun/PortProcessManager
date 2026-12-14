@echo off
rem Build a single-file Windows exe with PyInstaller.
rem Usage: double click, or run from cmd. Requires Python 3.8+ on PATH.
setlocal
cd /d "%~dp0.."

python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo [info] installing pyinstaller ...
    python -m pip install --upgrade pyinstaller
)

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --icon "assets\app.ico" ^
    --name ProcPortManager ^
    --distpath dist ^
    --workpath build ^
    --specpath build ^
    "src\ProcPortManager.py"

if errorlevel 1 (
    echo [error] build failed.
    pause
    exit /b 1
)

echo.
echo [done] dist\ProcPortManager.exe
echo Next: copy it next to packaging\install.ps1 (any of the paths it looks for),
echo       then run packaging\一键安装.bat to install with shortcuts.
pause
