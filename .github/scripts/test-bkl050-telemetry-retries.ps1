# Offline only. Both publishers resolve these local functions instead of HTTP and sleep.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
function Invoke-WebRequest {
    param($Uri,$Method,$Headers,$ContentType,$Body,$TimeoutSec,[switch]$UseBasicParsing)
    $trace.calls++
    if ($Uri.Host -ne $trace.host -or $Method -ne 'Post' -or $ContentType -ne 'application/json; charset=utf-8' -or
        $Body -isnot [byte[]] -or [Text.Encoding]::UTF8.GetString($Body) -cne $trace.body -or
        $Headers['Idempotency-Key'] -ne $trace.id) { $trace.changed = $true }
    $code = $trace.codes[[math]::Min($trace.calls-1,$trace.codes.Count-1)]
    if ($code -eq 0) { throw [System.TimeoutException]::new('Mock timeout') }
    if ($code -ge 400) {
        $errorResponse = [System.Exception]::new("Mock HTTP $code")
        $errorResponse | Add-Member -NotePropertyName Response -NotePropertyValue ([pscustomobject]@{StatusCode=$code})
        throw $errorResponse
    }
    $ack = @{result='accepted';channel=$trace.channel;correlation_id=$trace.id}
    switch ($trace.scenario) {
        'otherId' { $ack.correlation_id = [guid]::NewGuid().ToString() }
        'otherChannel' { $ack.channel = 'other' }
        'rejected' { $ack.result = 'rejected' }
        'noChannel' { $ack.Remove('channel') }
        'local' { $ack.Remove('channel') }
        'arrayId' { $ack.correlation_id = @($trace.id) }
    }
    $content = $ack | ConvertTo-Json -Compress
    if ($trace.scenario -eq 'malformed') { $content = '<html>OK</html>' }
    if ($trace.scenario -eq 'wrapped') { $content = "[$content]" }
    [pscustomobject]@{StatusCode=$code;Content=$content}
}
function Start-Sleep {
    param($Seconds)
    $trace.waits += $Seconds
    if ($trace.expire) { [Threading.Thread]::Sleep(1600) }
}
$cases = @(
    @{name='wrongStatus';codes=@(200);limit=2;calls=1;waits='';result='Invalid relay receipt'}
    @{name='first';codes=@(202);limit=2;calls=1;waits='';result='PASS'}
    @{name='disabled';codes=@(503);limit=0;calls=1;waits='';result='Mock HTTP 503'}
    @{name='exhausted';codes=@(503);limit=2;calls=3;waits='1,2';result='Mock HTTP 503'}
    @{name='permanent';codes=@(400);limit=2;calls=1;waits='';result='Mock HTTP 400'}
    @{name='older';codes=@(409);limit=2;calls=1;waits='';result='Mock HTTP 409'}
    @{name='recover';codes=@(408,429,202);limit=2;calls=3;waits='1,2';result='PASS'}
    @{name='timeout';codes=@(0,202);limit=1;calls=2;waits='1';result='PASS'}
    @{name='expired';codes=@(503,202);limit=2;calls=1;waits='1';result='already stale'}
    @{name='future';codes=@(202);limit=2;calls=0;waits='';result='in the future'}
)
foreach ($scenario in @('otherId','otherChannel','rejected','noChannel','malformed','wrapped','arrayId')) {
    $cases += @{name=$scenario;codes=@(202);limit=2;calls=1;waits='';result='Invalid relay receipt'}
}
$cases += @{name='local';codes=@(202);limit=2;calls=1;waits='';result='PASS'}
$path = [IO.Path]::GetTempFileName()
$originalHost = $env:COMPUTERNAME
$failures = @()
try {
    $env:COMPUTERNAME = 'TEST-PUBLISHER'
    foreach ($channel in @('EagleHealth','ObservatoryStatus')) {
        $publisher = Join-Path $PSScriptRoot "../../scripts/telemetry/Publish-${channel}Telemetry.ps1"
        foreach ($case in $cases) {
            $id = [guid]::NewGuid().ToString()
            $now = [datetime]::UtcNow
            $data = @{
                observed_at_utc=$now.AddMinutes(-1).ToString('o')
                fresh_until_utc=$now.AddMinutes(2).ToString('o')
            }
            if ($channel -eq 'EagleHealth') {
                $data += @{
                    schema_version='1.0';component='DSG.EagleHealthPortalProjection';host=$env:COMPUTERNAME
                    source_component='DSG.EagleHostHealthCollector';source_correlation_id=$id
                    summary=@{state='UNAVAILABLE';reason='REQUIRED_SIGNAL_NOT_CURRENT';score=$null}
                    diagnostics=@{projection_mode='READ_ONLY_PUBLIC';automatic_remediation=$false;safety_authority='OUTSIDE_SCOPE'}
                }
            } else {
                $data += @{schema_version='1.1';correlation_id=$id;safety=@{observed_state='UNKNOWN';authority='LOCAL_SAFETY_AUTHORITY'}}
            }
            if ($case.name -eq 'expired') { $data.fresh_until_utc = $now.AddSeconds(1).ToString('o') }
            if ($case.name -eq 'future') { $data.observed_at_utc = $now.AddMinutes(1).ToString('o') }
            $trace = @{calls=0;waits=@();codes=$case.codes;changed=$false;id=$id;body=($data | ConvertTo-Json);expire=($case.name -eq 'expired')}
            $trace.channel = if ($channel -eq 'EagleHealth') { 'eagle_health' } else { 'observatory_status' }
            $trace.scenario = $case.name
            $trace.host = if ($case.name -eq 'local') { '127.0.0.1' } else { 'example.invalid' }
            $expected = if ($case.name -eq 'local' -and $channel -eq 'EagleHealth') { 'Invalid relay receipt' } else { $case.result }
            [IO.File]::WriteAllText($path,$trace.body)
            try {
                $receipt = & $publisher -ProjectionPath $path -Endpoint "https://$($trace.host)/test" -BearerToken 'test-only' -MaxRetries $case.limit
                $outcome = if ($receipt -match 'PUBLISH RESULT: PASS' -and $receipt.Contains($id)) { 'PASS' } else { 'Missing receipt' }
            } catch { $outcome = $_.Exception.Message }
            $row = "$channel/$($case.name) calls=$($trace.calls) waits=$($trace.waits -join ',') outcome=$outcome"
            Write-Output $row
            if ($trace.changed -or $trace.calls -ne $case.calls -or ($trace.waits -join ',') -ne $case.waits -or $outcome -notmatch $expected) {
                $failures += "$channel/$($case.name)"
            }
        }
    }
    if ($failures.Count) { throw ($failures -join ', ') }
} finally {
    $env:COMPUTERNAME = $originalHost
    Remove-Item -LiteralPath $path -Force
}
