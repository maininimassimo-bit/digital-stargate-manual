$ErrorActionPreference = 'Stop'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
$session = [Diagnostics.Process]::GetCurrentProcess().SessionId
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or $session -le 0 -or
    $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Avviare dalla sessione interattiva ordinaria di DSG-Shared.'
}
$package = $PSScriptRoot
$source = Join-Path $package 'Qualifica.ps1'
$pinnedHash = '8054E3EB633B6E45584EE3F91EB73CB9DD70F23781851309FC6F196C31AB7FF0'
if ((Get-FileHash -LiteralPath $source).Hash -ine $pinnedHash) {
    throw 'DECAM_SCM_QUAL_ADMIN_SOURCE_PIN'
}
$python = 'C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
if ((Get-FileHash -LiteralPath $python).Hash -ine 'C42D93504AF87179011BDF7CBD81A1FD1E834CE8DF36E49E34F12148E32C368D') {
    throw 'DECAM_SCM_QUAL_RUNTIME_PIN'
}
$nonce = [guid]::NewGuid().ToString('N')
$sid = $identity.User.Value
$root = Join-Path $env:ProgramData ('DSG-DECam-Material-SCM-Qualification-' + $nonce)
$quotedPackage = "'" + $package.Replace("'", "''") + "'"
$quotedSource = "'" + $source.Replace("'", "''") + "'"
$template = @'
$ErrorActionPreference = 'Stop'
$bytes = [IO.File]::ReadAllBytes(@@SOURCE@@)
$sha = [Security.Cryptography.SHA256]::Create()
try { $observed = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-', '') }
finally { $sha.Dispose() }
if ($observed -ine '@@PIN@@') { throw 'DECAM_SCM_QUAL_ADMIN_SOURCE_PIN' }
try {
    & ([ScriptBlock]::Create([Text.Encoding]::UTF8.GetString($bytes))) -Nonce '@@NONCE@@' -ObserverSid '@@SID@@' -PackageRoot @@PACKAGE@@
} catch {
    $diagnosticRoot = Join-Path $env:ProgramData 'DSG-DECam-Material-SCM-Qualification-@@NONCE@@'
    if (Test-Path -LiteralPath $diagnosticRoot -PathType Container) {
        $seen = Get-Item -LiteralPath $diagnosticRoot
        if ($seen.FullName -ieq $diagnosticRoot -and !($seen.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            $diagnostic = [ordered]@{message=$_.Exception.Message; detail=$_.ToString(); stack=$_.ScriptStackTrace}
            [IO.File]::WriteAllText((Join-Path $diagnosticRoot 'diagnostica-avvio.json'),($diagnostic|ConvertTo-Json))
        }
    }
    exit 1
}
'@
$admin = $template.Replace('@@SOURCE@@',$quotedSource).Replace('@@PIN@@',$pinnedHash).
    Replace('@@NONCE@@',$nonce).Replace('@@SID@@',$sid).Replace('@@PACKAGE@@',$quotedPackage)
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($admin))
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$launch = @{
    FilePath=$powershell
    ArgumentList=@('-NoProfile','-NonInteractive','-EncodedCommand',$encoded)
    Verb='RunAs'
    WindowStyle='Hidden'
    PassThru=$true
}
$worker = Start-Process @launch
$report = Join-Path $root 'riscontro.json'
$ready = Join-Path $root 'service\identity.json'
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(35)
    while (!(Test-Path -LiteralPath $ready) -and !(Test-Path -LiteralPath $report) -and
           !$worker.HasExited -and [DateTime]::UtcNow -lt $deadline) {
        Start-Sleep -Milliseconds 150
    }
    if (Test-Path -LiteralPath $ready) {
        $probe = Join-Path $root 'testimone.py'
        if ((Get-FileHash -LiteralPath $probe).Hash -ine '157D9B17D281B4CDE1FDE9B9EB6B8BF593B1A3E8BA0F2C64B4617FE413763282') {
            throw 'DECAM_SCM_QUAL_OBSERVER_SOURCE_PIN'
        }
        & $python -I -S -B $probe observer $nonce $sid
        if ($LASTEXITCODE -ne 0) { throw "Osservatore di prova uscito con codice $LASTEXITCODE" }
    }
    if (!$worker.WaitForExit(65000)) { throw "Attendere il riscontro del servizio temporaneo in $root" }
    $diagnostica = Join-Path $root 'diagnostica-avvio.json'
    if (!(Test-Path -LiteralPath $report)) {
        if (Test-Path -LiteralPath $diagnostica) {throw (Get-Content -LiteralPath $diagnostica -Raw)}
        throw "Riscontro amministrativo assente in $root"
    }
    $result = Get-Content -LiteralPath $report -Raw | ConvertFrom-Json
    $result | ConvertTo-Json -Depth 6
    if (!$result.verified) { throw "Qualifica non riuscita. Riscontro in $report" }
} finally {
    $worker.Dispose()
}
