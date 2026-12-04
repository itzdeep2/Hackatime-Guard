@echo off
REM Fallback for people who have Python 3 but no installer: double-click this file.
cd /d "%~dp0"
py -3 guard.py
if errorlevel 1 pause
