param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'Host inatteso.'}

$policyPath='HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services'
$policy=$null
if(Test-Path -LiteralPath $policyPath){
    $policy=Get-ItemProperty -LiteralPath $policyPath
}
$pnpSetting=$null
if($null -ne $policy){
    $pnpSetting=$policy.PSObject.Properties['fDisablePNPRedir']
}
$prefix='(?:^|\\)VID_1618&PID_695[23](?:[\\&]|$)'
$devices=@(Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match $prefix })
$signed=@(Get-CimInstance Win32_PnPSignedDriver | Where-Object { $_.DeviceID -match $prefix })
$records=@(foreach($device in $devices){
    $driver=@($signed | Where-Object DeviceID -eq $device.InstanceId)
    $identity=[regex]::Match($device.InstanceId,'VID_[0-9A-Fa-f]{4}&PID_[0-9A-Fa-f]{4}').Value.ToUpperInvariant()
    [ordered]@{
      vidPid=$identity
      status=[string]$device.Status
      hasMatchingSignedDriver=(@($driver | Where-Object IsSigned -eq $true).Count -gt 0)
    }
})
$receipt=[ordered]@{
  schema='BKL051_F06_QHY_USB_TRANSPORT_READ_ONLY_V1'
  host=$env:COMPUTERNAME
  observerSession=[Diagnostics.Process]::GetCurrentProcess().SessionId
  termService=[string](Get-Service TermService).Status
  guestRemoteDesktopVirtualizationService=[string](Get-Service vmicrdv).Status
  explicitPnpPolicyValuePresent=($null -ne $pnpSetting)
  explicitPnpPolicyValue=if($null -ne $pnpSetting){[int]$pnpSetting.Value}else{$null}
  matchingPresentDevices=$devices.Count
  devices=$records
  physicalHostInspected=$false
  vmConnectRedirectionTested=$false
  transportQualified=$false
  admissionRequested=$false
  pixInsightStarted=$false
}
$data=($receipt|ConvertTo-Json -Depth 6)+[Environment]::NewLine
$bytes=[Text.Encoding]::UTF8.GetBytes($data)
$stream=[IO.File]::Open($Output,'CreateNew','Write','None')
try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}