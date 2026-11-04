<#! Genera solo configuración privada del proyecto; no instala software ni modifica Windows. #>
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$envFile = Join-Path $projectRoot '.env'
if (Test-Path -LiteralPath $envFile) {
    Write-Host '.env ya existe; se conserva sin cambios.'
} else {
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $dbBytes = New-Object byte[] 24
        $blobBytes = New-Object byte[] 32
        $rng.GetBytes($dbBytes)
        $rng.GetBytes($blobBytes)
        $dbSecret = [BitConverter]::ToString($dbBytes).Replace('-', '').ToLowerInvariant()
        $blobSecret = [Convert]::ToBase64String($blobBytes)
    } finally { $rng.Dispose() }
    $lines = @(
        'POSTGRES_USER=tp1_local',
        'POSTGRES_DB=tp1',
        "POSTGRES_PASSWORD=$dbSecret",
        'POSTGRES_PORT=55432',
        "DATABASE_URL=postgresql+psycopg://tp1_local:${dbSecret}@127.0.0.1:55432/tp1",
        'CORS_ORIGINS=["http://127.0.0.1:5173","http://localhost:5173"]',
        'AZURITE_ACCOUNT_NAME=tp1local',
        "AZURITE_ACCOUNT_KEY=$blobSecret",
        "AZURITE_CONNECTION_STRING=DefaultEndpointsProtocol=http;AccountName=tp1local;AccountKey=$blobSecret;BlobEndpoint=http://127.0.0.1:10000/tp1local;"
    )
    [System.IO.File]::WriteAllLines($envFile, $lines, [System.Text.UTF8Encoding]::new($false))
    Write-Host '.env privado generado con secretos aleatorios locales (no se muestran).'
}
$frontendEnv = Join-Path $projectRoot 'frontend/.env'
if (-not (Test-Path -LiteralPath $frontendEnv)) {
    [System.IO.File]::WriteAllText($frontendEnv, "VITE_API_BASE_URL=http://127.0.0.1:18080`n", [System.Text.UTF8Encoding]::new($false))
}
