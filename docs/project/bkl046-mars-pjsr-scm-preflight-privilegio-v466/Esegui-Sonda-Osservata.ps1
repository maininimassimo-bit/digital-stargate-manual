[CmdletBinding()]
param(
    [ValidateSet('Inspect','Fixture','RegisterAndRun')][string]$Mode = 'Inspect'
)

$ErrorActionPreference = 'Stop'
$root = 'O:\BKL046-MARS-PJSR-SCM-pacchetto-osservato-v465'
$manifest = 'd5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146'
$active = '8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a'
$service = 'DSGMarsPjsrIssuer'
$target = 'C:\Program Files\DSG-MARS-PJSR-1719-Control'
$intent = Join-Path $target 'start-intent.json'
$installerPath = 'O:\BKL046-MARS-PJSR-commissioning-v375\installa-sonda.ps1'
$verifyPath = 'O:\BKL046-MARS-PJSR-SCM-riscontro-v390\verifica-sonda.ps1'

function Verified-Block([string]$Path, [string]$Expected) {
    $file = Get-Item -LiteralPath $Path -Force
    if ($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        $file.Length -gt 1MB) { throw 'PJSR_ONE_SHOT_SOURCE' }
    $bytes = [IO.File]::ReadAllBytes($Path)
    $hasher = [Security.Cryptography.SHA256]::Create()
    try { $actual = [BitConverter]::ToString($hasher.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() }
    finally { $hasher.Dispose() }
    if ($actual -cne $Expected) { throw 'PJSR_ONE_SHOT_SOURCE_PIN' }
    [scriptblock]::Create([Text.UTF8Encoding]::new($false,$true).GetString($bytes))
}

function Confirm-Target($Inspection) {
    if ($Inspection.computer -cne 'DSG-SHARED' -or
        $Inspection.activeSha256 -cne $active -or $Inspection.manifestFiles -ne 800 -or
        $Inspection.servicePresent -isnot [bool] -or $Inspection.targetPresent -isnot [bool] -or
        $Inspection.servicePresent -cne $Inspection.targetPresent -or
        $Inspection.resultPresent -isnot [bool] -or $Inspection.started -cne $false) {
        throw 'PJSR_ONE_SHOT_TARGET_STATE'
    }
}

function Confirm-Start($Inspection, [bool]$HaveIntent) {
    Confirm-Target $Inspection
    if ($HaveIntent -or $Inspection.resultPresent) {
        throw 'PJSR_ONE_SHOT_PREVIOUS_ATTEMPT'
    }
}

function New-Intent([string]$Path) {
    $utc = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ss.fffffffZ',[Globalization.CultureInfo]::InvariantCulture)
    $attempt = [ordered]@{
        schema = 'BKL046_PJSR_PROBE_START_INTENT_V1'
        host = 'DSG-SHARED'
        service = $service
        startedNotBeforeUtc = $utc
        activeSha256 = $active
        commissioningManifestSha256 = $manifest
    }
    $raw = [Text.UTF8Encoding]::new($false).GetBytes(($attempt | ConvertTo-Json -Compress))
    $stream = [IO.FileStream]::new($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $stream.Write($raw,0,$raw.Length); $stream.Flush($true) }
    finally { $stream.Dispose() }
    $utc
}

function Read-Intent([string]$Path) {
    $file = Get-Item -LiteralPath $Path -Force
    if ($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        $file.Length -lt 1 -or $file.Length -gt 2048) { throw 'PJSR_ONE_SHOT_ATTEMPT_FILE' }
    $raw = Get-Content -LiteralPath $Path -Raw
    $attempt = $raw | ConvertFrom-Json
    $stamp = [regex]::Match($raw,'"startedNotBeforeUtc"\s*:\s*"(?<utc>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{7}Z)"')
    $wanted = 'activeSha256,commissioningManifestSha256,host,schema,service,startedNotBeforeUtc'
    if ((($attempt.PSObject.Properties.Name | Sort-Object) -join ',') -cne $wanted) { throw 'PJSR_ONE_SHOT_ATTEMPT_SCOPE' }
    if ($attempt.schema -cne 'BKL046_PJSR_PROBE_START_INTENT_V1' -or $attempt.host -cne 'DSG-SHARED' -or
        $attempt.service -cne $service -or $attempt.activeSha256 -cne $active -or
        $attempt.commissioningManifestSha256 -cne $manifest -or
        !$stamp.Success) {
        throw 'PJSR_ONE_SHOT_ATTEMPT_SCOPE'
    }
    $stamp.Groups['utc'].Value
}

if ([Environment]::MachineName -ine 'DSG-SHARED') { throw 'PJSR_ONE_SHOT_HOST' }
$install = Verified-Block $installerPath 'e2b298b558eae1b7256abd27829b2061388aed34d26b44f8d6f5979ba885689c'
$verify = Verified-Block $verifyPath '3ae99592fce7b6b947cba5fa0c888389f2ed40ca0d4b2f40e082cb52d9721949'

if ($Mode -eq 'Fixture') {
    $fixture = [pscustomobject]@{computer='DSG-SHARED';activeSha256=$active;manifestFiles=800;
        servicePresent=$false;targetPresent=$false;resultPresent=$false;started=$false}
    Confirm-Start $fixture $false
    try { Confirm-Start $fixture $true; throw 'FIXTURE_WRONG_ACCEPT' }
    catch { if ($_.Exception.Message -cne 'PJSR_ONE_SHOT_PREVIOUS_ATTEMPT') { throw } }
    $fixture.resultPresent = $true
    try { Confirm-Start $fixture $false; throw 'FIXTURE_WRONG_ACCEPT' }
    catch { if ($_.Exception.Message -cne 'PJSR_ONE_SHOT_PREVIOUS_ATTEMPT') { throw } }
    $fixture.resultPresent = $false
    $fixture.targetPresent = $true
    try { Confirm-Start $fixture $false; throw 'FIXTURE_WRONG_ACCEPT' }
    catch { if ($_.Exception.Message -cne 'PJSR_ONE_SHOT_TARGET_STATE') { throw } }
    $fixturePath = Join-Path $root ('fixture-intent-' + [guid]::NewGuid().ToString('N') + '.json')
    try {
        $stamp = New-Intent $fixturePath
        if ((Read-Intent $fixturePath) -cne $stamp) { throw 'FIXTURE_TIMESTAMP' }
        $old = [IO.File]::ReadAllText($fixturePath)
        try { $null = New-Intent $fixturePath; throw 'FIXTURE_OVERWRITE' }
        catch { if ($_.Exception.GetBaseException() -isnot [IO.IOException]) { throw } }
        if ([IO.File]::ReadAllText($fixturePath) -cne $old) { throw 'FIXTURE_INTENT_CHANGED' }
    } finally {
        if (Test-Path -LiteralPath $fixturePath) { [IO.File]::Delete($fixturePath) }
    }
    [ordered]@{mode='Fixture';rejected=@('priorIntent','priorResult','partialInstall','intentOverwrite');
        serviceStarted=$false;canonicalWritten=$false} | ConvertTo-Json -Compress
    return
}

function Invoke-FirstObservedProbe([scriptblock]$Inspect,[scriptblock]$Register,[scriptblock]$Before,
                                [scriptblock]$VerifyPrivilege,[scriptblock]$MakeIntent,[scriptblock]$Launch) {
    $observed = & $Inspect
    Confirm-Start $observed (Test-Path -LiteralPath $intent)
    if ($observed.servicePresent -or $observed.targetPresent) {throw 'PJSR_ONE_SHOT_FRESH_SERVICE_REQUIRED'}
    $registered = & $Register
    if ($registered.registered -cne $true -or $registered.serviceStarted -cne $false -or
        $registered.canonicalWritten -cne $false) {throw 'PJSR_ONE_SHOT_REGISTRATION_RESULT'}
    $null = & $Before
    $privilege = & $VerifyPrivilege
    if ($privilege.privilegeAvailable -cne $true -or $privilege.serviceStarted -cne $false) {
        throw 'PJSR_ONE_SHOT_OBSERVER_PRIVILEGE'
    }
    $null = & $MakeIntent
    & $Launch
}

# FIRST-PROBE ENTRY
$inspection = & $verify -Mode Inspect | ConvertFrom-Json
Confirm-Target $inspection
if ($Mode -eq 'Inspect') {
    $source = & $install -Mode Inspect -ManifestSha256 $manifest | ConvertFrom-Json
    if ($source.filesVerified -ne 800 -or $source.manifestSha256 -cne $manifest) {
        throw 'PJSR_ONE_SHOT_MANIFEST'
    }
    [ordered]@{mode='Inspect';servicePresent=$inspection.servicePresent;targetPresent=$inspection.targetPresent;
        resultPresent=$inspection.resultPresent;intentPresent=(Test-Path -LiteralPath $intent);
        sourceFilesVerified=$source.filesVerified;canonicalActiveSha256=$active;serviceStarted=$false} |
        ConvertTo-Json -Compress
    return
}

$principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if ($PSVersionTable.PSEdition -cne 'Desktop' -or !$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'PJSR_ONE_SHOT_DESKTOP_ADMIN'
}
$custody = Verified-Block (Join-Path $root 'Verifica-Custodia.ps1') '7d83ce589dad461c11b63c64ab5861948d9354e585ef0a44fac974e11f4605e9'
. $custody
$manifestBytes = [IO.File]::ReadAllBytes((Join-Path $root 'manifest.json'))
$hasher = [Security.Cryptography.SHA256]::Create()
try { $digest = [BitConverter]::ToString($hasher.ComputeHash($manifestBytes)).Replace('-','').ToLowerInvariant() }
finally { $hasher.Dispose() }
if ($digest -cne '5f0235badaeaa3b315b9b5221f02115aa0212a3b202cdd774666ce575f0833b8') {
    throw 'PJSR_ONE_SHOT_ADMIN_MANIFEST'
}
$descriptor = [Text.UTF8Encoding]::new($false,$true).GetString($manifestBytes) | ConvertFrom-Json
if ($descriptor.schema -cne 'BKL046_MARS_PROBE_ADMIN_LAYOUT_V1' -or $descriptor.host -cne 'DSG-SHARED' -or
    @($descriptor.files).Count -ne 14 -or $descriptor.serviceChanges -ne $false) {
    throw 'PJSR_ONE_SHOT_ADMIN_MANIFEST_SCOPE'
}

$preflight = Verified-Block 'O:\BKL046-MARS-PJSR-SCM-preflight-privilegio-v466\Verifica-Privilegio.ps1' 'a9dfa19bd773c384ad1ffc96e33e9275e3397b9077ac94cd1af1b6f6b3a2c353'
. $preflight
Invoke-MarsProductionCustody $descriptor.files {
    Confirm-MarsObserverPrivilege466
    $entry = 'C:\Program Files\DSG-MARS-PJSR-Transition\avvia_sonda.py'
    $python = Join-Path $target 'runtime\python\python.exe'
    $lease = [pscustomobject]@{handle=$null}
    try {
        Invoke-FirstObservedProbe {
            & $verify -Mode Inspect | ConvertFrom-Json
        } {
            & $install -Mode Register -ManifestSha256 $manifest | ConvertFrom-Json
        } {
            & $verify -Mode Before
        } {
            # The newly installed runtime was verified by Mode Before. Retain the same file against data changes.
            $leaseValue = [DsgMarsInput464]::OpenData($python)
            $lease.handle = $leaseValue
            $sha = [Security.Cryptography.SHA256]::Create()
            try { $actual = [BitConverter]::ToString($sha.ComputeHash($leaseValue)).Replace('-','').ToLowerInvariant() }
            finally { $sha.Dispose() }
            if ($actual -cne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') {
                throw 'PJSR_ONE_SHOT_OBSERVER_PYTHON_PIN'
            }
            $result = & $python -I -S -B $entry --verify-observer-privilege
            if ($LASTEXITCODE -ne 0) {throw 'PJSR_ONE_SHOT_OBSERVER_PRIVILEGE'}
            $result | ConvertFrom-Json
        } {
            New-Intent $intent
        } {
            $result = & $python -I -S -B $entry
            if ($LASTEXITCODE -ne 0) {throw ('PJSR_ONE_SHOT_OBSERVED_EXIT ' + $LASTEXITCODE)}
            $reply = $result | ConvertFrom-Json
            if ($reply.schema -cne 'BKL046_MARS_PROBE_OBSERVED_HANDOFF_V1' -or $reply.terminalObserved -cne $true -or
                $reply.activeSha256 -cne $active -or $reply.canonicallyAdmitted -cne $false -or
                $reply.pixInsightStarted -cne $false -or $reply.probeTerminalSha256 -cnotmatch '^[a-f0-9]{64}$') {
                throw 'PJSR_ONE_SHOT_OBSERVED_RESULT'
            }
            $reply | ConvertTo-Json -Compress
        }
    } finally {
        if ($lease.handle) { $lease.handle.Dispose(); $lease.handle=$null }
    }
}
