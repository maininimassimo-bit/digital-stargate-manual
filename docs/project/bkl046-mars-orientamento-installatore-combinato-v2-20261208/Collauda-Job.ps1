param([string]$Root)
$ErrorActionPreference='Stop'
Add-Type -TypeDefinition ([IO.File]::ReadAllText((Join-Path $Root 'QtFixtureJob.cs')))
$info=[Diagnostics.ProcessStartInfo]::new()
$info.FileName='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$info.Arguments='-NoProfile -NonInteractive -Command "Start-Sleep -Seconds 30"'
$info.UseShellExecute=$false
$info.CreateNoWindow=$true
$p=[Diagnostics.Process]::Start($info)
$job=[DsgQtFixtureJob]::new()
try{
    $job.Add($p.Handle)
    if($job.Active() -ne 1){throw 'Il processo non appartiene al job'}
    $job.Dispose()
    if(!$p.WaitForExit(5000)){throw 'Kill-on-close non osservato'}
    [ordered]@{contained=$true;killOnClose=$true;exactChildExit=$p.ExitCode;scmChanged=$false} | ConvertTo-Json
}finally{
    $job.Dispose()
    if(!$p.HasExited){$p.Kill();$p.WaitForExit()}
    $p.Dispose()
}
