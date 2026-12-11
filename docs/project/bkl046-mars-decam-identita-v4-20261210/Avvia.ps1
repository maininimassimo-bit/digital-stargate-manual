$ErrorActionPreference = 'Stop'
$id = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($id)
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or
    [Diagnostics.Process]::GetCurrentProcess().SessionId -le 0 -or
    $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'DECAM_IDENTITY_INTERACTIVE_REQUIRED'
}
$package = $PSScriptRoot
$source = Join-Path $package 'Installa.ps1'
$pinnedHash = '7055187CB92CA572F1BA5D829105EA75E89DB6AB22590E27A5FB4C2CC2819399'
if ((Get-FileHash -LiteralPath $source).Hash -ine $pinnedHash) { throw 'DECAM_IDENTITY_INSTALLER_PIN' }
$base = Join-Path $env:ProgramData 'DSG-DECam-V4'
$report = Join-Path $base 'commissioning.json'
$sid = $id.User.Value
if (!(Test-Path -LiteralPath $base)) {
    $quotedPackage = "'" + $package.Replace("'", "''") + "'"
    $quotedSource = "'" + $source.Replace("'", "''") + "'"
    $template = @'
$ErrorActionPreference = 'Stop'
$bytes = [IO.File]::ReadAllBytes(@@SOURCE@@)
$sha = [Security.Cryptography.SHA256]::Create()
try { $observed = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-', '') }
finally { $sha.Dispose() }
if ($observed -ine '@@PIN@@') { throw 'DECAM_IDENTITY_INSTALLER_PIN' }
& ([ScriptBlock]::Create([Text.Encoding]::UTF8.GetString($bytes))) -ObserverSid '@@SID@@' -PackageRoot @@PACKAGE@@
'@
    $command = $template.Replace('@@SOURCE@@',$quotedSource).Replace('@@PIN@@',$pinnedHash).
        Replace('@@SID@@',$sid).Replace('@@PACKAGE@@',$quotedPackage)
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
    $launch = @{
        FilePath=(Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe')
        ArgumentList=@('-NoProfile','-NonInteractive','-EncodedCommand',$encoded)
        PassThru=$true
        WindowStyle='Hidden'
        Verb='RunAs'
    }
    $administrator = Start-Process @launch
    try {
        if (!$administrator.WaitForExit(65000)) {
            throw "In attesa del riscontro $report"
        }
    } finally { $administrator.Dispose() }
}
$result = Get-Content -LiteralPath $report -Raw | ConvertFrom-Json
if (!$result.readyForObserver) { throw $result.failure }
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
$node = 'C:\Program Files\DSG-MARS-v12-Signer\node.exe'
$worker = Join-Path $base 'code\commissiona.py'
foreach ($entry in @(
    @($python,'C42D93504AF87179011BDF7CBD81A1FD1E834CE8DF36E49E34F12148E32C368D'),
    @($node,'B29E0C4F4F9EBCD1AABC5824A0AC8993B407733C3531D6F486BCC0F39051C484'),
    @($worker,'2C7D80316838ACF0530A3E34A7C47425FDF023EFCF6951B8D43FE9289A454F01'),
    @((Join-Path $base 'code\chiave-ruolo.cjs'),'67177916A3B3953BE73700129167764D298E37ADF4DD9FEA3BA5198A9F8FCC56')
)) {
    if ((Get-FileHash -LiteralPath $entry[0]).Hash -ine $entry[1]) { throw 'DECAM_IDENTITY_RUNTIME_PIN' }
}
& $python -I -S -B $worker observer $sid
if ($LASTEXITCODE) { throw 'DECAM_IDENTITY_OBSERVER_COMMISSION' }
foreach ($role in 'arb','rq','deployment','operator') {
    $file = Join-Path $base ('vault\'+$role+'\key.dpapi.json')
    try {
        $stream = [IO.File]::Open($file,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
        $stream.Dispose()
        throw 'DECAM_IDENTITY_VAULT_READABLE_AS_OBSERVER'
    } catch [UnauthorizedAccessException] {}
}
& $node (Join-Path $package 'verifica.cjs') $base
if ($LASTEXITCODE) { throw 'DECAM_IDENTITY_PUBLIC_RECORDS' }
