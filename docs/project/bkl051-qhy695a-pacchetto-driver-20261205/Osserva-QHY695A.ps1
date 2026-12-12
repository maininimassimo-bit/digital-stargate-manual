param(
    [ValidateRange(1,120)]
    [int]$Seconds = 1
)

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') {
    throw 'Eseguire su DSG-Shared.'
}

$hardwarePattern = '^USB\\VID_1618&PID_(6952|6953)(?:&|\\|$)'
$deadline = [Diagnostics.Stopwatch]::StartNew()
$events = [Collections.Generic.List[object]]::new()
$previous = $null

do {
    $observed = @(foreach ($device in Get-PnpDevice -PresentOnly) {
        if ($device.InstanceId -notmatch $hardwarePattern) {
            continue
        }

        $pidUsb = $Matches[1]
        $properties = @{}
        $keys = @(
            'DEVPKEY_Device_DriverVersion'
            'DEVPKEY_Device_DriverInfPath'
            'DEVPKEY_Device_ProblemCode'
        )
        foreach ($property in Get-PnpDeviceProperty -InstanceId $device.InstanceId -KeyName $keys -ErrorAction SilentlyContinue) {
            $properties[$property.KeyName] = $property.Data
        }

        [ordered]@{
            hardwareId = "USB\VID_1618&PID_$pidUsb"
            phase = if ($pidUsb -eq '6952') { 'firmware' } else { 'io' }
            status = $device.Status
            problemCode = $properties['DEVPKEY_Device_ProblemCode']
            driverVersion = $properties['DEVPKEY_Device_DriverVersion']
            driverInfName = [IO.Path]::GetFileName([string]$properties['DEVPKEY_Device_DriverInfPath'])
        }
    })
    $sorted = @($observed | Sort-Object { $_.hardwareId }, { $_.driverInfName }, { $_.status })
    $state = ConvertTo-Json -InputObject $sorted -Depth 4 -Compress
    if ($state -cne $previous) {
        $events.Add([ordered]@{ utc = [DateTime]::UtcNow.ToString('o'); present = $sorted })
        $previous = $state
    }
    if ($Seconds -gt 1 -and $deadline.Elapsed.TotalSeconds -lt $Seconds) {
        Start-Sleep -Milliseconds 400
    }
} while ($Seconds -gt 1 -and $deadline.Elapsed.TotalSeconds -lt $Seconds)

[ordered]@{
    schema = 'BKL051_QHY695A_GUEST_USB_OBSERVATION_V1'
    sessionId = [Diagnostics.Process]::GetCurrentProcess().SessionId
    events = $events.ToArray()
    firmwareSeen = @($events | ForEach-Object present | Where-Object phase -eq 'firmware').Count -gt 0
    ioSeen = @($events | ForEach-Object present | Where-Object phase -eq 'io').Count -gt 0
} | ConvertTo-Json -Depth 6
