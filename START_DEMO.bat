@echo off
cd /d "%~dp0"
set HANDOVER_DEMO=1
set HANDOVER_DB=%~dp0demo.db
set HANDOVER_PORT=5001
python app.py
pause
