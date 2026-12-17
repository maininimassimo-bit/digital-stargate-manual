#Requires -Version 7.0
param([Parameter(Mandatory=$true)][string] $Summary)

$ErrorActionPreference = 'Stop'
$workspace = Split-Path -Parent $PSScriptRoot
$observer = Join-Path $workspace 'BKL046-R18-R2-Custodia-Riscontro-20261209\Osserva-R18.ps1'
$observerPin = '07AA5A400BC6D8DC9869CA163F458766C1E52DB7B1FA3E2C43E1CC693D097C33'
if ((Get-FileHash -LiteralPath $observer).Hash -ine $observerPin) { throw 'Osservatore difforme.' }
$original = Get-Content -LiteralPath $observer -Raw
$markerName = 'DSG-R18-R2-16EF11A02DEE8DB1A640B9A40C7F699F8D30481A7F2B343F7BB521D89724B5CD.json'
$realMarker = Join-Path $env:LOCALAPPDATA $markerName
$markerBefore = Test-Path -LiteralPath $realMarker
$scratch = (New-Item -ItemType Directory -Path (Join-Path $env:TEMP ('DSG-R18-collaudo-' + [guid]::NewGuid().ToString('N')))).FullName
$pwsh = Join-Path $PSHOME 'pwsh.exe'
$results = [ordered]@{}

function Replace-One($Text, $Old, $New) {
    $first = $Text.IndexOf($Old, [StringComparison]::Ordinal)
    if ($first -lt 0 -or $first -ne $Text.LastIndexOf($Old, [StringComparison]::Ordinal)) {
        throw 'Il punto di inserimento della replica non e univoco.'
    }
    $Text.Replace($Old, $New)
}

function Assignment($Variable, $Value) {
    $Variable + ' = ' + "'" + $Value.Replace("'", "''") + "'"
}

foreach ($scenario in 'valid','nonzero','absent','altered') {
    $folder = (New-Item -ItemType Directory -Path (Join-Path $scratch $scenario)).FullName
    $fixture = Join-Path $folder "$scenario.py"
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'testimone.py') -Destination $fixture
    $prior = Join-Path $workspace 'BKL046-R18-R2-Verifica-Rapporto-20261209'
    $precedente = (New-Item -ItemType Directory -Path (Join-Path $folder 'precedente')).FullName
    foreach ($item in 'verifica.py','collauda.py') {
        Copy-Item -LiteralPath (Join-Path $prior $item) -Destination (Join-Path $precedente $item)
    }

    $registry = (New-Item -ItemType Directory -Path (Join-Path $folder 'registro-fixture')).FullName
    $state = (New-Item -ItemType Directory -Path (Join-Path $registry 'state')).FullName
    $null = New-Item -ItemType File -Path (Join-Path $state 'host.lock')
    $current = Join-Path $registry 'CURRENT.json'
    '{"fixture":true}' | Set-Content -LiteralPath $current -Encoding utf8NoBOM
    $fixturePin = (Get-FileHash -LiteralPath $fixture).Hash
    $currentPin = (Get-FileHash -LiteralPath $current).Hash
    $readiness = Join-Path $folder 'Readiness-Fixture.ps1'
    $code = @'
