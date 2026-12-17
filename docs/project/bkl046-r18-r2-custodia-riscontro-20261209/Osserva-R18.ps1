#Requires -Version 7.0
[CmdletBinding(DefaultParameterSetName='Preflight')]
param(
    [Parameter(Mandatory=$true)]
    [string] $OutputRoot,
    [Parameter(Mandatory=$true, ParameterSetName='Preflight')]
    [switch] $PreflightOnly,
    [Parameter(Mandatory=$true, ParameterSetName='Live')]
    [switch] $DiagnosticWithWindowsConsent
)

$ErrorActionPreference = 'Stop'
if (!$PreflightOnly -and !$DiagnosticWithWindowsConsent) {
    throw 'Specificare esplicitamente la modalita di esecuzione.'
}
$workspace = Split-Path -Parent $PSScriptRoot
$readiness = Join-Path $workspace 'BKL046-R18-R2-Prontezza-Diagnosi-20261209\Verifica-Prontezza.ps1'
$verifier = Join-Path $workspace 'BKL046-R18-R2-Verifica-Negativa-20261209\verifica.py'
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$candidate = 'O:\RQ-R18-R2-Stazione-v6-r4-r2-aa8a71b4d36045079d131c55d9159304\diagnostica.py'
$registry = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$candidatePin = '782BA5C18562425D6254C30B6B5007A961F157F4F14552B872F2A314430A62E3'
$pins = @{
    $readiness = 'A057DD3BF676510DAFEC1920D58A082A91FA5FAB38549F6541A9F0FBD3BA57FD'
    $verifier = 'ED2E48E13CC5D42E326DCB5922D399E279559068E24C2549871D14053C6A52FA'
    $python = 'C42D93504AF87179011BDF7CBD81A1FD1E834CE8DF36E49E34F12148E32C368D'
    $candidate = $candidatePin
}

function Assert-Pins {
    foreach ($entry in $pins.GetEnumerator()) {
        if ((Get-FileHash -LiteralPath $entry.Key).Hash -ine $entry.Value) {
            throw ('Impronta difforme: ' + $entry.Key)
        }
    }
}

function Get-R4Snapshot {
    $lock = [IO.File]::Open((Join-Path $registry 'state\host.lock'), 'Open', 'ReadWrite', 'None')
    try {
        [ordered]@{
            currentSha256 = (Get-FileHash -LiteralPath (Join-Path $registry 'CURRENT.json')).Hash
            reservationPresent = Test-Path -LiteralPath (Join-Path $registry 'state\active.json')
        }
    } finally {
        $lock.Dispose()
    }
}

