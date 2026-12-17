param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{64}$')][string]$BundleSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{64}$')][string]$ArbSha256,
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-f0-9]{64}$')][string]$RqSha256
)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$env:PSModulePath=Join-Path $PSHOME 'Modules'
$identity=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if ($env:COMPUTERNAME -cne 'DSG-SHARED' -or $PSVersionTable.PSEdition -cne 'Desktop' -or
    !$identity.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'MARS_DEPLOY_ENTRY_ADMIN' }
$base='C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-deployment-ingresso-v503'
$entry=Join-Path $base 'ingresso.py'
$python='C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
$runtime=[IO.File]::Open($python,'Open','Read','Read')
try {
    $sha=[Security.Cryptography.SHA256]::Create()
    try { $h=[BitConverter]::ToString($sha.ComputeHash($runtime)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
    if ($h -cne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') { throw 'MARS_DEPLOY_ENTRY_PYTHON' }
    $loader=@"
from hashlib import sha256
from pathlib import Path
import sys
entry=Path(sys.argv.pop(1))
raw=entry.read_bytes()
if sha256(raw).hexdigest() != '5256c0127f3ef1fae46705ce27f75fe08d638bbdafcbba070f573bd5a3b3a9c3':
    raise ValueError('MARS_DEPLOY_ENTRY_SOURCE_PIN')
exec(compile(raw, str(entry), 'exec'), {'__name__': '__main__', '__file__': str(entry)})
"@
    & $python -I -S -B -c $loader $entry $BundleSha256 $ArbSha256 $RqSha256
    if ($LASTEXITCODE -ne 0) {throw ('MARS_DEPLOY_ENTRY_EXIT '+$LASTEXITCODE)}
} finally { $runtime.Dispose() }