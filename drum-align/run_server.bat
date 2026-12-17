@echo off
cd /d "%~dp0"

rem Prefer a local venv, then the shared gamma venv that already has the audio stack.
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not exist ".venv\Scripts\python.exe" if exist "..\gamma\.venv\Scripts\python.exe" set "PY=..\gamma\.venv\Scripts\python.exe"

echo Starting DrumAlign web app on http://127.0.0.1:8010
"%PY%" -m uvicorn app.server:app --host 127.0.0.1 --port 8010
