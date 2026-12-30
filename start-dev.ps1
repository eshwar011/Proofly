# PROOFLY Windows PowerShell Launcher
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Test-Path "$Root\backend\.env")) {
    Copy-Item "$Root\backend\.env.example" "$Root\backend\.env"
    Write-Host "[INFO] Created backend\.env from .env.example" -ForegroundColor Cyan
}

if (-not (Test-Path "$Root\backend\.venv\Scripts\uvicorn.exe")) {
    Write-Host "[ERROR] backend\.venv not found. Follow README.md setup steps first." -ForegroundColor Red
    exit 1
}

Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\backend'; .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\frontend'; npm run dev"

Write-Host "PROOFLY Backend:  http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "PROOFLY Frontend: http://localhost:5173" -ForegroundColor Green
