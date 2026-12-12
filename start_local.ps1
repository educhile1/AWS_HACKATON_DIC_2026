$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$VenvDir = Join-Path $BackendDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

Write-Host "=== NexoVecinal AI — Arranque Local (Windows) ===" -ForegroundColor Cyan

if (-not (Test-Path $VenvPython)) {
    $CandidatePy = "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"
    if (-not (Test-Path $CandidatePy)) {
        $CandidatePy = "python"
    }
    Write-Host "[1/4] Creando entorno virtual en backend\.venv..."
    & $CandidatePy -m venv $VenvDir
}

Write-Host "[2/4] Verificando dependencias Python..."
& $VenvPython -c "import fastapi, uvicorn, sklearn, pandas, joblib" 2>$null
if ($LASTEXITCODE -ne 0) {
    & $VenvPython -m pip install -r (Join-Path $BackendDir "requirements.txt")
}

$ModelPath = Join-Path $BackendDir "ml\modelo_comunitario.joblib"
if (-not (Test-Path $ModelPath)) {
    Write-Host "[3/4] Entrenando modelo predictivo local..."
    & $VenvPython (Join-Path $BackendDir "ml\train_local_model.py")
} else {
    Write-Host "[3/4] Modelo ML encontrado en backend\ml\modelo_comunitario.joblib."
}

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[4/4] Instalando dependencias del frontend..."
    Push-Location $FrontendDir
    npm install
    Pop-Location
} else {
    Write-Host "[4/4] Dependencias del frontend listas."
}

Write-Host "Iniciando FastAPI (puerto 8000) y Vite (puerto 5173)..." -ForegroundColor Green
$BackendProc = Start-Process -FilePath $VenvPython -ArgumentList "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000" -WorkingDirectory $BackendDir -PassThru
$FrontendProc = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev", "--", "--port", "5173" -WorkingDirectory $FrontendDir -PassThru

Write-Host "NexoVecinal AI activo:"
Write-Host "  - Frontend: http://localhost:5173"
Write-Host "  - Backend:  http://localhost:8000/docs"
Write-Host "Presiona Ctrl+C para detener ambos procesos."

try {
    Wait-Process -Id $BackendProc.Id, $FrontendProc.Id
} finally {
    Stop-Process -Id $BackendProc.Id, $FrontendProc.Id -Force -ErrorAction SilentlyContinue
}
