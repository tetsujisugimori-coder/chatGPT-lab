@echo off
cd /d "%~dp0"
py -3 lab.py
if errorlevel 1 pause
