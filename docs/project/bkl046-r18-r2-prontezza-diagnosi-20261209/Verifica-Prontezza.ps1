param(
    [Parameter(Mandatory=$true)]
    [string] $ReportDirectory
)
$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or $env:USERNAME -ine 'DSGSetup') {
    throw 'Eseguire su DSG-Shared come DSGSetup.'
}
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if ([Security.Principal.WindowsPrincipal]::new($identity).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Eseguire dalla sessione ordinaria, non elevata.'
}
$kit = 'O:\RQ-R18-R2-Stazione-v6-r4-r2-aa8a71b4d36045079d131c55d9159304'
$dossier = 'U:\coordinatore-r4-bkl046\BKL046-R18-R2-Verifica-Contesto-Consenso-20261209'
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$registry = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$entries = [ordered]@{}
$entries[$python] = 'C42D93504AF87179011BDF7CBD81A1FD1E834CE8DF36E49E34F12148E32C368D'
$entries[(Join-Path $kit 'ARB-tecnica.json')] = 'E2D0737E68D4DE23CCAE27E3BC82BCAE7A8C7259BD58A1141FE6CA98455B7377'
$entries[(Join-Path $kit 'RQ-tecnica.json')] = 'A32663829E0570CA1AD0896A7A78CA8208E765B4D4D98DCC45011A6E56EBE76F'
$entries[(Join-Path $dossier 'ARB-tecnica-redispatch.json')] = 'D33DBE86C7B0E2EFFCCA6E5554D88F28987B97B575C3FD53B11EAEB594E155CB'
$entries[(Join-Path $dossier 'RQ-tecnica-redispatch.json')] = '16EF11A02DEE8DB1A640B9A40C7F699F8D30481A7F2B343F7BB521D89724B5CD'
function Assert-Hashes($Pins) {
    foreach ($entry in $Pins.GetEnumerator()) {
        if ((Get-FileHash -LiteralPath $entry.Key -Algorithm SHA256).Hash -ine $entry.Value) {
            throw ('Impronta difforme per ' + $entry.Key)
        }
    }
}
Assert-Hashes $entries
$arb = Get-Content -LiteralPath (Join-Path $kit 'ARB-tecnica.json') -Raw | ConvertFrom-Json
$pendingPins = [ordered]@{}
foreach ($entry in $arb.pins.PSObject.Properties) {
    $pendingPins[(Join-Path $kit $entry.Name)] = [string]$entry.Value
}
foreach ($entry in $arb.dependencyPins.PSObject.Properties) {
    $pendingPins[$entry.Name] = [string]$entry.Value
}
Assert-Hashes $pendingPins
$redispatch = Get-Content -LiteralPath (Join-Path $dossier 'RQ-tecnica-redispatch.json') -Raw | ConvertFrom-Json
if ($redispatch.productionAuthority -ne $false -or
    $redispatch.arbSha256 -ine $entries[(Join-Path $dossier 'ARB-tecnica-redispatch.json')] -or
    $redispatch.candidateSha256 -ine $arb.pins.'diagnostica.py' -or
    $redispatch.preflightSha256 -ine $arb.pins.'preflight-r2.json') {
    throw 'Collegamento delle revisioni difforme.'
}
function Snapshot {
    $processes = @(Get-CimInstance Win32_Process)
    $consent = @($processes | Where-Object Name -eq 'consent.exe')
    $matches = @($processes | Where-Object {
        $_.Name -in 'python.exe','pythonw.exe' -and $_.CommandLine -match '(?i)\b(diagnostica|broker)\.py\b'
    })
    $hidden = @($processes | Where-Object { $_.Name -in 'python.exe','pythonw.exe' -and -not $_.CommandLine })
    $pix = @($processes | Where-Object Name -eq 'PixInsight.exe')
    $lock = [IO.File]::Open((Join-Path $registry 'state\host.lock'), 'Open', 'ReadWrite', 'None')
    try {
        $state = [pscustomobject]@{
            currentSha256 = (Get-FileHash -LiteralPath (Join-Path $registry 'CURRENT.json')).Hash
            reservationPresent = Test-Path -LiteralPath (Join-Path $registry 'state\active.json')
            pixInsightCount = $pix.Count
            consentProcessCount = $consent.Count
            matchingDiagnosticCount = $matches.Count
            inventoryOpaquePythonCount = $hidden.Count
        }
    } finally {
        $lock.Dispose()
    }
    $state
}
$before = Snapshot
if ($before.reservationPresent -or $before.pixInsightCount -or $before.consentProcessCount -or
    $before.matchingDiagnosticCount -or $before.inventoryOpaquePythonCount) {
    throw 'Stato occupato o inventario non conclusivo.'
}
$path = Join-Path (Resolve-Path -LiteralPath $ReportDirectory).Path ('preflight-' + [guid]::NewGuid().ToString('N') + '.json')
& $python -I -S -B (Join-Path $kit 'diagnostica.py') --preflight $path
if ($LASTEXITCODE) { throw 'Preflight della candidata interrotto.' }
$sha = (Get-FileHash -LiteralPath $path).Hash
if ($sha -ine $redispatch.preflightSha256) { throw 'Preflight diverso da quello revisionato.' }
$after = Snapshot
if (($before | ConvertTo-Json -Compress) -cne ($after | ConvertTo-Json -Compress)) {
    throw 'Stato operativo cambiato durante il preflight.'
}
[pscustomobject]@{
    host = $env:COMPUTERNAME
    sessionId = (Get-Process -Id $PID).SessionId
    pinnedFilesVerified = $entries.Count + $pendingPins.Count
    candidateSha256 = $redispatch.candidateSha256
    preflightSha256 = $sha
    state = $after
    windowsConsentRequested = $false
    liveDiagnosticExecuted = $false
    admissionRequested = $false
} | ConvertTo-Json -Depth 4 -Compress