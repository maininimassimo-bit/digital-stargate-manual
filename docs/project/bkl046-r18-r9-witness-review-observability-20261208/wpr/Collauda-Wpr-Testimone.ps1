[CmdletBinding()]
param([ValidateSet('Inspect', 'Capture')][string]$Mode = 'Inspect')

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or $env:USERNAME -ine 'DSGSetup') {
    throw 'Avviare il collaudo dalla VM DSG-Shared come DSGSetup.'
}

$root = 'O:\BKL046-R18-WPR-Testimone-Nominato-20261208'
$witness = Join-Path $root 'testimone.py'
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$wpr = Join-Path $env:SystemRoot 'System32\wpr.exe'
$profileNames = @('FileIO.Light', 'Network.Light', 'Registry.Light')
$principal = [Security.Principal.WindowsPrincipal]::new(
    [Security.Principal.WindowsIdentity]::GetCurrent()
)
$elevated = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

function Invoke-Wpr([string[]]$Arguments) {
    $oldPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $lines = @(& $wpr @Arguments 2>&1 | ForEach-Object { $_.ToString() })
        return [pscustomobject]@{ Arguments = $Arguments; Exit = $LASTEXITCODE; Text = ($lines -join [Environment]::NewLine) }
    } finally {
        $ErrorActionPreference = $oldPreference
    }
}

function Assert-PlainPath([string]$Path) {
    $current = Get-Item -LiteralPath $Path -Force
    while ($null -ne $current) {
        if ($current.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw ('Percorso con reparse point: ' + $Path)
        }
        $current = if ($current -is [IO.FileInfo]) { $current.Directory } else { $current.Parent }
    }
}

Assert-PlainPath $witness
Assert-PlainPath $python
Assert-PlainPath $wpr
$signature = Get-AuthenticodeSignature -LiteralPath $wpr
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '\bMicrosoft\b') {
    throw 'Firma WPR non verificata.'
}
if ((Get-FileHash -LiteralPath $python).Hash -ine 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') {
    throw 'Runtime Python difforme.'
}

$lock = [IO.File]::Open($witness, 'Open', 'Read', 'Read')
try {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $witnessHash = [BitConverter]::ToString($sha.ComputeHash($lock)).Replace('-', '')
    } finally {
        $sha.Dispose()
    }
    if ($witnessHash -ine '8854b9f44e4f72449a414f94b103f5f2cec88d7321da055e5423549b581a3595') {
        throw 'Testimone diverso da quello verificato.'
    }
    $profileProof = foreach ($profile in $profileNames) {
        $result = Invoke-Wpr @('-profiledetails', $profile)
        if ($result.Exit -ne 0 -or $result.Text -notmatch '\bProcessThread\b') {
            throw ('Profilo WPR non verificato: ' + $profile)
        }
        $result
    }
    $status = Invoke-Wpr @('-status')
    $inspection = [ordered]@{
        computer = $env:COMPUTERNAME
        elevated = $elevated
        profileNames = $profileNames
        processEventsInEveryProfile = $true
        signedWpr = $true
        witnessSha256 = $witnessHash
        captureStarted = $false
        recorderIdle = ($status.Exit -eq 0 -and $status.Text -match '(?im)^\s*WPR is not recording\s*$')
        nativeRun = $false
    }
    if ($Mode -eq 'Inspect') {
        $inspection | ConvertTo-Json -Depth 4
        return
    }
    if (-not $elevated) { throw 'Per la sola cattura del testimone serve PowerShell amministrativo.' }
    if (-not $inspection.recorderIdle) { throw 'WPR non risulta inattivo. Nessuna sessione nuova avviata.' }

    $name = 'DSGR18_' + [guid]::NewGuid().ToString('N')
    $folder = Join-Path $root $name
    $null = New-Item -Path $folder -ItemType Directory
    $etl = Join-Path $folder 'testimone.etl'
    $receipt = Join-Path $folder 'testimone.json'
    $collectorLog = Join-Path $folder 'sessione-wpr.json'
    $records = [Collections.Generic.List[object]]::new()
    $started = $false
    $stopped = $false
    $witnessExit = $null
    try {
        $startArgs = @('-start', $profileNames[0], '-start', $profileNames[1], '-start', $profileNames[2],
                       '-instancename', $name)
        $start = Invoke-Wpr $startArgs
        $records.Add($start)
        if ($start.Exit -ne 0) { throw ('Avvio WPR fallito: ' + $start.Text) }
        $started = $true
        & $python -I -S -B $witness $folder $receipt
        $witnessExit = $LASTEXITCODE
        if ($witnessExit -ne 0 -or -not (Test-Path -LiteralPath $receipt -PathType Leaf)) {
            throw ('Il testimone non ha prodotto un riscontro valido. Exit ' + $witnessExit)
        }
    } finally {
        if ($started) {
            $records.Add((Invoke-Wpr @('-status','profiles','collectors','-details','-instancename',$name)))
            $stop = Invoke-Wpr @('-stop',$etl,'DSG startup witness','-instancename',$name)
            $records.Add($stop)
            $stopped = $stop.Exit -eq 0
            if (-not $stopped) {
                $records.Add((Invoke-Wpr @('-cancel','-instancename',$name)))
            }
        }
        [IO.File]::WriteAllText($collectorLog, ($records | ConvertTo-Json -Depth 5))
    }
    if (-not $stopped -or -not (Test-Path -LiteralPath $etl -PathType Leaf) -or
        (Get-Item -LiteralPath $etl).Length -le 0) {
        throw ('Cattura non verificata. Riscontro: ' + $collectorLog)
    }
    $observed = Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json -ErrorAction Stop
    if ($observed.nativeAdmissionRequested -ne $false -or $observed.pixInsightStarted -ne $false) {
        throw 'Riscontro del testimone fuori perimetro.'
    }
    $inspection.captureStarted = $true
    $inspection.trace = $etl
    $inspection.traceSha256 = (Get-FileHash -LiteralPath $etl).Hash
    $inspection.witnessReceipt = $receipt
    $inspection.collectorLog = $collectorLog
    $inspection.analysisPending = $true
    $receiptText = $inspection | ConvertTo-Json -Depth 4
    [IO.File]::WriteAllText((Join-Path $folder 'consegna.json'), $receiptText)
    $receiptText
} finally {
    $lock.Dispose()
}

