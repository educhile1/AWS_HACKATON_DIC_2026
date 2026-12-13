$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$VenvDir = Join-Path $BackendDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

$ApiPort = if ($env:API_PORT) { [int]$env:API_PORT } else { 8000 }
$WebPort = if ($env:WEB_PORT) { [int]$env:WEB_PORT } else { 5173 }

Write-Host "=== NexoVecinal AI — Arranque Local (Windows) ===" -ForegroundColor Cyan

# Verificar si los puertos ya están ocupados
foreach ($Port in @($ApiPort, $WebPort)) {
    $Busy = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($Busy) {
        $OwnerPid = $Busy.OwningProcess
        Write-Host "ERROR: El puerto $Port ya está en uso por el PID $OwnerPid." -ForegroundColor Red
        Write-Host "Libéralo con: taskkill /F /T /PID $OwnerPid" -ForegroundColor Yellow
        Write-Host "O usa otros puertos: `$env:API_PORT=8001; `$env:WEB_PORT=5174; .\start_local.ps1" -ForegroundColor Yellow
        exit 1
    }
}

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
    & $VenvPython -m pip install -r (Join-Path $BackendDir "requirements-ml-local.txt")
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

if ($ApiPort -ne 8000) {
    $env:VITE_API_URL = "http://localhost:$ApiPort"
} else {
    Remove-Item Env:VITE_API_URL -ErrorAction SilentlyContinue
}

Write-Host "Iniciando FastAPI (puerto $ApiPort) y Vite (puerto $WebPort)..." -ForegroundColor Green
$BackendProc = Start-Process -FilePath $VenvPython -ArgumentList "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "$ApiPort" -WorkingDirectory $BackendDir -PassThru
$FrontendProc = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev", "--", "--port", "$WebPort", "--host" -WorkingDirectory $FrontendDir -PassThru

Write-Host "NexoVecinal AI activo:"
Write-Host "  - Frontend: http://localhost:$WebPort"
Write-Host "  - Backend:  http://localhost:$ApiPort/docs"
Write-Host "Presiona Ctrl+C para detener ambos procesos."

try {
    Wait-Process -Id $BackendProc.Id, $FrontendProc.Id
} finally {
    Stop-Process -Id $BackendProc.Id, $FrontendProc.Id -Force -ErrorAction SilentlyContinue
}
