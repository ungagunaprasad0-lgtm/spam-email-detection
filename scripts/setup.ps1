$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
function Invoke-Checked {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE" }
}
if (-not (Test-Path '.venv\Scripts\python.exe')) { Invoke-Checked 'python' @('-m', 'venv', '.venv') }
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
Invoke-Checked $python @('-m', 'pip', 'install', '-r', 'requirements-dev.txt', '-c', 'constraints.txt')
if (-not (Test-Path 'data\processed\emails.csv')) { Invoke-Checked $python @('-m', 'src.data_collection') }
Invoke-Checked $python @('-m', 'src.train_model')
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    $portable = Get-ChildItem "$env:LOCALAPPDATA\spam-detector-tools\node-*-win-x64" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
    if ($portable) { $env:PATH = "$($portable.FullName);$env:PATH" }
    else { throw 'Install Node.js 22.22.2 or newer, reopen PowerShell, and rerun this script.' }
}
Push-Location frontend
try { Invoke-Checked 'npm.cmd' @('ci'); Invoke-Checked 'npm.cmd' @('run', 'build') }
finally { Pop-Location }
Write-Host 'Ready. Run: .\scripts\start.ps1'
