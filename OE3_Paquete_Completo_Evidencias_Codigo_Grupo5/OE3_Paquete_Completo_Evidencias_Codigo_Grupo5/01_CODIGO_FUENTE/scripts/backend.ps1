# Inicia FastAPI con el entorno disponible en esta computadora.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot '.venv-local/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $python = Join-Path $projectRoot '.venv/Scripts/python.exe'
}
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Falta el entorno Python. Consulte docs/INICIO_ESTE_EQUIPO.md.'
}
Push-Location $projectRoot
try {
    & $python -m uvicorn app.main:create_app --factory --app-dir backend --host 127.0.0.1 --port 18080 --no-access-log
    if ($LASTEXITCODE -ne 0) { throw "El backend termino con codigo $LASTEXITCODE" }
} finally { Pop-Location }
