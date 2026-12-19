# Offline only. Both publishers resolve these local functions instead of HTTP and sleep.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
function Invoke-WebRequest {
    param($Uri,$Method,$Headers,$ContentType,$Body,$TimeoutSec,[switch]$UseBasicParsing)
    $trace.calls++
    if ($Uri.Host -ne 'example.invalid' -or $Method -ne 'Post' -or $Body -cne $trace.body -or
        $Headers['Idempotency-Key'] -ne $trace.id) { $trace.changed = $true }
    $code = $trace.codes[[math]::Min($trace.calls-1,$trace.codes.Count-1)]
    if ($code -eq 0) { throw [System.TimeoutException]::new('Mock timeout') }
    if ($code -ge 400) {
        $errorResponse = [System.Exception]::new("Mock HTTP $code")
        $errorResponse | Add-Member -NotePropertyName Response -NotePropertyValue ([pscustomobject]@{StatusCode=$code})
        throw $errorResponse
    }
    [pscustomobject]@{StatusCode=$code}
}
function Start-Sleep {
    param($Seconds)
    $trace.waits += $Seconds
    if ($trace.expire) { [Threading.Thread]::Sleep(1600) }
}
$cases = @(
    @{name='first';codes=@(200);limit=2;calls=1;waits='';result='PASS'}
    @{name='disabled';codes=@(503);limit=0;calls=1;waits='';result='Mock HTTP 503'}
    @{name='exhausted';codes=@(503);limit=2;calls=3;waits='1,2';result='Mock HTTP 503'}
    @{name='permanent';codes=@(400);limit=2;calls=1;waits='';result='Mock HTTP 400'}
    @{name='recover';codes=@(408,429,201);limit=2;calls=3;waits='1,2';result='PASS'}
    @{name='timeout';codes=@(0,200);limit=1;calls=2;waits='1';result='PASS'}
    @{name='expired';codes=@(503,200);limit=2;calls=1;waits='1';result='already stale'}
    @{name='future';codes=@(200);limit=2;calls=0;waits='';result='in the future'}
)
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
            [IO.File]::WriteAllText($path,$trace.body)
            try {
                $receipt = & $publisher -ProjectionPath $path -Endpoint 'https://example.invalid/test' -BearerToken 'test-only' -MaxRetries $case.limit
                $outcome = if ($receipt -match 'PUBLISH RESULT: PASS' -and $receipt.Contains($id)) { 'PASS' } else { 'Missing receipt' }
            } catch { $outcome = $_.Exception.Message }
            $row = "$channel/$($case.name) calls=$($trace.calls) waits=$($trace.waits -join ',') outcome=$outcome"
            Write-Output $row
            if ($trace.changed -or $trace.calls -ne $case.calls -or ($trace.waits -join ',') -ne $case.waits -or $outcome -notmatch $case.result) {
                $failures += "$channel/$($case.name)"
            }
        }
    }
    if ($failures.Count) { throw ($failures -join ', ') }
} finally {
    $env:COMPUTERNAME = $originalHost
    Remove-Item -LiteralPath $path -Force
}
