$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') { throw 'Eseguire su DSG-Shared.' }

$source = '\\172.30.246.1\DSG-H-Codex$\coordinatore-r4-bkl046'
$coordinator = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$state = Join-Path $coordinator 'state'
$pixInsight = 'C:\Program Files\PixInsight\bin\PixInsight.exe'
$runtime = @(Get-AppxPackage '*CodexPrimaryRuntime*' | Sort-Object Version -Descending)[0]
if ($null -eq $runtime) { throw 'Runtime Codex non trovato.' }
$python = Join-Path $runtime.InstallLocation 'dependencies\python\python.exe'
$node = Join-Path $runtime.InstallLocation 'dependencies\node\bin\node.exe'

function Sha256([string]$File) {
    (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Read-OptionalBytes([string]$File) {
    try { return ,([IO.File]::ReadAllBytes($File)) }
    catch {
        if ($_.Exception.GetBaseException() -isnot [IO.FileNotFoundException]) { throw }
        return $null
    }
}

$pins = [ordered]@{
    current = 'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd'
    coordinator = 'd09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335'
    pixInsight = '76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943'
    reviewSubject = 'deac26f8f2921b62504630b7f3a3a76e5b0ab2b8fa8c50d5b0667ba35a3c219e'
    reviewDossier = '7084ac9be3db219eae34cc75a0651fce99e5df9ffa0511f64ff6ef554f0363d8'
}

$currentPath = Join-Path $coordinator 'CURRENT.json'
$currentSha = Sha256 $currentPath
if ($currentSha -cne $pins.current) { throw 'CURRENT.json difforme dal coordinatore revisionato.' }
$current = Get-Content -LiteralPath $currentPath -Raw | ConvertFrom-Json
if ($current.root -ine $coordinator -or $current.sharedState -ine $state) { throw 'Percorsi R4 difformi.' }
if ((Sha256 $current.manifest) -cne $current.manifestSha256) { throw 'Manifest R4 difforme.' }

$rows = @(Get-Content -LiteralPath $current.manifest -Raw | ConvertFrom-Json)
$leaves = @('coordinator.py', 'original-parent-adapter.cjs')
if ($rows.Count -ne $leaves.Count) { throw 'File R4 inattesi.' }
foreach ($leaf in $leaves) {
    $path = Join-Path $coordinator $leaf
    $row = @($rows | Where-Object Path -IEQ $path)
    if ($row.Count -ne 1 -or (Sha256 $path) -ine $row[0].Hash) { throw "Byte R4 difformi per $leaf." }
}
foreach ($review in $current.reviews.PSObject.Properties) {
    $path = Join-Path $coordinator $review.Name
    if ($path -ine $review.Value.path -or (Sha256 $path) -ine $review.Value.sha256) {
        throw 'Ricevuta comune R4 difforme.'
    }
}

$subjectPath = Join-Path $source 'BKL046-G191B2B-revisione-20261203\review-subject.json'
$subject = Get-Content -LiteralPath $subjectPath -Raw | ConvertFrom-Json
$dossierPath = Join-Path $source 'BKL046-G191B2B-dossier-finestra-20261203\dossier.zip'
$measured = [ordered]@{
    current = $currentSha
    coordinator = (Sha256 (Join-Path $coordinator 'coordinator.py'))
    pixInsight = (Sha256 $pixInsight)
    reviewSubject = (Sha256 $subjectPath)
    reviewDossier = (Sha256 $dossierPath)
}
foreach ($role in $pins.Keys) {
    if ($measured[$role] -cne $pins[$role]) { throw "Impronta inattesa per $role." }
}
if ($subject.coordinatorSha256 -cne $measured.coordinator -or
    $subject.operation -cne 'BKL046_G191B2B_9661_DSG_SHARED_001') {
    throw 'Soggetto di revisione difforme.'
}

$lock = [IO.File]::Open((Join-Path $state 'host.lock'), 'Open', 'Read', 'None')
try {
    $activeFile = Join-Path $state 'active.json'
    $bytes = Read-OptionalBytes $activeFile
    $retention = $null
    if ($null -ne $bytes) {
        $active = [Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
        $id = [Guid]::ParseExact($active.reservation, 'D').ToString()
        if ($id -cne $active.reservation) { throw 'Formato prenotazione inatteso.' }
        $acquired = Read-OptionalBytes (Join-Path $state "$id-acquired.json")
        if ($null -eq $acquired -or
            [Convert]::ToBase64String($bytes) -cne [Convert]::ToBase64String($acquired)) {
            throw 'Record active e acquired difformi.'
        }
        $released = Read-OptionalBytes (Join-Path $state "$id-released.json")
        $original = Read-OptionalBytes (Join-Path $state "$id-original.json")
        $retention = [ordered]@{
            milestone = $active.milestone
            operation = $active.operation
            acquiredMatches = $true
            originalPresent = $null -ne $original
            releasePresent = $null -ne $released
            coordinatorPidFound = [bool](Get-Process -Id $active.coordinatorPid -ErrorAction SilentlyContinue)
        }
    }
} finally {
    $lock.Dispose()
}

$boot = Get-ItemPropertyValue 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters' BootId
$identity = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
$blockers = [Collections.Generic.List[string]]::new()
if ($null -ne $retention) { $blockers.Add('CANONICAL_RESERVATION_PRESENT') }
if ($subject.arbApproved -ne $true -or $subject.rqApproved -ne $true) {
    $blockers.Add('CANDIDATE_SUBJECT_APPROVALS_UNVERIFIED')
}
$blockers.Add('PRODUCTION_TRUST_NOT_EVALUATED_BY_THIS_CHECK')
$report = [ordered]@{
    schema = 'BKL046_G191B2B_CANONICAL_PRECONDITIONS_OBSERVATION_V1'
    host = $env:COMPUTERNAME
    bootId = $boot
    session = (Get-Process -Id $PID).SessionId
    elevated = $identity.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    measured = $measured
    nodeSha256 = (Sha256 $node)
    pythonSha256 = (Sha256 $python)
    pixInsightFileVersion = (Get-Item -LiteralPath $pixInsight).VersionInfo.FileVersion
    r4ManifestAndReviewsMatch = $true
    retained = $retention
    blockers = $blockers.ToArray()
    canonicalAdmissionRequested = $false
    pixInsightStarted = $false
}
$report | ConvertTo-Json -Depth 8
