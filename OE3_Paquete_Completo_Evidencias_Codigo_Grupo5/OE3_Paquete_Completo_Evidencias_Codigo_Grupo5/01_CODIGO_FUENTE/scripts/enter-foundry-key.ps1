# Interactive local secret entry only. No model invocation or credential output.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$privateEnv = Join-Path $projectRoot '.env'
if (-not (Test-Path -LiteralPath $privateEnv)) { throw 'Falta el .env privado existente.' }
Push-Location $projectRoot
try {
    & git check-ignore --quiet -- .env
    if ($LASTEXITCODE -ne 0 -or (& git ls-files -- .env)) { throw '.env debe estar excluido de Git.' }
    Write-Host 'Introduzca la clave API existente del recurso Foundry. La entrada permanece oculta.'
    $secureKey = Read-Host 'FOUNDRY_API_KEY' -AsSecureString
    try {
        $credential = [System.Net.NetworkCredential]::new('', $secureKey)
        $env:TP1_PRIVATE_KEY_INPUT = $credential.Password
        @'
import os
from pathlib import Path
from dotenv import set_key
key = os.environ.pop("TP1_PRIVATE_KEY_INPUT", "")
if len(key) < 32 or any(c.isspace() for c in key):
    raise SystemExit("Entrada no válida; no se cambió el archivo.")
set_key(Path.cwd() / ".env", "FOUNDRY_API_KEY", key, quote_mode="auto")
print("Clave guardada exclusivamente en .env; no se ejecutó ninguna inferencia.")
'@ | & (Join-Path $projectRoot '.venv/Scripts/python.exe') -X utf8 -
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo guardar la entrada privada.' }
    } finally {
        Remove-Item Env:TP1_PRIVATE_KEY_INPUT -ErrorAction SilentlyContinue
        $credential = $null
        if ($secureKey) { $secureKey.Dispose() }
    }
} finally { Pop-Location }
