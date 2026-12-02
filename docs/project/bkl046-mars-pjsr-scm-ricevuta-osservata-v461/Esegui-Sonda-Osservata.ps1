[CmdletBinding()]
param(
    [ValidateSet('Inspect','Fixture','RegisterAndRun','Verify')][string]$Mode = 'Inspect'
)

$ErrorActionPreference = 'Stop'
$root = 'O:\BKL046-MARS-PJSR-SCM-sonda-v418'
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
if ($Mode -eq 'Verify') {
    & $verify -Mode After -EarliestUtc (Read-Intent $intent)
    return
}

$principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if ($PSVersionTable.PSEdition -cne 'Desktop' -or !$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'PJSR_ONE_SHOT_DESKTOP_ADMIN'
}
Confirm-Start $inspection (Test-Path -LiteralPath $intent)
$protected = 'C:\Program Files\DSG-MARS-PJSR-Transition'
$entry = Join-Path $protected 'avvia_sonda.py'
$entryPin = '7dcbb0adaf36209dce47e7abee3f70b05c93d0c03450d6e9626209f8e310a744'
$requirements = @{
    'avvia_sonda.py' = $entryPin
    'ricevuta_osservata.py' = 'c8d6a125747256caa4f331e7db97ee9671a17b18473fc44fc78a6b88355bc685'
    'preosservazione.py' = '60ba5e43e08057c1869d189e0db6df9d03fda44d8fb431a9d6cabed9e09e82f9'
    'lega.py' = 'c885ef5a73affff047a0abe2741df7012497c70c8c28e36ee3642ca01a5990f8'
    'intento.py' = 'a795f1ed23aded300e74980f9e7212b1b9d126f646a75a50be69b803d530e996'
    'custodia_r4.py' = '35f7dadbd0c18d6f3ff0c384e5c35a6c0abc3a8fcf5354cc379d74e23a9c3de0'
    'acl_bootstrap.py' = '314a54abd340c3678ecb010d475739a77f8ce83fe31e42c1e5bbefc441a21ea5'
    'r4_access.py' = '541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124'
    'ricevuta.py' = '6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5'
    'osserva.py' = '1657d659e99717e8b95061d2d5899ff6dab5fc7bc9485da45acda021f691dde4'
    'osserva-servizio.py' = 'd12b2e4db9adddcb0417e16226e89338bf90f4f9b61dfdcca0e5021de13e4650'
    'verifica-sonda.ps1' = '3ae99592fce7b6b947cba5fa0c888389f2ed40ca0d4b2f40e082cb52d9721949'
}
$dir = Get-Item -LiteralPath $protected -Force
if (!$dir.PSIsContainer -or ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'PJSR_ONE_SHOT_PROTECTED_DIRECTORY'
}
foreach ($name in $requirements.Keys) {
    $file = Get-Item -LiteralPath (Join-Path $protected $name) -Force
    if ($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        (Get-FileHash -LiteralPath $file.FullName).Hash -ine $requirements[$name]) {
        throw 'PJSR_ONE_SHOT_PROTECTED_INPUT'
    }
}
foreach ($name in @('probe-dispatch.json','probe-terminal.json')) {
    if (Test-Path -LiteralPath (Join-Path $protected $name)) {throw 'PJSR_ONE_SHOT_PREVIOUS_ATTEMPT'}
}
if (!$inspection.servicePresent) {
    $registered = & $install -Mode Register -ManifestSha256 $manifest | ConvertFrom-Json
    if ($registered.registered -cne $true -or $registered.serviceStarted -cne $false -or
        $registered.canonicalWritten -cne $false) { throw 'PJSR_ONE_SHOT_REGISTRATION_RESULT' }
}
$null = & $verify -Mode Before
$python = Join-Path $target 'runtime\python\python.exe'
if ((Get-FileHash -LiteralPath $python).Hash -ine 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') {
    throw 'PJSR_ONE_SHOT_OBSERVER_PYTHON_PIN'
}
$null = New-Intent $intent
& $python -I -S -B $entry
if ($LASTEXITCODE -ne 0) {throw ('PJSR_ONE_SHOT_OBSERVED_EXIT ' + $LASTEXITCODE)}
