[CmdletBinding()]
param(
    [string]$ProjectionPath = 'C:\DigitalStarGate\TelemetryRuntime\observatory-status.json',
    [Parameter(Mandatory = $true)][string]$Endpoint,
    [string]$BearerToken = $env:DSG_TELEMETRY_INGEST_TOKEN,
    [ValidateRange(1, 120)][int]$TimeoutSeconds = 10,
    [ValidateRange(0, 5)][int]$MaxRetries = 2,
    [switch]$ValidateOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Convert-ObservationPublicationTime([object]$Value) {
    # Older PowerShell Core versions deserialize ISO timestamps as DateTime.
    if ($Value -is [datetime] -and $Value.Kind -ne [DateTimeKind]::Unspecified) {
        return $Value.ToUniversalTime()
    }
    $instant = [DateTimeOffset]::MinValue
    if ($Value -isnot [string] -or
        $Value -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?(?:Z|[+-]\d{2}:\d{2})$' -or
        -not [DateTimeOffset]::TryParse($Value, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::None, [ref]$instant)) {
        throw 'Invalid observatory timestamp or missing UTC offset.'
    }
    return $instant.UtcDateTime
}

function Test-Projection {
    param([Parameter(Mandatory = $true)]$Payload)

    if ([string]$Payload.schema_version -ne '1.1') { throw 'Projection schema_version must be 1.1.' }

    $safetyState = ([string]$Payload.safety.observed_state).Trim().ToUpperInvariant()
    if ($safetyState -notin @('SAFE','UNSAFE','UNKNOWN')) {
        throw 'safety.observed_state must be SAFE, UNSAFE, or UNKNOWN.'
    }

    $safetyAuthority = ([string]$Payload.safety.authority).Trim().ToUpperInvariant()
    if ([string]::IsNullOrWhiteSpace($safetyAuthority)) { throw 'safety.authority is required.' }
    if ($safetyAuthority -notin @('LOCAL_SAFETY_AUTHORITY','NINA_SAFETY_MONITOR_OBSERVATION')) {
        throw 'Unsupported safety.authority.'
    }

    if ([string]::IsNullOrWhiteSpace([string]$Payload.correlation_id)) { throw 'correlation_id is required.' }

    $observed = Convert-ObservationPublicationTime $Payload.observed_at_utc
    $freshUntil = Convert-ObservationPublicationTime $Payload.fresh_until_utc
    $now = [datetime]::UtcNow
    if ($observed -gt $now) { throw 'Projection observation is in the future.' }
    if ($freshUntil -lt $observed) { throw 'fresh_until_utc precedes observed_at_utc.' }
    if ($freshUntil -lt $now) { throw 'Projection is already stale; refusing publication.' }

    $guid = [guid]::Empty
    if (-not [guid]::TryParse([string]$Payload.correlation_id, [ref]$guid)) { throw 'correlation_id must be a UUID.' }
}

function Test-Endpoint {
    param([Parameter(Mandatory = $true)][uri]$Uri)
    if ($Uri.Scheme -eq 'https') { return }
    if ($Uri.Scheme -eq 'http' -and @('localhost','127.0.0.1','::1') -contains $Uri.Host) { return }
    throw 'Telemetry publication requires HTTPS; HTTP is allowed only for localhost integration testing.'
}

if (-not (Test-Path -LiteralPath $ProjectionPath -PathType Leaf)) { throw "Projection not found: $ProjectionPath" }
$uri = [uri]$Endpoint
Test-Endpoint -Uri $uri

# Use the same UTF-8 bytes for validation and all attempts on both PowerShell editions.
$utf8 = [Text.UTF8Encoding]::new($false, $true)
$bytes = [IO.File]::ReadAllBytes((Resolve-Path -LiteralPath $ProjectionPath).ProviderPath)
$raw = $utf8.GetString($bytes)
if ($raw.Length -gt 0 -and $raw[0] -eq [char]0xFEFF) {
    $raw = $raw.Substring(1)
    $bytes = $utf8.GetBytes($raw)
}
$jsonOptions = @{}
if ((Get-Command ConvertFrom-Json).Parameters.ContainsKey('DateKind')) { $jsonOptions.DateKind = 'String' }
$payload = $raw | ConvertFrom-Json @jsonOptions
Test-Projection -Payload $payload

if ($ValidateOnly) {
    Write-Output ('VALIDATION RESULT: PASS schema={0} safety={1}/{2} observed={3} fresh_until={4} correlation_id={5}' -f $payload.schema_version, $payload.safety.observed_state, $payload.safety.authority, $payload.observed_at_utc, $payload.fresh_until_utc, $payload.correlation_id)
    exit 0
}

if ([string]::IsNullOrWhiteSpace($BearerToken)) { throw 'DSG_TELEMETRY_INGEST_TOKEN/BearerToken is required for publication.' }

$headers = @{
    Authorization = "Bearer $BearerToken"
    'Idempotency-Key' = [string]$payload.correlation_id
}

$attempt = 0
while ($true) {
    $attempt++
    if ($attempt -gt 1) { Test-Projection -Payload $payload }
    try {
        $response = Invoke-WebRequest -Uri $uri -Method Post -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $bytes -TimeoutSec $TimeoutSeconds -UseBasicParsing
    }
    catch {
        $status = $null
        if ($_.Exception.PSObject.Properties['Response'] -and $null -ne $_.Exception.Response) {
            try { $status = [int]$_.Exception.Response.StatusCode } catch { }
        }
        $transient = ($null -eq $status) -or $status -eq 408 -or $status -eq 429 -or $status -ge 500
        if (-not $transient -or $attempt -gt $MaxRetries) { throw }
        $delay = [math]::Min(30, [math]::Pow(2, $attempt - 1))
        Start-Sleep -Seconds $delay
        continue
    }

    # A transport success without a matching receipt is ambiguous. Do not
    # retry it or print the response body as a successful publication.
    try {
        $content = $response.Content
        if ($content -is [byte[]]) { $content = [Text.Encoding]::UTF8.GetString($content) }
        if ($response.StatusCode -ne 202 -or $content -isnot [string] -or -not $content.TrimStart().StartsWith('{')) {
            throw 'Unexpected response'
        }
        $receipt = $content | ConvertFrom-Json -ErrorAction Stop
        if ($receipt.result -isnot [string] -or $receipt.result -cne 'accepted' -or
            $receipt.correlation_id -isnot [string] -or $receipt.correlation_id -cne $headers['Idempotency-Key']) {
            throw 'Receipt mismatch'
        }
        # The local PowerShell status relay returns only result and correlation_id.
        if ($receipt.PSObject.Properties['channel']) {
            if ($receipt.channel -isnot [string] -or $receipt.channel -cne 'observatory_status') { throw 'Wrong channel' }
        } elseif (-not $uri.IsLoopback) { throw 'Missing channel' }
    } catch { throw 'Invalid relay receipt. Publication unconfirmed.' }
    Write-Output ('PUBLISH RESULT: PASS status={0} attempt={1} observed={2} correlation_id={3}' -f $response.StatusCode, $attempt, $payload.observed_at_utc, $payload.correlation_id)
    break
}
