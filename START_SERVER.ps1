Write-Host ""
Write-Host "  ============================================================" -ForegroundColor Green
Write-Host "   Medicine Identification System - Flask Backend" -ForegroundColor Green
Write-Host "  ============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "  Open browser at:  http://127.0.0.1:5000/app" -ForegroundColor Cyan
Write-Host ""

Set-Location "$PSScriptRoot\ML_Backend"

$venvPython = "$PSScriptRoot\ML_Backend\venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    Write-Host "[INFO] Starting with venv python..." -ForegroundColor Yellow
    & $venvPython app.py
} else {
    Write-Host "[INFO] Venv not found, trying system python..." -ForegroundColor Yellow
    python app.py
}
