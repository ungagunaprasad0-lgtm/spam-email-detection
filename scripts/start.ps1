$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path '.venv\Scripts\python.exe') -or -not (Test-Path 'models\pipeline.joblib') -or -not (Test-Path 'frontend\dist\index.html')) {
    throw 'Run .\scripts\setup.ps1 first.'
}
& '.\.venv\Scripts\python.exe' -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
