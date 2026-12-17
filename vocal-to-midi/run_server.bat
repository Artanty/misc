@echo off
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not exist ".venv\Scripts\python.exe" if exist "..\gamma\.venv\Scripts\python.exe" set "PY=..\gamma\.venv\Scripts\python.exe"
echo Starting Vocal to MIDI on http://127.0.0.1:8011
"%PY%" -m uvicorn app.server:app --host 127.0.0.1 --port 8011
