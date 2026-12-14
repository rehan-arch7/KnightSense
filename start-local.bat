@echo off
setlocal
cd /d "%~dp0"
if not exist "backend\.venv\Scripts\python.exe" (
  python -m venv backend\.venv
  if errorlevel 1 (echo Python 3.11 or newer is required. & pause & exit /b 1)
  backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
  if errorlevel 1 (echo Backend dependency install failed. & pause & exit /b 1)
)
start "Chess Game API" /D "%~dp0backend" cmd /k "set LOCAL_MODE=1 ^& set OPENVINO_MODEL_PATH=..\models\whisper-tiny-ov ^& .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
start "Chess Game Web" /D "%~dp0" cmd /k "npm run dev -- --host 127.0.0.1"
timeout /t 4 /nobreak >nul
where msedge >nul 2>nul
if not errorlevel 1 (
  start "" msedge --autoplay-policy=no-user-gesture-required http://localhost:5173
) else (
  start "" http://localhost:5173
)
endlocal
