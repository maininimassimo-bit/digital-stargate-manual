param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'Eseguire su DSG-Shared.'}
$ids='^USB\\VID_1618&PID_695[23](?:[\\&]|$)'
$match={ $_.InstanceId -match $ids -or $_.FriendlyName -match 'QHY|695A' }
$present=@(Get-PnpDevice -PresentOnly | Where-Object $match)
$known=@(Get-PnpDevice | Where-Object $match)
$active=@(Get-CimInstance Win32_PnPSignedDriver | Where-Object {
    $_.DeviceID -match $ids -or $_.DeviceName -match 'QHY|695A' -or
    $_.DriverProviderName -match 'QHY' -or $_.InfName -match '^QHYCameras\.inf$'
})
$driverStore=@(& "$env:WINDIR\System32\pnputil.exe" /enum-drivers)
if($LASTEXITCODE -ne 0){throw 'Inventario Driver Store non disponibile.'}
$storeMatches=@($driverStore | Where-Object {$_ -match 'QHY|VID_1618|695A'})
$positions=@(
    'ASCOM.QHYCCD.Camera\CLSID'
    'ASCOM.QHYCCD_CAM2.Camera\CLSID'
    'ASCOM.QHYCCD_GUIDER.Camera\CLSID'
)
$registration=@(
    foreach($hive in [Microsoft.Win32.RegistryHive]::LocalMachine,[Microsoft.Win32.RegistryHive]::CurrentUser){
        foreach($view in [Microsoft.Win32.RegistryView]::Registry64,[Microsoft.Win32.RegistryView]::Registry32){
            $base=[Microsoft.Win32.RegistryKey]::OpenBaseKey($hive,$view)
            try{
                foreach($p in $positions){
                    $key=$base.OpenSubKey("Software\Classes\$p")
                    try{
                        [ordered]@{hive=[string]$hive;view=[string]$view;progId=$p.Split('\')[0]
                                   clsidPresent=($null -ne $key -and $null -ne $key.GetValue(''))}
                    }finally{if($null -ne $key){$key.Dispose()}}
                }
            }finally{$base.Dispose()}
        }
    }
)
$r4='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$activeFile=Join-Path $r4 'active.json'
$record=Get-Content -LiteralPath $activeFile -Raw | ConvertFrom-Json
$outcome=[ordered]@{
    schema='BKL051_F06_QHY_READ_ONLY_ENVIRONMENT_V1'
    host=$env:COMPUTERNAME
    presentMatches=$present.Count
    enumeratedIncludingNonPresentMatches=$known.Count
    signedDriverBindings=$active.Count
    driverStoreMatchingLines=@($storeMatches | Sort-Object -Unique)
    ascomRegistration=$registration
    ascomRegisteredMatches=@($registration | Where-Object {$_.clsidPresent}).Count
    existingR4Reservation=$record.reservation
    releaseReceiptPresent=(Test-Path -LiteralPath (Join-Path $r4 ($record.reservation+'-released.json')))
    pixInsightStartedByAudit=$false
    driverInstallationAttempted=$false
}
$bytes=[Text.Encoding]::UTF8.GetBytes(($outcome | ConvertTo-Json -Depth 7)+[char]10)
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
([pscustomobject]$outcome) | Select-Object presentMatches,enumeratedIncludingNonPresentMatches,signedDriverBindings,ascomRegisteredMatches |
  ConvertTo-Json -Compress