@echo off
cd /d "%~dp0"
python -m nba_live_studio
if errorlevel 1 pause
