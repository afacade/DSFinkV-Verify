@echo off
rem Installs the checker into Python (needs Python 3.10 or newer) and puts a shortcut on the desktop.
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0tools\install.ps1"
pause
