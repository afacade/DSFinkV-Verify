@echo off
rem Double-click: opens the checker in your browser (keep the black window open while you use it).
rem Drag an export (.zip, folder, or a file inside the folder) onto this file: quick check without the browser.
if "%~1"=="" goto web
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0tools\run_check.ps1" %*
goto :eof
:web
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\start_web.ps1"
