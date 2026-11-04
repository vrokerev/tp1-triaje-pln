param([switch]$InstallBrowser)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$nodeDir = Join-Path $projectRoot '.tools/node-v24.22.1-win-x64'
$oldPath = $env:PATH
$oldBrowsers = $env:PLAYWRIGHT_BROWSERS_PATH
try {
    $env:PATH = "$nodeDir;$oldPath"
    $env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $projectRoot '.local/playwright'
    Push-Location $projectRoot
    try {
        $cli = Join-Path $projectRoot 'frontend/node_modules/@playwright/test/cli.js'
        if ($InstallBrowser) { & (Join-Path $nodeDir 'node.exe') $cli install chromium }
        else { & (Join-Path $nodeDir 'node.exe') $cli test --config tests/playwright.config.ts }
        if ($LASTEXITCODE -ne 0) { throw "Playwright terminó con código $LASTEXITCODE" }
    } finally { Pop-Location }
} finally {
    $env:PATH = $oldPath
    $env:PLAYWRIGHT_BROWSERS_PATH = $oldBrowsers
}
