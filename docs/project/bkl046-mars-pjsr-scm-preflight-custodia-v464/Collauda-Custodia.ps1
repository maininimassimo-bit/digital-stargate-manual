[CmdletBinding()]
param([Parameter(Mandatory)][string]$Destination)

$ErrorActionPreference='Stop'
$root='O:\BKL046-MARS-PJSR-SCM-preflight-custodia-v464'
$base='O:\BKL046-MARS-PJSR-SCM-pacchetto-admin-v462'
$input=Join-Path $root 'Verifica-Custodia.ps1'
$install=Join-Path $base 'Installa-Custodia-Sonda.ps1'
if ((Get-FileHash -LiteralPath $input).Hash -ine '7D83CE589DAD461C11B63C64AB5861948D9354E585EF0A44FAC974E11F4605E9' -or
    (Get-FileHash -LiteralPath $install).Hash -ine '955F9021671EF99EBA656C224E3551C1D8544475E1C9B9338697BFE85FE2FA4A'){
    throw 'FIXTURE_PIN'
}
$source=[IO.File]::ReadAllText($install)
$separator=$source.IndexOf('# ENTRY - this block has no SCM dependency.',[StringComparison]::Ordinal)
if ($separator -lt 0) {throw 'FIXTURE_SOURCE'}
. ([scriptblock]::Create($source.Substring(0,$separator)))
. ([scriptblock]::Create([IO.File]::ReadAllText($input)))
$bundle=Read-Package $base
$entries=(Get-Content -LiteralPath (Join-Path $base 'manifest.json') -Raw | ConvertFrom-Json).files
$owner=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$lab=Join-Path $root ('fixture-' + [Guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $lab
$target=Join-Path $lab $adminRootName
$called=[pscustomobject]@{count=0}
$alias=Join-Path $lab 'hardlink'
$leaf=Join-Path $target 'avvia_sonda.py'
try {
    $null=Install-Tree $lab $adminRootName $owner $bundle
    try {
        Invoke-MarsProductionCustody $entries { $called.count++ }
        throw 'FIXTURE_PRODUCTION_ALLOWED'
    } catch { if ($_.Exception.Message -cne 'MARS_INPUT_PRODUCTION_ADMIN') {throw} }
    $result=Invoke-MarsHandleCustody $target $entries $owner {
        $called.count++
        # The real Python caller acquires this file exclusively after preflight.
        $lock=[IO.File]::Open((Join-Path $target 'transition.lock'),'Open','Read','None')
        try { if ($lock.Length -lt 1) {throw 'FIXTURE_EMPTY_LOCK'} }
        finally { $lock.Dispose() }
        try {
            $writer=[IO.File]::Open($leaf,'Open','Write','ReadWrite')
            $writer.Dispose()
            throw 'FIXTURE_WRITE_OPEN_ALLOWED'
        } catch {
            if ($_.Exception.GetBaseException().HResult -ne -2147024864) {throw}
        }
        try {
            $copy=Join-Path $lab 'rename-disallowed'
            [IO.Directory]::Move($target,$copy)
            throw 'FIXTURE_RENAME_ALLOWED'
        } catch {
            $win32=$_.Exception.GetBaseException().HResult
            if ($win32 -notin @(-2147024891,-2147024864)) {throw}
        }
        'verified_callback'
    }
    if ($result -cne 'verified_callback' -or $called.count -ne 1) {throw 'FIXTURE_CALLBACK'}
    $writer=[IO.File]::Open($leaf,'Open','Write','ReadWrite')
    $writer.Dispose()
    try {
        Invoke-MarsHandleCustody $target $entries 'S-1-5-32-544' { $called.count++ }
        throw 'FIXTURE_WRONG_OWNER_ALLOWED'
    } catch { if ($_.Exception.Message -cne 'MARS_INPUT_ACL') {throw} }
    $original=Load-Bytes $leaf 131072
    $cleanSddl="O:${owner}D:P(A;;FA;;;$owner)(A;;FA;;;SY)"
    function New-FixtureLeaf([string]$Sddl) {
        $fs=[Security.AccessControl.FileSecurity]::new()
        $fs.SetSecurityDescriptorSddlForm($Sddl)
        [IO.File]::Delete($leaf)
        $stream=[IO.FileStream]::new($leaf,[IO.FileMode]::CreateNew,
            [Security.AccessControl.FileSystemRights]::Write,[IO.FileShare]::None,65536,
            [IO.FileOptions]::WriteThrough,$fs)
        try { $stream.Write($original,0,$original.Length); $stream.Flush($true) }
        finally { $stream.Dispose() }
    }
    New-FixtureLeaf ($cleanSddl + '(A;;0x1200a9;;;BU)')
    try {
        Invoke-MarsHandleCustody $target $entries $owner { $called.count++ }
        throw 'FIXTURE_EXTRA_GRANT_ALLOWED'
    } catch { if ($_.Exception.Message -cne 'MARS_INPUT_ACL') {throw} }
    New-FixtureLeaf $cleanSddl
    $null=New-Item -ItemType HardLink -Path $alias -Target $leaf
    try {
        Invoke-MarsHandleCustody $target $entries $owner { $called.count++ }
        throw 'FIXTURE_HARDLINK_ALLOWED'
    } catch { if ($_.Exception.GetBaseException().Message -cne 'MARS_INPUT_OBJECT_KIND') {throw} }
    [IO.File]::Delete($alias)
    [IO.File]::WriteAllText($leaf,'fixture changed')
    try {
        Invoke-MarsHandleCustody $target $entries $owner { $called.count++ }
        throw 'FIXTURE_DIFF_ALLOWED'
    } catch { if ($_.Exception.Message -cne 'MARS_INPUT_CONTENT') {throw} }
    if ($called.count -ne 1) {throw 'FIXTURE_BAD_INPUT_REACHED_CALLBACK'}
} finally {
    if (Test-Path -LiteralPath $alias -PathType Leaf) { [IO.File]::Delete($alias) }
    if (Test-Path -LiteralPath $target -PathType Container) {
        foreach ($name in $bundle.Keys) {
            $item=Join-Path $target $name
            if (Test-Path -LiteralPath $item -PathType Leaf) { [IO.File]::Delete($item) }
        }
        [IO.Directory]::Delete($target)
    }
    [IO.Directory]::Delete($lab)
}
$report=[ordered]@{
    schema='BKL046_MARS_PROTECTED_PREFLIGHT_FIXTURE_V1'
    inspectedFiles=13
    nativeIdentityAndDaclRead=$true
    exclusiveTransitionLockAcquiredInsideCallback=$true
    callbackWhileInputHeld=$true
    concurrentInputWriteRejected=$true
    concurrentRootRenameRejected=$true
    writeReleasedAfterCallback=$true
    wrongOwnerRejected=$true
    additionalAceRejected=$true
    hardLinkRejected=$true
    changedContentRejected=$true
    noInvalidInputReachedCallback=$true
    ordinaryProductionRefused=$true
    ownerSubstitutedInFixture=$true
    productionAclQualified=$false
    scmChanged=$false
    nativeStarted=$false
}
$bytes=[Text.UTF8Encoding]::new($false).GetBytes((($report|ConvertTo-Json -Depth 3)+"`n"))
$stream=[IO.File]::Open($Destination,'CreateNew','Write','None')
try { $stream.Write($bytes,0,$bytes.Length); $stream.Flush($true) }
finally { $stream.Dispose() }
