#Requires -Version 7.0
param([Parameter(Mandatory=$true)][string] $OutFile)

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') { throw 'Eseguire su DSG-Shared.' }
$path = Join-Path $PSScriptRoot 'piano.json'
$pin = (Get-FileHash -LiteralPath $path).Hash
if ($pin -ine '44A603B36406F68661AAB68737109B2A62CEBAD40E0CF0EA3ABE6A817DE1A01E') {
    throw 'Piano difforme.'
}
$plan = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
$levels = $plan.targetFractionsOfMeasuredNetSaturation.Count
$perSession = $levels * ($plan.lightFramesPerLevel + $plan.matchedDarkFramesPerLevel) + $plan.shortestDarkFramesPerSession
$capture = [long]($perSession * $plan.independentSessions) * $plan.captureBytesPlanningPerFrame
$reservation = $capture + $plan.estimatedAdditionalPilotAndManifestReserveBytes

if (-not ('DsgAcquisitionCapacity20261209' -as [type])) {
    Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
public static class DsgAcquisitionCapacity20261209 {
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern bool GetDiskFreeSpaceEx(
        string directory, out ulong available, out ulong total, out ulong free);
}
'@
}
function Get-Capacity([string] $Root) {
    if ($Root -notmatch '^(?:[A-Za-z]:\\|\\\\[^\\]+\\[^\\]+(?:\\[^\\]+)*\\)$') {
        throw ('Percorso di calcolo disco non assoluto o con separatori mancanti: ' + $Root)
    }
    [ulong] $avail = 0
    [ulong] $total = 0
    [ulong] $free = 0
    $ok = [DsgAcquisitionCapacity20261209]::GetDiskFreeSpaceEx($Root, [ref]$avail, [ref]$total, [ref]$free)
    $failure = [Runtime.InteropServices.Marshal]::GetLastWin32Error()
    if (!$ok) {
        return [ordered]@{
            accessible = $false
            win32 = $failure
        }
    }
    [ordered]@{
        accessible = $true
        availableBytes = $avail
        totalBytes = $total
        fitsPlannedBytes = $avail -ge $reservation
    }
}
$inventory = @(Get-CimInstance Win32_PnPEntity | Where-Object {
    ($_.Name -match 'QHY|695A' -or $_.Manufacturer -match 'QHY') -and $_.Present -eq $true
})
$record = [ordered]@{
    host = $env:COMPUTERNAME
    planSha256 = $pin
    directQhyDevicesDetected = $inventory.Count
    eagleRemoteAccessTested = $false
    levels = $levels
    framesPerSession = $perSession
    sessions = $plan.independentSessions
    frameBytesEstimated = $capture
    bytesIncludingPilotReserve = $reservation
    storage = [ordered]@{
        HPhysicalViaU = Get-Capacity 'U:\'
        KPhysicalWorkShare = Get-Capacity '\\172.30.246.1\DSG-K-Work$\'
        KPhysicalKnownWorkDirectory = Get-Capacity '\\172.30.246.1\DSG-K-Work$\camera-workbook-provenance-20261023-r1\'
        OGuest = Get-Capacity 'O:\'
    }
    acquisitionStarted = $false
    pixInsightStarted = $false
}
$file = [IO.File]::Open($OutFile, 'CreateNew', 'Write', 'None')
try {
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes(($record | ConvertTo-Json -Depth 6) + "`n")
    $file.Write($bytes, 0, $bytes.Length)
} finally {
    $file.Dispose()
}