function Write-Receipt($Path, $Value) {
    $stream = [IO.File]::Open($Path, 'CreateNew', 'Write', 'None')
    try {
        $bytes = [Text.UTF8Encoding]::new($false).GetBytes(($Value | ConvertTo-Json -Depth 10) + "`n")
        $stream.Write($bytes, 0, $bytes.Length)
        $stream.Flush($true)
    } finally {
        $stream.Dispose()
    }
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or $identity.Name -ine 'DSG-SHARED\DSGSetup' -or
    [Security.Principal.WindowsPrincipal]::new($identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Eseguire su DSG-Shared come DSGSetup nella sessione ordinaria.'
}
Assert-Pins
$root = Get-Item -LiteralPath $OutputRoot
if (!$root.PSIsContainer -or ($root.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Usare una directory ordinaria esistente per il riscontro.'
}
$attempt = [guid]::NewGuid().ToString('N')
$directory = (New-Item -ItemType Directory -Path (Join-Path $root.FullName "R18-$attempt")).FullName
$report = Join-Path $directory 'diagnostica.json'
$receipt = Join-Path $directory 'esecuzione.json'

$mutex = [Threading.Mutex]::new($false, 'Local\DSG-BKL046-R18-R2-Dispatch')
$owned = $false
try {
    try { $owned = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] {
        $owned = $true
        throw 'Precedente tentativo interrotto. Verificare lo stato prima di un nuovo avvio.'
    }
    if (!$owned) { throw 'Un altro tentativo e in corso in questa sessione.' }

    $readback = @(& $readiness -ReportDirectory $directory | ConvertFrom-Json)
    if ($readback.Count -ne 2 -or $readback[0].preflight -ne $true -or
        $readback[0].elevationRequested -ne $false -or $readback[0].separateStationTested -ne $false) {
        throw 'Il preflight non ha restituito le due risposte attese.'
    }
    $ready = $readback[1]
    $before = Get-R4Snapshot
    if ($ready.host -ine 'DSG-SHARED' -or $ready.sessionId -ne (Get-Process -Id $PID).SessionId -or
        $ready.candidateSha256 -ine $candidatePin -or $ready.liveDiagnosticExecuted -ne $false -or
        $before.reservationPresent -or $before.currentSha256 -ine $ready.state.currentSha256) {
        throw 'Il preflight e lo stato immediato non coincidono.'
    }
    $record = [ordered]@{
        schema = 'BKL046_R18_R2_LOCAL_EXECUTION_OBSERVATION_V1'
        attempt = $attempt
        host = $ready.host
        session = $ready.sessionId
        utc = [DateTime]::UtcNow.ToString('O')
        candidateSha256 = $ready.candidateSha256
        preflightSha256 = $ready.preflightSha256
        before = $before
        liveDiagnosticExecuted = $false
        reportPresent = $false
        productionQualified = $false
        admissionRequested = $false
    }
    if ($PreflightOnly) {
        Write-Receipt $receipt $record
        $record | ConvertTo-Json -Depth 6 -Compress
        return
    }

    Assert-Pins
    $start = [Diagnostics.ProcessStartInfo]::new($python)
    $start.UseShellExecute = $false
    foreach ($arg in '-I', '-S', '-B', $candidate, $report) { $start.ArgumentList.Add($arg) }
    $marker = Join-Path $env:LOCALAPPDATA 'DSG-R18-R2-16EF11A02DEE8DB1A640B9A40C7F699F8D30481A7F2B343F7BB521D89724B5CD.json'
    Write-Receipt $marker ([ordered]@{
        attempt = $attempt
        session = $ready.sessionId
        utc = [DateTime]::UtcNow.ToString('O')
        candidateSha256 = $candidatePin
    })
    $process = [Diagnostics.Process]::Start($start)
    try {
        $record.liveDiagnosticExecuted = $true
        $record.launcherPid = $process.Id
        $process.WaitForExit()
        $record.launcherExitCode = $process.ExitCode
        $record.launcherExitedUtc = $process.ExitTime.ToUniversalTime().ToString('O')
    } finally {
        $process.Dispose()
    }

    $checked = $false
    try {
        $record.after = Get-R4Snapshot
        $record.registryReadbackMatched = $record.after.currentSha256 -ieq $before.currentSha256 -and
            $record.after.reservationPresent -eq $before.reservationPresent
        $record.reportPresent = [IO.File]::Exists($report)
        if ($record.reportPresent) {
            $handle = [IO.File]::Open($report, 'Open', 'Read', 'Read')
            try {
                $record.reportSha256 = (Get-FileHash -InputStream $handle).Hash
                $decoded = @(& $python -I -S -B $verifier $report | ConvertFrom-Json)
                $record.contentVerifierExitCode = $LASTEXITCODE
                if ($decoded.Count -ne 1) { throw 'Risposta del verificatore ambigua.' }
                $result = $decoded[0]
                $record.contentVerifier = $result
                $checked = $record.launcherExitCode -eq 0 -and $record.contentVerifierExitCode -eq 0 -and
                    $record.registryReadbackMatched -and $result.contentMeetsDiagnosticChecks -eq $true -and
                    $result.reportSha256 -ieq $record.reportSha256 -and $result.admissionAuthorized -eq $false
            } finally {
                $handle.Dispose()
            }
        }
    } finally {
        $record.observedDiagnosticCompleted = $checked
        Write-Receipt $receipt $record
    }
    $record | ConvertTo-Json -Depth 10 -Compress
    if (!$checked) { throw 'Collaudo non confermato. Esaminare la ricevuta prima di un eventuale nuovo tentativo.' }
} finally {
    if ($owned) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
