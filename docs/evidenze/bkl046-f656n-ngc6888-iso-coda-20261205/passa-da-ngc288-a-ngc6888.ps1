param(
    [Parameter(Mandatory)][string]$Python,
    [ValidateRange(1,720)][int]$WaitMinutes=360,
    [switch]$PlanOnly
)

$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'Host inatteso.'}

$parent=Split-Path -Parent $PSScriptRoot
$prior=Join-Path $parent 'BKL046-NGC288-terza-posa-replay-DrizzlePac-20261205\esito-native'
$launcher=Join-Path $PSScriptRoot 'avvia.ps1'
$receipt=Join-Path $PSScriptRoot 'seed-riscontro.json'
$local=Join-Path $env:LOCALAPPDATA 'DSG-NGC6888-f656n-replay'
$seedSha='71a80394f5f1943dff74b8c39b9a333e6ba7369a39043f623bff428952905073'

function Confirm-Inputs {
    if((Get-FileHash -LiteralPath $launcher).Hash -ine '9C53377CF982412D473B44E459B2C21406CABB71B10CD7B6B3C84D469513B69C' -or
       (Get-FileHash -LiteralPath $receipt).Hash -ine 'BE2887B440DBBE9ADA6FC50C7916DF4F729FBB30E4236AB449163838D56BACBA'){
        throw 'Impronta del launcher o della ricevuta ISO difforme.'
    }
}

function Read-Predecessor($directory) {
    $meta=Join-Path $directory 'esito-guest.json'
    $serial=Join-Path $directory 'serial.log'
    if(!(Test-Path -LiteralPath $meta -PathType Leaf) -or
       !(Test-Path -LiteralPath $serial -PathType Leaf)){return}
    $terminal=Join-Path $directory 'result\exit.txt'
    $report=Get-Content -LiteralPath $meta -Raw | ConvertFrom-Json
    $terminalEntry=$report.files.'result/exit.txt'
    if(!$terminalEntry -or !(Test-Path -LiteralPath $terminal -PathType Leaf) -or
       (Get-FileHash -LiteralPath $terminal).Hash -ine $terminalEntry.sha256 -or
       (Get-Item -LiteralPath $terminal).Length -ne $terminalEntry.bytes -or
       (Get-Content -LiteralPath $terminal -Raw).Trim() -cne [string]$report.guestExit){
        throw 'Esito terminale NGC 288 non verificabile.'
    }
    [pscustomobject]@{
        exit=$report.guestExit
        receiptSha256=(Get-FileHash -LiteralPath $meta).Hash.ToLowerInvariant()
    }
}

function Test-Capacity {
    if(Get-Process -Name 'qemu-system-x86_64' -ErrorAction SilentlyContinue){return $false}
    $os=Get-CimInstance Win32_OperatingSystem
    $mem=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    return (([int64]$os.FreePhysicalMemory*1024) -ge 8GB -and
            ([int64]$mem.CommitLimit-[int64]$mem.CommittedBytes) -ge 7500MB -and
            [IO.DriveInfo]::new('C:\').AvailableFreeSpace -ge 24GB)
}

Confirm-Inputs
if($PlanOnly){
    $previous=Read-Predecessor $prior
    [ordered]@{
        seedSha256=$seedSha
        waitingForNGC288=(!$previous)
        existingReplayWorkspace=(Test-Path -LiteralPath $local)
        guestStarted=$false
    } | ConvertTo-Json -Compress
    return
}

$guardPath=Join-Path $env:LOCALAPPDATA 'DSG-NGC6888-f656n-handoff.lock'
$guard=[IO.File]::Open($guardPath,'OpenOrCreate','ReadWrite','None')
try {
    if(Test-Path -LiteralPath $local){throw 'Il replay ha già uno spazio di lavoro.'}
    'MONITOR_NGC6888_AVVIATO'
    $deadline=[datetime]::UtcNow.AddMinutes($WaitMinutes)
    do {
        $previous=Read-Predecessor $prior
        if($previous -and (Test-Capacity)){
            Confirm-Inputs
            "NGC288_TERMINALE $($previous.exit) $($previous.receiptSha256)"
            & $launcher -Python $Python -ExpectedSeedSha256 $seedSha
            'REPLAY_NGC6888_TERMINATO'
            return
        }
        Start-Sleep -Seconds 20
    } while([datetime]::UtcNow -lt $deadline)
    'WAITING_FOR_NGC288_OR_CAPACITY'
} finally {
    $guard.Dispose()
}
