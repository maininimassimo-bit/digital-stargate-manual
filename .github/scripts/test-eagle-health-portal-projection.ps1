Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$script = Join-Path $repo 'scripts\telemetry\Export-EagleHealthPortalProjection.ps1'
$root = Join-Path ([IO.Path]::GetTempPath()) ('dsg-g7b-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root -Force | Out-Null
$originalComputerName = $env:COMPUTERNAME
try {
    $env:COMPUTERNAME = 'CI-EAGLE-FIXTURE'
    $input = Join-Path $root 'eagle-health.json'
    $output = Join-Path $root 'eagle-health-portal.json'
    $source = [ordered]@{
        schema_version='1.0'; component='DSG.EagleHostHealthCollector'; computer='EAGLE30154';
        observed_at_utc='2026-09-04T16:37:19.443Z'; fresh_until_utc='2026-09-04T16:39:19.443Z'; quality='CURRENT'; correlation_id='test-correlation';
        summary=[ordered]@{state='UNKNOWN';reasons=@([ordered]@{code='POLICY_NOT_ACTIVATED'})};
        signals=[ordered]@{
            cpu=[ordered]@{state='OBSERVED';quality='CURRENT';observed_at_utc='2026-09-04T16:37:19.443Z';fresh_until_utc='2026-09-04T16:39:19.443Z';source='Win32_Processor';cadence_class='FAST';reason=$null;data=[ordered]@{model='CPU';physical_cores=4;logical_processors=8;load_pct=12;window_avg_pct=$null;window_peak_pct=$null;temperature_c=$null}}
            memory=[ordered]@{state='OBSERVED';quality='CURRENT';observed_at_utc='2026-09-04T16:37:19.443Z';fresh_until_utc='2026-09-04T16:39:19.443Z';source='Win32_OperatingSystem';cadence_class='FAST';reason=$null;data=[ordered]@{total_physical_bytes=1000;available_physical_bytes=400;available_ratio=0.4;memory_pressure=$null}}
            storage=[ordered]@{state='OBSERVED';quality='CURRENT';observed_at_utc='2026-09-04T16:37:19.443Z';fresh_until_utc='2026-09-04T16:39:19.443Z';source='Win32_LogicalDisk/Get-PhysicalDisk';cadence_class='MEDIUM';reason=$null;data=[ordered]@{logical_disks=@([ordered]@{device_id='C:';volume_name='OS';filesystem='NTFS';size_bytes=1000;free_bytes=300;free_ratio=0.3;free_pct=30});physical_disks=@([ordered]@{friendly_name='Disk';media_type='SSD';bus_type='SATA';health_status='Healthy';operational_status=@('OK');size_bytes=1000});reliability=[ordered]@{available=$false;temperature_c=$null;temperature_max_c=$null;wear_pct=$null;reason='UNAVAILABLE_UNLESS_SEPARATELY_VERIFIED'}}}
            uptime=[ordered]@{state='OBSERVED';quality='CURRENT';observed_at_utc='2026-09-04T16:37:19.443Z';fresh_until_utc='2026-09-04T16:39:19.443Z';source='Win32_OperatingSystem';cadence_class='MEDIUM';reason=$null;data=[ordered]@{last_boot_at_utc='2026-09-01T00:00:00.000Z';uptime_seconds=100;unexpected_reboot_observed=$null}}
            time_sync=[ordered]@{state='OBSERVED';quality='CURRENT';observed_at_utc='2026-09-04T16:37:19.443Z';fresh_until_utc='2026-09-04T16:39:19.443Z';source='W32Time service state';cadence_class='MEDIUM';reason=$null;data=[ordered]@{service_state='Running';time_source=$null;stratum=$null;last_successful_sync_utc=$null;offset_ms=$null}}
            processes=[ordered]@{state='OBSERVED';quality='CURRENT';observed_at_utc='2026-09-04T16:37:19.443Z';fresh_until_utc='2026-09-04T16:39:19.443Z';source='Windows process table';cadence_class='FAST';reason=$null;data=[ordered]@{items=@([ordered]@{name='NINA';pid=1234})}}
        };
        diagnostics=[ordered]@{collector_mode='READ_ONLY';safety_authority='OUTSIDE_SCOPE';automatic_remediation=$false}
    }
    $source | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $input -Encoding UTF8
    & $script -InputPath $input -OutputPath $output | Out-Null
    $p = Get-Content -LiteralPath $output -Raw | ConvertFrom-Json
    if ($p.component -ne 'DSG.EagleHealthPortalProjection') { throw 'Wrong component.' }
    if ($p.summary.state -ne 'UNAVAILABLE' -or $p.summary.reason -ne 'REQUIRED_SIGNAL_NOT_CURRENT') { throw 'Fail-closed summary changed.' }
    if ($p.host -ne 'EAGLE30154') { throw 'Host provenance lost.' }
    if ($null -eq $p.signals.cpu -or $null -eq $p.signals.storage) { throw 'Required signals missing.' }
    if ($null -ne $p.signals.PSObject.Properties['processes']) { throw 'Process details leaked to public projection.' }
    if ($p.signals.storage.data.logical_disks[0].free_pct -ne 30) { throw 'Logical capacity not preserved.' }
    if ($p.signals.storage.data.physical_disks[0].health_status -ne 'Healthy') { throw 'Physical health not preserved.' }
    if ($p.diagnostics.projection_mode -ne 'READ_ONLY_PUBLIC' -or $p.diagnostics.automatic_remediation -ne $false) { throw 'Read-only boundary changed.' }

    # Exercise the actual policy and public exporter with synthetic, fresh windows.
    $stamp = [datetime]::UtcNow.AddMinutes(-1).ToString('o')
    $until = [datetime]::UtcNow.AddMinutes(10).ToString('o')
    foreach ($item in @($source) + @($source.signals.Values)) {
        $item.observed_at_utc = $stamp
        $item.fresh_until_utc = $until
    }
    $source.signals.time_sync.data.last_successful_sync_utc = $stamp
    $source.signals.storage.data.logical_disks += @([ordered]@{
        device_id='D:';volume_name='Data';filesystem='NTFS';size_bytes=1000;free_bytes=200;free_ratio=0.2;free_pct=20
    })
    $source.signals.cpu.data.samples = @(90,90,90,90,90)
    $source.signals.memory.data.available_pct_samples = @(20,20,20,20,20)
    $baseline = $source | ConvertTo-Json -Depth 12
    $failures = @()
    foreach ($case in @('boundary','cpuHigh','memoryLow','mixed','short','missing','cpuNegative','cpuLarge','memoryNegative','memoryLarge','diskLarge','duplicate','zero','recovery')) {
        $candidate = $baseline | ConvertFrom-Json
        $s = $candidate.signals
        $expected = 'HEALTHY/100'
        switch ($case) {
            'cpuHigh' { $s.cpu.data.samples = @(91,92,93,94,95); $expected='DEGRADED/50' }
            'memoryLow' { $s.memory.data.available_pct_samples = @(19,18,17,16,15); $expected='DEGRADED/50' }
            'mixed' { $s.cpu.data.samples = @(91,92,90,94,95); $s.memory.data.available_pct_samples = @(19,20,17,16,15) }
            'short' { $s.cpu.data.samples = @(10,10,10,10); $expected='UNAVAILABLE/' }
            'missing' { $s.memory.data.available_pct_samples[2] = $null; $expected='UNAVAILABLE/' }
            'cpuNegative' { $s.cpu.data.samples[0] = -1; $expected='UNAVAILABLE/' }
            'cpuLarge' { $s.cpu.data.samples[1] = 101; $expected='UNAVAILABLE/' }
            'memoryNegative' { $s.memory.data.available_pct_samples[2] = -1; $expected='UNAVAILABLE/' }
            'memoryLarge' { $s.memory.data.available_pct_samples[3] = 101; $expected='UNAVAILABLE/' }
            'diskLarge' { $s.storage.data.logical_disks[0].free_pct = 101; $expected='UNAVAILABLE/' }
            'duplicate' { $s.storage.data.logical_disks += @($s.storage.data.logical_disks[1]); $expected='UNAVAILABLE/' }
            'zero' { $s.cpu.data.samples = @(0,0,0,0,0); $s.memory.data.available_pct_samples = @(0,0,0,0,0); $expected='DEGRADED/50' }
        }
        $candidate | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $input -Encoding UTF8
        & $script -InputPath $input -OutputPath $output | Out-Null
        $raw = Get-Content -LiteralPath $output -Raw
        foreach ($field in @('observed_at_utc','fresh_until_utc')) {
            $pattern = '"' + $field + '"\s*:\s*"\d{4}-\d{2}-\d{2}T[^"]+Z"'
            if ([regex]::Matches($raw, $pattern).Count -ne 6) { throw "UTC timestamps lost for $field" }
        }
        $public = $raw | ConvertFrom-Json
        $actual = "$($public.summary.state)/$($public.summary.score)"
        if ($actual -ne $expected -or ($expected -eq 'UNAVAILABLE/' -and $null -ne $public.summary.score)) {
            $failures += "$case=$actual"
        }
        if ($public.signals.cpu.data.PSObject.Properties['samples'] -or $public.signals.memory.data.PSObject.Properties['available_pct_samples']) {
            throw 'Private window leaked to the public projection.'
        }
        $expectedReason = switch ($case) {
            { $_ -in @('diskLarge','duplicate') } { 'STORAGE_C_OR_D_NOT_COMPUTABLE'; break }
            { $expected -eq 'UNAVAILABLE/' } { 'WINDOW_NOT_COMPUTABLE'; break }
            { $expected -eq 'DEGRADED/50' } { 'THRESHOLD_EXCEEDED'; break }
            default { 'ALL_REQUIRED_SIGNALS_HEALTHY' }
        }
        if ($public.summary.reason -ne $expectedReason) { $failures += "$case=$($public.summary.reason)" }
        Write-Output "$case=$actual $($public.summary.reason)"
    }
    if ($failures.Count) { throw ($failures -join ', ') }

    # End-to-end failure isolation. Every probe is replaced, including non-public ones.
    $collector = Join-Path $repo 'scripts/telemetry/Export-EagleHostHealth.ps1'
    $window = Join-Path $root 'window.json'
    $probes = @{
        cpu = { @{model='TEST';physical_cores=2;logical_processors=2;load_pct=12;window_avg_pct=$null;window_peak_pct=$null;temperature_c=$null} }
        memory = { @{total_physical_bytes=1000;available_physical_bytes=400;available_ratio=0.4;memory_pressure=$null} }
        storage = {
            $disks = foreach ($id in @('C:','D:')) {
                @{device_id=$id;volume_name='TEST';filesystem='NTFS';size_bytes=1000;free_bytes=300;free_ratio=0.3;free_pct=30}
            }
            @{logical_disks=$disks;physical_disks=@();reliability=@{available=$false;temperature_c=$null;temperature_max_c=$null;wear_pct=$null;reason='TEST'}}
        }
        uptime = { @{last_boot_at_utc=[datetime]::UtcNow.AddMinutes(-2).ToString('o');uptime_seconds=120;unexpected_reboot_observed=$null} }
        time_sync = { @{service_state='Running';time_source='TEST';stratum=3;last_successful_sync_utc=[datetime]::UtcNow.AddMinutes(-1).ToString('o');offset_ms=0} }
    }
    foreach ($name in @('processes','plugin_heartbeat','usb_com','log_sources','scheduled_tasks','pending_reboot','windows_update','event_log')) {
        $probes[$name] = { @{items=@()} }
    }
    # Exercise the publisher's validation path only. Never read a configured token.
    $publisher = Join-Path $repo 'scripts/telemetry/Publish-EagleHealthTelemetry.ps1'
    $validate = @{ ProjectionPath=$output; Endpoint='https://example.invalid/v1/eagle-health'; BearerToken=''; ValidateOnly=$true }
    $validationErrors = @()
    $probeFailures = @()
    foreach ($failedProbe in @('cpu','memory','storage','uptime','time_sync')) {
        $stages = @('healthy','failure')
        if ($failedProbe -in @('cpu','memory')) { $stages += 'warming' }
        $stages += 'recovery'
        foreach ($stage in $stages) {
            $overrides = $probes.Clone()
            if ($stage -eq 'failure') { $overrides[$failedProbe] = { throw 'PRIVATE_PROBE_DIAGNOSTIC' } }
            $nowMs = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
            $pairs = foreach ($age in @(250,190,130,70)) { @{at_ms=$nowMs-1000*$age;cpu=12;memory=40} }
            if ($stage -eq 'healthy' -or ($stage -eq 'recovery' -and $failedProbe -in @('cpu','memory'))) {
                @{pairs=$pairs} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $window
            }
            & $collector -OutputPath $input -WindowPath $window -CadenceClass all -ProbeOverrides $overrides -LockName ('DSG.CI.'+[guid]::NewGuid()) | Out-Null
            $collected = Get-Content -LiteralPath $input -Raw | ConvertFrom-Json
            if ($stage -eq 'failure' -and $collected.signals.$failedProbe.state -ne 'UNAVAILABLE') { throw 'Probe failure not injected' }
            try { & $script -InputPath $input -OutputPath $output | Out-Null }
            catch { $probeFailures += "$failedProbe/$stage $($_.Exception.Message)"; continue }
            $body = Get-Content -LiteralPath $output -Raw
            $result = $body | ConvertFrom-Json
            if ($result.host -ne 'CI-EAGLE-FIXTURE') { throw 'Synthetic host mismatch' }
            if ($result.source_correlation_id -ne $collected.correlation_id) { throw 'Previous output retained' }
            if ($body.Contains('PRIVATE_PROBE_DIAGNOSTIC')) { throw 'Private failure details exposed' }
            if ($stage -eq 'failure') {
                if ($result.summary.state -ne 'UNAVAILABLE' -or $null -ne $result.summary.score -or $result.summary.reason -ne 'REQUIRED_SIGNAL_NOT_CURRENT') { throw 'Failure scored' }
                if ($result.signals.$failedProbe.quality -ne 'UNKNOWN' -or $null -ne $result.signals.$failedProbe.data) { throw 'Failed signal retained data' }
                foreach ($other in @('cpu','memory','storage','uptime','time_sync')) {
                    if ($other -ne $failedProbe -and ($result.signals.$other.quality -ne 'CURRENT' -or $null -eq $result.signals.$other.data)) { throw 'Independent signal lost' }
                }
            } elseif ($stage -eq 'warming') {
                if ($result.summary.state -ne 'UNAVAILABLE' -or $null -ne $result.summary.score -or $result.summary.reason -ne 'WINDOW_NOT_COMPUTABLE') { throw 'Premature score after window reset' }
            } elseif ($result.summary.score -ne 100) { throw "Invalid $stage projection for $failedProbe" }
            try {
                $receipt = & $publisher @validate
                if ($receipt -notmatch 'VALIDATION RESULT: PASS' -or -not $receipt.Contains($collected.correlation_id)) { throw 'Wrong validation receipt' }
            } catch { $validationErrors += "$failedProbe/$stage $($_.Exception.Message)" }
            Write-Output "$failedProbe/$stage=$($result.summary.state)"
        }
    }
    if ($probeFailures.Count) { throw ($probeFailures -join ', ') }

    $now = [DateTimeOffset]::UtcNow
    foreach ($case in @('offset','future','expired','reversed','unspecified','invalidDate')) {
        $result.observed_at_utc = $now.AddMinutes(-1).ToString('o')
        $result.fresh_until_utc = $now.AddMinutes(2).ToString('o')
        switch ($case) {
            'offset' {
                $result.observed_at_utc = $now.AddMinutes(-1).ToOffset([timespan]::FromHours(-5)).ToString('o')
                $result.fresh_until_utc = $now.AddMinutes(2).ToOffset([timespan]::FromHours(-5)).ToString('o')
            }
            'future' { $result.observed_at_utc = $now.AddMinutes(1).ToString('o') }
            'expired' { $result.fresh_until_utc = $now.AddSeconds(-20).ToString('o') }
            'reversed' { $result.fresh_until_utc = $now.AddMinutes(-2).ToString('o') }
            'unspecified' { $result.observed_at_utc = $now.AddMinutes(-1).ToString('yyyy-MM-ddTHH:mm:ss') }
            'invalidDate' { $result.observed_at_utc = '2026-02-31T12:00:00Z' }
        }
        $result | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $output -Encoding UTF8
        $accepted = $false
        try {
            $receipt = & $publisher @validate
            $accepted = $receipt -match 'VALIDATION RESULT: PASS'
            if (-not $accepted) { throw 'Missing receipt' }
        } catch {
            $reason = switch ($case) {
                'future' { 'in the future' }
                'expired' { 'already stale' }
                'reversed' { 'precedes observed_at_utc' }
                default { 'Invalid EAGLE timestamp' }
            }
            if ($_.Exception.Message -notmatch $reason) { throw }
        }
        if ($accepted -ne ($case -eq 'offset')) { $validationErrors += "$case=$accepted" }
        Write-Output "$case=$accepted"
    }
    if ($validationErrors.Count) { throw ($validationErrors -join ', ') }

    $bad = Join-Path $root 'bad.json'
    $source.component = 'WRONG'
    $source | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $bad -Encoding UTF8
    $failed = $false
    try { & $script -InputPath $bad -OutputPath (Join-Path $root 'bad-out.json') | Out-Null } catch { $failed = $true }
    if (-not $failed) { throw 'Invalid source component was accepted.' }

    Write-Host 'PASS: G7-B EAGLE health portal projection contract.'
}
finally {
    $env:COMPUTERNAME = $originalComputerName
    Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue
}
