@echo off
echo ============================================
echo   Starting PROOFLY (Backend + Frontend)
echo ============================================

if not exist "backend\.venv\Scripts\python.exe" (
  echo [ERROR] Python venv not found in backend\.venv
  echo Run the setup commands in README.md first.
  pause
  exit /b 1
)

if not exist "backend\.env" (
  copy backend\.env.example backend\.env >nul
  echo [INFO] Created backend\.env from .env.example
)

start "PROOFLY Backend (FastAPI)" cmd /k "cd /d %~dp0backend && .venv\Scripts\uvicorn.exe app.main:app --reload --port 8000"
start "PROOFLY Frontend (Vite)" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo Backend API Docs: http://127.0.0.1:8000/docs
echo Frontend Website: http://localhost:5173
echo.