param([string] $ReportDirectory)
'{"preflight":true,"elevationRequested":false,"separateStationTested":false}'
[ordered]@{
    host = $env:COMPUTERNAME
    sessionId = (Get-Process -Id $PID).SessionId
    candidateSha256 = 'CANDIDATE_PIN'
    preflightSha256 = 'SYNTHETIC'
    state = @{currentSha256='CURRENT_PIN'}
    liveDiagnosticExecuted = $false
} | ConvertTo-Json -Compress
'@
    $code.Replace('CANDIDATE_PIN',$fixturePin).Replace('CURRENT_PIN',$currentPin) |
        Set-Content -LiteralPath $readiness -Encoding utf8NoBOM
    $clone = Replace-One $original '$workspace = Split-Path -Parent $PSScriptRoot' (Assignment '$workspace' $workspace)
    $clone = Replace-One $clone '$readiness = Join-Path $workspace ''BKL046-R18-R2-Prontezza-Diagnosi-20261209\Verifica-Prontezza.ps1''' (Assignment '$readiness' $readiness)
    $clone = Replace-One $clone '$candidate = ''O:\RQ-R18-R2-Stazione-v6-r4-r2-aa8a71b4d36045079d131c55d9159304\diagnostica.py''' (Assignment '$candidate' $fixture)
    $clone = Replace-One $clone '$registry = ''K:\DigitalStarGate\pixinsight-coordination-20261114-r1''' (Assignment '$registry' $registry)
    $clone = Replace-One $clone '782BA5C18562425D6254C30B6B5007A961F157F4F14552B872F2A314430A62E3' $fixturePin
    $clone = Replace-One $clone 'A057DD3BF676510DAFEC1920D58A082A91FA5FAB38549F6541A9F0FBD3BA57FD' (Get-FileHash -LiteralPath $readiness).Hash
    $clone = Replace-One $clone 'Local\DSG-BKL046-R18-R2-Dispatch' ('Local\DSG-R18-collaudo-' + [guid]::NewGuid().ToString('N'))
    $clone = Replace-One $clone ('$marker = Join-Path $env:LOCALAPPDATA ' + "'$markerName'") (Assignment '$marker' (Join-Path $folder 'single-attempt-fixture.json'))
    $runner = Join-Path $folder 'Osserva-Fixture.ps1'
    $clone | Set-Content -LiteralPath $runner -Encoding utf8NoBOM
    $outRoot = (New-Item -ItemType Directory -Path (Join-Path $folder 'out')).FullName
    $null = & $pwsh -NoLogo -NoProfile -File $runner -OutputRoot $outRoot -DiagnosticWithWindowsConsent 2>&1
    $exitCode = $LASTEXITCODE
    $attempt = @(Get-ChildItem -LiteralPath $outRoot -Directory)
    if ($attempt.Count -ne 1) {throw 'Numero di tentativi di replica inatteso.'}
    $sealed = Get-Content -LiteralPath (Join-Path $attempt[0].FullName 'esecuzione.json') -Raw | ConvertFrom-Json
    $shouldPass = $scenario -eq 'valid'
    $shouldExist = $scenario -ne 'absent'
    if (($exitCode -eq 0) -ne $shouldPass -or $sealed.observedDiagnosticCompleted -ne $shouldPass -or
        $sealed.reportPresent -ne $shouldExist -or !$sealed.registryReadbackMatched -or
        $sealed.admissionRequested -or $sealed.productionQualified -or $sealed.candidateSha256 -ine $fixturePin) {
        throw ('Esito inatteso in replica: ' + $scenario + ' ' + ($sealed | ConvertTo-Json -Depth 10 -Compress))
    }
    $results[$scenario] = [ordered]@{
        observerExit = $exitCode
        syntheticProcessExit = $sealed.launcherExitCode
        reportPresent = $sealed.reportPresent
        contentVerified = $sealed.contentVerifier.contentMeetsDiagnosticChecks
        receiptConfirmed = $sealed.observedDiagnosticCompleted
    }
    if ($scenario -eq 'valid') {
        $null = & $pwsh -NoLogo -NoProfile -File $runner -OutputRoot $outRoot -DiagnosticWithWindowsConsent 2>&1
        if ($LASTEXITCODE -eq 0) {throw 'Il secondo tentativo e riuscito.'}
        $receipts = @(Get-ChildItem -LiteralPath $outRoot -Filter 'esecuzione.json' -Recurse -File)
        if ($receipts.Count -ne 1) {throw 'Secondo processo di replica eseguito.'}
    }
}
if ((Test-Path -LiteralPath $realMarker) -ne $markerBefore) {throw 'Marker reale cambiato.'}
$receipt = [ordered]@{
    observerSha256 = $observerPin
    scenarios = $results
    replayRejectedBeforeProcessStart = $true
    realSingleAttemptMarkerUnchanged = $true
    windowsConsentRequested = $false
    liveDiagnosticExecuted = $false
    nativeExecutions = 0
    admissionRequested = $false
}
$file = [IO.File]::Open($Summary, 'CreateNew', 'Write', 'None')
try {
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes(($receipt | ConvertTo-Json -Depth 6) + "`n")
    $file.Write($bytes, 0, $bytes.Length)
} finally {
    $file.Dispose()
}
