[CmdletBinding()]
param(
    [string]$ProjectionPath = (Join-Path $env:LOCALAPPDATA 'DigitalStarGate\telemetry\eagle-health-public.json'),
    [Parameter(Mandatory = $true)][string]$Endpoint,
    [string]$BearerToken = $env:DSG_TELEMETRY_INGEST_TOKEN,
    [ValidateRange(1,120)][int]$TimeoutSeconds = 10,
    [ValidateRange(0,5)][int]$MaxRetries = 2,
    [switch]$ValidateOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Test-Endpoint([uri]$Uri) {
    if ($Uri.Scheme -eq 'https') { return }
    if ($Uri.Scheme -eq 'http' -and @('localhost','127.0.0.1','::1') -contains $Uri.Host) { return }
    throw 'EAGLE health publication requires HTTPS; HTTP is allowed only for localhost integration testing.'
}

function Convert-EaglePublicationTime([object]$Value) {
    # Older PowerShell Core versions deserialize ISO timestamps as DateTime.
    if ($Value -is [datetime] -and $Value.Kind -ne [DateTimeKind]::Unspecified) {
        return $Value.ToUniversalTime()
    }
    $instant = [DateTimeOffset]::MinValue
    if ($Value -isnot [string] -or
        $Value -notmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?(?:Z|[+-]\d{2}:\d{2})$' -or
        -not [DateTimeOffset]::TryParse($Value, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::None, [ref]$instant)) {
        throw 'Invalid EAGLE timestamp or missing UTC offset.'
    }
    return $instant.UtcDateTime
}

function Test-Projection($Payload) {
    if ([string]$Payload.schema_version -ne '1.0') { throw 'schema_version must be 1.0.' }
    if ([string]$Payload.component -ne 'DSG.EagleHealthPortalProjection') { throw 'Invalid component.' }
    if ([string]$Payload.host -ne $env:COMPUTERNAME) { throw 'Projection host must match local computer.' }
    if ([string]$Payload.source_component -ne 'DSG.EagleHostHealthCollector') { throw 'Invalid source_component.' }
    if ([string]$Payload.summary.state -notin @('HEALTHY','DEGRADED','UNAVAILABLE')) { throw 'Invalid EAGLE Health summary state.' }
    if ([string]::IsNullOrWhiteSpace([string]$Payload.summary.reason)) { throw 'EAGLE Health summary reason is required.' }
    if ([string]$Payload.diagnostics.projection_mode -ne 'READ_ONLY_PUBLIC') { throw 'Projection must be READ_ONLY_PUBLIC.' }
    if ([bool]$Payload.diagnostics.automatic_remediation) { throw 'Automatic remediation must remain false.' }
    if ([string]$Payload.diagnostics.safety_authority -ne 'OUTSIDE_SCOPE') { throw 'Safety Authority must remain outside scope.' }
    if ([string]::IsNullOrWhiteSpace([string]$Payload.source_correlation_id)) { throw 'source_correlation_id is required.' }

    $observed = Convert-EaglePublicationTime $Payload.observed_at_utc
    $freshUntil = Convert-EaglePublicationTime $Payload.fresh_until_utc
    $now = [datetime]::UtcNow
    if ($observed -gt $now) { throw 'Projection observation is in the future.' }
    if ($freshUntil -lt $observed) { throw 'fresh_until_utc precedes observed_at_utc.' }
    if ($freshUntil -lt $now) { throw 'Projection is already stale; refusing publication.' }
}

if (-not (Test-Path -LiteralPath $ProjectionPath -PathType Leaf)) { throw "Projection not found: $ProjectionPath" }
$uri = [uri]$Endpoint
Test-Endpoint $uri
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
Test-Projection $payload

if ($ValidateOnly) {
    Write-Output ('VALIDATION RESULT: PASS component={0} host={1} observed={2} fresh_until={3} correlation_id={4}' -f $payload.component,$payload.host,$payload.observed_at_utc,$payload.fresh_until_utc,$payload.source_correlation_id)
    exit 0
}

if ([string]::IsNullOrWhiteSpace($BearerToken)) { throw 'DSG_TELEMETRY_INGEST_TOKEN/BearerToken is required for publication.' }
$headers = @{ Authorization="Bearer $BearerToken"; 'Idempotency-Key'=[string]$payload.source_correlation_id }

$attempt = 0
while ($true) {
    $attempt++
    if ($attempt -gt 1) { Test-Projection -Payload $payload }
    try {
        $response = Invoke-WebRequest -Uri $uri -Method Post -Headers $headers -ContentType 'application/json; charset=utf-8' -Body $bytes -TimeoutSec $TimeoutSeconds -UseBasicParsing
    }
    catch {
        $status = $null
        if ($_.Exception.PSObject.Properties['Response'] -and $null -ne $_.Exception.Response) { try { $status = [int]$_.Exception.Response.StatusCode } catch {} }
        $transient = ($null -eq $status) -or $status -eq 408 -or $status -eq 429 -or $status -ge 500
        if (-not $transient -or $attempt -gt $MaxRetries) { throw }
        Start-Sleep -Seconds ([math]::Min(30,[math]::Pow(2,$attempt-1)))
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
        if ($receipt.channel -isnot [string] -or $receipt.channel -cne 'eagle_health') { throw 'Wrong channel' }
    } catch { throw 'Invalid relay receipt. Publication unconfirmed.' }
    Write-Output ('PUBLISH RESULT: PASS status={0} attempt={1} observed={2} correlation_id={3}' -f $response.StatusCode,$attempt,$payload.observed_at_utc,$payload.source_correlation_id)
    break
}
