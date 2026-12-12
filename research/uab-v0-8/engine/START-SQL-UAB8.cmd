@echo off
setlocal
cd /d "%~dp0"
:pick
set "OUT=%TEMP%\uab8-sql-%RANDOM%-%RANDOM%"
if exist "%OUT%" goto pick
py -3 engine.py run "%OUT%" || exit /b 1
py -3 engine.py verify "%OUT%\valid\input" "%OUT%\valid\execution" --separate-route --replay || exit /b 1
echo.
echo Evidence path: %OUT%
echo Compare wrong_execution to the valid sample using README.md.
pause
