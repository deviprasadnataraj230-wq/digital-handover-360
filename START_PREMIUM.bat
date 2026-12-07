@echo off
cd /d "%~dp0"
set HANDOVER_DEMO=0
set HANDOVER_PORT=5001
python app.py
pause
