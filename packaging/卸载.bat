@echo off
rem ASCII only - cmd cannot parse UTF-8 batch files
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1"
if errorlevel 1 pause
