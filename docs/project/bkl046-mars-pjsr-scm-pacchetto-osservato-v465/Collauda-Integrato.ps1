[CmdletBinding()]
param([Parameter(Mandatory)][string]$Destination)

$ErrorActionPreference='Stop'
$root='O:\BKL046-MARS-PJSR-SCM-pacchetto-osservato-v465'
function Load-Pinned([string]$Name,[string]$Expected) {
    $path=Join-Path $root $Name
    $raw=[IO.File]::ReadAllBytes($path)
    $hasher=[Security.Cryptography.SHA256]::Create()
    try { $actual=[BitConverter]::ToString($hasher.ComputeHash($raw)).Replace('-','').ToLowerInvariant() }
    finally { $hasher.Dispose() }
    if ($actual -cne $Expected) {throw 'FIXTURE_PIN'}
    [Text.UTF8Encoding]::new($false,$true).GetString($raw)
}

$installerSource=Load-Pinned 'Installa-Custodia-Sonda.ps1' '95ab3cb9e57a8cdd13146c980672fcbda137b8fbbfde3d54e7a75eb4e5b9a246'
$starterSource=Load-Pinned 'Esegui-Sonda-Osservata.ps1' '825ddcf5a9d8b8e0848fd789d911cedb6bd6273326c155321551883db14a4032'
$guardSource=Load-Pinned 'Verifica-Custodia.ps1' '7d83ce589dad461c11b63c64ab5861948d9354e585ef0a44fac974e11f4605e9'
$manifestSource=Load-Pinned 'manifest.json' '5f0235badaeaa3b315b9b5221f02115aa0212a3b202cdd774666ce575f0833b8'
$inspect=(& ([scriptblock]::Create($installerSource)) -Mode Inspect) | ConvertFrom-Json
$observe=(& ([scriptblock]::Create($starterSource)) -Mode Inspect) | ConvertFrom-Json
if ($inspect.verifiedFiles -ne 14 -or $inspect.targetPresent -or $observe.servicePresent -or
    $observe.targetPresent -or $observe.sourceFilesVerified -ne 800) {throw 'FIXTURE_INSPECT'}
