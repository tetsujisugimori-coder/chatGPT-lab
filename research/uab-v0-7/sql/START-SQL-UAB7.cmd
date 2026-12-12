@echo off
setlocal
cd /d "%~dp0"
echo Open http://127.0.0.1:8767/ once the local server is running.
echo To stop the local lab press Ctrl+C.
where py >nul 2>nul
if errorlevel 1 (
  python sql_lab.py
) else (
  py -3 sql_lab.py
)
pause
