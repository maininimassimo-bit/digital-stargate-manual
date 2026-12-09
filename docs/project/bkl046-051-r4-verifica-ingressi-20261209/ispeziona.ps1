param([string]$CanonicalRoot = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1')

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or
    $CanonicalRoot -cne 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1') {
    throw 'Contesto di ispezione diverso da DSG-Shared.'
}

$markers = '(?i)pixinsight-coordination-20261114-r1|(?:^|[\\/\s"''])coordinator\.py(?:$|[\s"''])|guarded-entry\.py|original-parent-adapter\.cjs|pixinsight\.exe'
$carriers = '^(python(?:w|3)?|node(?:_repl)?|pwsh|powershell|cmd|wscript|cscript|mshta)\.exe$'
$errors = [Collections.Generic.List[object]]::new()

function Read-MachineValue {
    $view = [Microsoft.Win32.RegistryKey]::OpenBaseKey('LocalMachine','Registry64')
    try {
        $key = $view.OpenSubKey('SOFTWARE\DigitalStarGate\PixInsight\R4', $false)
        if ($null -eq $key) { return $false }
        try { return $key.GetValueNames() -contains 'RegistryIdentity' }
        finally { $key.Dispose() }
    } finally { $view.Dispose() }
}

function Read-Current {
    (Get-FileHash -LiteralPath (Join-Path $CanonicalRoot 'CURRENT.json') -Algorithm SHA256).Hash.ToLowerInvariant()
}

function To-ProcessRow {
    process {
        [ordered]@{name=[string]$_.Name; id=[int]$_.ProcessId; parentId=[int]$_.ParentProcessId;
            session=[int]$_.SessionId; creationTime=[string]$_.CreationDate}
    }
}

$before = Read-Current
$matchedProcesses = @()
$opaque = @()
$seen = 0
$sessionZero = $null
try {
    $processes = @(Get-CimInstance Win32_Process)
    $seen = $processes.Count
    $sessionZero = @($processes | Where-Object SessionId -eq 0).Count
    $matchedProcesses = @($processes | Where-Object {
        $_.ProcessId -ne $PID -and
        ($_.Name -ieq 'PixInsight.exe' -or $_.ExecutablePath -match $markers -or $_.CommandLine -match $markers)
    } | To-ProcessRow)
    $opaque = @($processes | Where-Object {
        $_.ProcessId -ne $PID -and $_.Name -match $carriers -and [string]::IsNullOrWhiteSpace($_.CommandLine)
    } | To-ProcessRow)
} catch {
    $errors.Add([ordered]@{source='processes'; error=$_.FullyQualifiedErrorId})
}

$serviceMatches = @()
try {
    $services = @(Get-CimInstance Win32_Service)
    $serviceMatches = @($services | Where-Object {
        $_.Name -match '^DSGMars' -or $_.PathName -match $markers
    } | ForEach-Object { [ordered]@{name=[string]$_.Name; state=[string]$_.State;
        startMode=[string]$_.StartMode; id=[int]$_.ProcessId} })
} catch {
    $errors.Add([ordered]@{source='services'; error=$_.FullyQualifiedErrorId})
}

$taskMatches = @()
try {
    $tasks = @(Get-ScheduledTask)
    $taskMatches = @($tasks | Where-Object {
        ($_.TaskPath + $_.TaskName) -match '(?i)PixInsight|DSGMars|R4' -or
        @($_.Actions | Where-Object { ($_.Execute + ' ' + $_.Arguments) -match $markers }).Count -gt 0
    } | ForEach-Object { [ordered]@{path=[string]$_.TaskPath; name=[string]$_.TaskName; state=[string]$_.State} })
} catch {
    $errors.Add([ordered]@{source='scheduledTasks'; error=$_.FullyQualifiedErrorId})
}

$after = Read-Current
if ($after -cne $before) { throw 'CURRENT.json è cambiato durante la rilettura.' }
[ordered]@{
    host = $env:COMPUTERNAME
    currentSha256 = $after
    processCount = $seen
    sessionZeroProcessCount = $sessionZero
    matchedProcesses = $matchedProcesses
    carriersWithHiddenCommandLine = $opaque
    matchedServices = $serviceMatches
    matchedScheduledTasks = $taskMatches
    errors = @($errors.ToArray())
    activeRecordPresent = Test-Path -LiteralPath (Join-Path $CanonicalRoot 'state\active.json')
    machineRegistryIdentityPresent = Read-MachineValue
    establishesDurableQuiescence = $false
    canonicalFilesWritten = $false
} | ConvertTo-Json -Depth 7
