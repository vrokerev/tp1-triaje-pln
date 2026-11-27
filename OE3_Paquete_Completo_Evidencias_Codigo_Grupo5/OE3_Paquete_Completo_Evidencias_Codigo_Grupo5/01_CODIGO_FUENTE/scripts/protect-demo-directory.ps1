param([Parameter(Mandatory=$true)][string]$Directory)
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$target = [IO.Path]::GetFullPath($Directory)
$allowed = @((Join-Path $projectRoot 'docs\local'), (Join-Path $projectRoot '.local'))
$inside = $false
foreach ($base in $allowed) {
    if ($target -eq $base -or $target.StartsWith($base + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { $inside = $true }
}
if (-not $inside) { throw 'La ruta privada no pertenece al proyecto.' }
New-Item -ItemType Directory -Force -Path $target | Out-Null
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$acl = Get-Acl -LiteralPath $target
$acl.SetAccessRuleProtection($true, $false)
foreach ($entry in @($acl.Access)) { $acl.RemoveAccessRuleSpecific($entry) }
$rule = New-Object Security.AccessControl.FileSystemAccessRule($sid, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
$acl.AddAccessRule($rule)
# Persistir solamente la DACL modificada, sin solicitar privilegios de auditoría SACL.
if ($PSVersionTable.PSVersion.Major -ge 6) {
    [IO.FileSystemAclExtensions]::SetAccessControl([IO.DirectoryInfo]::new($target), $acl)
} else { ([IO.DirectoryInfo]::new($target)).SetAccessControl($acl) }
$file = Join-Path $target 'ACCESOS_DEMO_LOCAL.txt'
if (Test-Path -LiteralPath $file) {
    $fileAcl = Get-Acl -LiteralPath $file
    $fileAcl.SetAccessRuleProtection($true, $false)
    foreach ($entry in @($fileAcl.Access)) { $fileAcl.RemoveAccessRuleSpecific($entry) }
    $fileAcl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($sid, 'FullControl', 'Allow')))
    if ($PSVersionTable.PSVersion.Major -ge 6) {
        [IO.FileSystemAclExtensions]::SetAccessControl([IO.FileInfo]::new($file), $fileAcl)
    } else { ([IO.FileInfo]::new($file)).SetAccessControl($fileAcl) }
}
$actual = Get-Acl -LiteralPath $target
if (-not $actual.AreAccessRulesProtected -or @($actual.Access).Count -ne 1) { throw 'No se pudo verificar la restricción de permisos.' }
if (Test-Path -LiteralPath $file) {
    $actualFile = Get-Acl -LiteralPath $file
    if (-not $actualFile.AreAccessRulesProtected -or @($actualFile.Access).Count -ne 1 -or $actualFile.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) { throw 'No se pudo verificar la protección del archivo.' }
}
Write-Host 'Directorio privado: acceso restringido al usuario local.'
