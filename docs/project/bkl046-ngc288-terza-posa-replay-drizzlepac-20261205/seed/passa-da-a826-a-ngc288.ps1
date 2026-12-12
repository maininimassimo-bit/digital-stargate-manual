param(
    [Parameter(Mandatory)][string]$Python,
    [ValidateRange(1,720)][int]$WaitMinutes=360,
    [switch]$PlanOnly
)

$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'Host inatteso.'}

$project=Split-Path -Parent $PSScriptRoot
$launcher=Join-Path $PSScriptRoot 'avvia.ps1'
$launcherHash='99D95D042436DD92336365FD67F9868BB199BC93E83452BE5FD428845F6842AB'
$isoHash='3a0fb12731ad1ee89b19c8f8073304724d1449c1e28f6acabc1996d4dd3a63ea'
$a826=Join-Path $project 'BKL046-30Dor-A826-finestra-combinazione-20261205\risultato-quattro-pose-rigenerate'
$combined=Join-Path $a826 'verifica-combinazioni.json'
$attribution=Join-Path $a826 'attribuzione-OH-posa.json'
$local=Join-Path $env:LOCALAPPDATA 'DSG-NGC288-j9l929010-replay'

function Confirm-Launcher {
    if((Get-FileHash -LiteralPath $launcher).Hash -cne $launcherHash){
        throw 'Launcher diverso dal collaudato.'
    }
}

function Read-A826Ready {
    if(!(Test-Path -LiteralPath $combined -PathType Leaf) -or
       !(Test-Path -LiteralPath $attribution -PathType Leaf)){
        return $null
    }
    try {
        $summary=Get-Content -LiteralPath $attribution -Raw | ConvertFrom-Json
    } catch [System.ArgumentException] {
        return $null
    }
    if(!$summary.archiveReceiptSha256){ return $null }
    $digest=(Get-FileHash -LiteralPath $combined).Hash.ToLowerInvariant()
    $receipt=Get-Content -LiteralPath $combined -Raw | ConvertFrom-Json
    $cases=@($receipt.cases.PSObject.Properties.Name | Sort-Object)
    if($summary.archiveReceiptSha256 -cne $digest -or $receipt.verifiedMembers -ne 27 -or
       ($cases -join '|') -cne 'all|without1|without2|without3|without4' -or
       @($summary.regions.PSObject.Properties.Name).Count -eq 0){
        throw 'Ricevuta completa A826 non verificabile.'
    }
    return $digest
}

function Test-ReplayCapacity {
    if(Get-Process -Name 'qemu-system-x86_64' -ErrorAction SilentlyContinue){return $false}
    $os=Get-CimInstance Win32_OperatingSystem
    $mem=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    return (([int64]$os.FreePhysicalMemory*1024) -ge 7GB -and
            ([int64]$mem.CommitLimit-[int64]$mem.CommittedBytes) -ge 6500MB -and
            [IO.DriveInfo]::new('C:\').AvailableFreeSpace -ge 12GB)
}

Confirm-Launcher
if($PlanOnly){
    $digest=Read-A826Ready
    [ordered]@{
        validatedLauncherSha256=$launcherHash.ToLowerInvariant()
        waitingForA826=(!$digest)
        existingReplayWorkspace=(Test-Path -LiteralPath $local)
        guestStarted=$false
    } | ConvertTo-Json -Compress
    return
}

$guardPath=Join-Path $env:LOCALAPPDATA 'DSG-NGC288-j9l929010-handoff.lock'
$guard=[IO.File]::Open($guardPath,'OpenOrCreate','ReadWrite','None')
try {
    if(Test-Path -LiteralPath $local){throw 'Il replay ha già uno spazio di lavoro.'}
    'MONITOR_NGC288_AVVIATO'
    $deadline=[datetime]::UtcNow.AddMinutes($WaitMinutes)
    do {
        $digest=Read-A826Ready
        if($digest -and (Test-ReplayCapacity)){
            Confirm-Launcher
            "A826_VERIFIED $digest"
            & $launcher -Python $Python -ExpectedSeedSha256 $isoHash
            'REPLAY_NGC288_TERMINATO'
            return
        }
        Start-Sleep -Seconds 20
    } while([datetime]::UtcNow -lt $deadline)
    'WAITING_FOR_A826_OR_CAPACITY'
} finally {
    $guard.Dispose()
}