param([ValidateSet('install','dev','build','test','preview','audit')][string]$Action = 'dev')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$nodeDir = Join-Path $projectRoot '.tools/node-v24.22.1-win-x64'
if (-not (Test-Path -LiteralPath (Join-Path $nodeDir 'node.exe'))) {
    throw 'Ejecute scripts/setup-node.ps1 para preparar Node portable del proyecto.'
}
$oldPath = $env:PATH
try {
    $env:PATH = "$nodeDir;$oldPath"
    Push-Location (Join-Path $projectRoot 'frontend')
    try {
        if ($Action -eq 'install') { & (Join-Path $nodeDir 'npm.cmd') ci }
        elseif ($Action -eq 'audit') { & (Join-Path $nodeDir 'npm.cmd') audit }
        else { & (Join-Path $nodeDir 'npm.cmd') run $Action }
        if ($LASTEXITCODE -ne 0) { throw "npm terminó con código $LASTEXITCODE" }
    } finally { Pop-Location }
} finally { $env:PATH = $oldPath }
