# Node portable SOLO en .tools; no modifica PATH persistente, registro o instalación global.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$toolsDir = Join-Path $projectRoot '.tools'
$nodeDir = Join-Path $toolsDir 'node-v24.22.1-win-x64'
if (Test-Path -LiteralPath (Join-Path $nodeDir 'node.exe')) {
    Write-Host 'Node portable del proyecto ya está disponible.'
    exit 0
}
New-Item -ItemType Directory -Force -Path $toolsDir | Out-Null
$archive = Join-Path $toolsDir 'node-v24.22.1-win-x64.zip'
$expectedSha256 = 'd2046d28c2c3dcd211ac5145c0bf30e2047ef9dfb306693c8c6e2eccd8b95fa5'
Invoke-WebRequest -UseBasicParsing -Uri 'https://nodejs.org/dist/v24.22.1/node-v24.22.1-win-x64.zip' -OutFile $archive
if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedSha256) {
    throw 'La descarga no coincide con SHA-256 oficial. No se ejecutará.'
}
Expand-Archive -LiteralPath $archive -DestinationPath $toolsDir
Write-Host 'Node 24.22.1 portable verificado en .tools. No se cambió Node global.'