try {& ([scriptblock]::Create($starterSource)) -Mode RegisterAndRun;throw 'FIXTURE_ORDINARY_START'}
catch {if ($_.Exception.Message -cne 'PJSR_ONE_SHOT_DESKTOP_ADMIN') {throw}}
. ([scriptblock]::Create($installerSource.Substring(0,$installerSource.IndexOf('# ENTRY - this block',[StringComparison]::Ordinal))))
. ([scriptblock]::Create($starterSource.Substring(0,$starterSource.IndexOf('# FIRST-PROBE ENTRY',[StringComparison]::Ordinal))))
. ([scriptblock]::Create($guardSource))
$bundle=Read-Package $root
$files=($manifestSource|ConvertFrom-Json).files
$owner=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$lab=Join-Path $root ('integrata-' + [Guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $lab
$admin=Join-Path $lab $adminRootName
$intent=Join-Path $lab 'start-intent.json'
$events=[Collections.Generic.List[string]]::new()
$view=[pscustomobject]@{computer='DSG-SHARED';activeSha256=$active;manifestFiles=800;
    servicePresent=$false;targetPresent=$false;resultPresent=$false;started=$false}
$switches=[pscustomobject]@{privilege=$true}

function Try-ObservedStart([string]$ExpectedOwner) {
    Invoke-MarsHandleCustody $admin $files $ExpectedOwner {
        Invoke-FirstObservedProbe {
            $events.Add('inspect')
            $view
        } {
            $events.Add('register')
            $entry=Join-Path $admin 'avvia_sonda.py'
            try {
                $h=[IO.File]::Open($entry,'Open','Write','ReadWrite')
                $h.Dispose()
                throw 'FIXTURE_REGISTER_WITHOUT_CUSTODY'
            } catch {
                if ($_.Exception.GetBaseException().HResult -ne -2147024864) {throw}
            }
            [pscustomobject]@{registered=$true;serviceStarted=$false;canonicalWritten=$false}
        } {
            $events.Add('before')
        } {
            $events.Add('privilege')
            [pscustomobject]@{privilegeAvailable=$switches.privilege;serviceStarted=$false}
        } {
            $events.Add('intent')
            New-Intent $intent
        } {
            $events.Add('launch')
            $null=Read-Intent $intent
            'stub_proved'
        }
    }
}

try {
    $null=Install-Tree $lab $adminRootName $owner $bundle
    try {Try-ObservedStart 'S-1-5-32-544';throw 'FIXTURE_OWNER_NO_REJECTION'}
    catch {if ($_.Exception.Message -cne 'MARS_INPUT_ACL' -or $events.Count) {throw}}
    $view.servicePresent=$true
    $view.targetPresent=$true
    try {Try-ObservedStart $owner;throw 'FIXTURE_EXISTING_SERVICE_USED'}
    catch {if ($_.Exception.Message -cne 'PJSR_ONE_SHOT_FRESH_SERVICE_REQUIRED' -or ($events -join ',') -cne 'inspect') {throw}}
    $view.servicePresent=$false
    $view.targetPresent=$false
    $events.Clear()
    $switches.privilege=$false
    try {Try-ObservedStart $owner;throw 'FIXTURE_PRIVILEGE_BYPASS'}
    catch {
        if ($_.Exception.Message -cne 'PJSR_ONE_SHOT_OBSERVER_PRIVILEGE' -or
            ($events -join ',') -cne 'inspect,register,before,privilege' -or (Test-Path -LiteralPath $intent)) {throw}
    }
    $events.Clear()
    $switches.privilege=$true
    $result=Try-ObservedStart $owner
    if ($result -cne 'stub_proved' -or ($events -join ',') -cne 'inspect,register,before,privilege,intent,launch') {throw 'FIXTURE_SEQUENCE'}
    $events.Clear()
    try {Try-ObservedStart $owner;throw 'FIXTURE_REPEATED_ATTEMPT'}
    catch {if ($_.Exception.Message -cne 'PJSR_ONE_SHOT_PREVIOUS_ATTEMPT' -or ($events -join ',') -cne 'inspect') {throw}}
} finally {
    if (Test-Path -LiteralPath $intent -PathType Leaf) { [IO.File]::Delete($intent) }
    if (Test-Path -LiteralPath $admin -PathType Container) {
        foreach ($name in $bundle.Keys) {
            $item=Join-Path $admin $name
            if (Test-Path -LiteralPath $item -PathType Leaf) { [IO.File]::Delete($item) }
        }
        [IO.Directory]::Delete($admin)
    }
    [IO.Directory]::Delete($lab)
}

$record=[ordered]@{
    schema='BKL046_MARS_INTEGRATED_PROBE_FIXTURE_V1'
    sourceFiles=800
    protectedFiles=14
    invalidCustodyPreventedRegistration=$true
    inputsHeldThroughRegistrationAndLaunch=$true
    existingServiceRejected=$true
    privilegeAbsentNoIntentOrLaunch=$true
    persistedIntentBlocksSecondAttempt=$true
    testedPs51=$PSVersionTable.PSVersion.Major -eq 5
    actualScmSimulated=$true
    elevatedPrivilegeQualified=$false
    serviceRegistered=$false
    serviceStarted=$false
    pixInsightStarted=$false
}
$bytes=[Text.UTF8Encoding]::new($false).GetBytes((($record|ConvertTo-Json -Depth 3)+"`n"))
$stream=[IO.File]::Open($Destination,'CreateNew','Write','None')
try { $stream.Write($bytes,0,$bytes.Length); $stream.Flush($true) }
finally { $stream.Dispose() }
