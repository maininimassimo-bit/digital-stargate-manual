[CmdletBinding()]
param([Parameter(Mandatory)][string]$Destination)

$ErrorActionPreference='Stop'
$root='O:\BKL046-MARS-PJSR-SCM-pacchetto-admin-v462'
$path=Join-Path $root 'Installa-Custodia-Sonda.ps1'
if ((Get-FileHash -LiteralPath $path).Hash -ine '955f9021671ef99eba656c224e3551c1d8544475e1c9b9338697bfe85fe2fa4a') {
    throw 'FIXTURE_INSTALLER_PIN'
}
$source=[IO.File]::ReadAllText($path)
$script=[scriptblock]::Create($source)
$inspection=& $script -Mode Inspect | ConvertFrom-Json
if ($inspection.verifiedFiles -ne 13 -or $inspection.targetPresent -or $inspection.serviceStarted) {throw 'FIXTURE_INSPECT'}
try { & $script -Mode Install; throw 'FIXTURE_TOKEN_ACCEPTED' }
catch { if ($_.Exception.Message -cne 'PJSR_ADMIN_LAYOUT_ELEVATED_DESKTOP') {throw} }
$separator=$source.IndexOf('# ENTRY - this block has no SCM dependency.',[StringComparison]::Ordinal)
if ($separator -lt 0) {throw 'FIXTURE_SOURCE'}
. ([scriptblock]::Create($source.Substring(0,$separator)))
$bundle=Read-Package $root
$owner=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
if ($owner -eq 'S-1-5-32-544') {throw 'FIXTURE_OWNER'}
$lab=Join-Path $root ('fixture-' + [Guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $lab
$destinationPath=Join-Path $lab $adminRootName
try {
    $outcome=Install-Tree $lab $adminRootName $owner $bundle
    if ($outcome.verifiedFiles -ne 13 -or $outcome.serviceRegistered -or $outcome.registryWritten) {throw 'FIXTURE_OUTCOME'}
    try { Install-Tree $lab $adminRootName $owner $bundle; throw 'FIXTURE_TARGET_REPLACED' }
    catch { if ($_.Exception.Message -cne 'PJSR_ADMIN_LAYOUT_EXISTS') {throw} }
    $dir=Get-Acl -LiteralPath $destinationPath
    try { New-DirectoryExclusive $destinationPath $dir; throw 'FIXTURE_CREATE_EXISTING' }
    catch {
        $errorDetails=$_.Exception.GetBaseException()
        if ($errorDetails -isnot [ComponentModel.Win32Exception] -or $errorDetails.NativeErrorCode -ne 183) {throw}
    }
    $test=Join-Path $destinationPath 'transition.lock'
    $f=Get-Acl -LiteralPath $test
    Assert-Tree $destinationPath $bundle $dir $f
    [IO.File]::WriteAllText($test,'modified fixture')
    try { Assert-Tree $destinationPath $bundle $dir $f; throw 'FIXTURE_TAMPER_ACCEPTED' }
    catch { if ($_.Exception.Message -cne 'PJSR_ADMIN_LAYOUT_READBACK') {throw} }
} finally {
    if (Test-Path -LiteralPath $destinationPath) {
        foreach ($name in $bundle.Keys) {
            $leaf=Join-Path $destinationPath $name
            if (Test-Path -LiteralPath $leaf -PathType Leaf) { [IO.File]::Delete($leaf) }
        }
        [IO.Directory]::Delete($destinationPath)
    }
    [IO.Directory]::Delete($lab)
}
$report=[ordered]@{
    schema='BKL046_MARS_PROBE_ADMIN_LAYOUT_FIXTURE_V1'
    installManifestSha256=$manifestPin
    filesVerified=13
    directoryAndFileDaclVerified=$true
    existingDirectoryRefusedWith=183
    existingTargetPreserved=$true
    changedLockReadbackRejected=$true
    installFromOrdinaryTokenRejected=$true
    fixtureOwnerSubstituted=$true
    productionOwnerTested=$false
    serviceRegistered=$false
    serviceStarted=$false
    registryWritten=$false
}
$bytes=[Text.UTF8Encoding]::new($false).GetBytes((($report|ConvertTo-Json -Depth 3)+"`n"))
$stream=[IO.File]::Open($Destination,'CreateNew','Write','None')
try { $stream.Write($bytes,0,$bytes.Length); $stream.Flush($true) }
finally { $stream.Dispose() }
