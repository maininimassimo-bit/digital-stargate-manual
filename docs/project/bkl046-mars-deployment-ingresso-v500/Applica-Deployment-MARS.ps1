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
$base='C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-deployment-ingresso-v500'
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
if sha256(raw).hexdigest() != '60eacf22a857e3893af2c5fe7139185a3842618a6660a28efb03571a9119bfa6':
    raise ValueError('MARS_DEPLOY_ENTRY_SOURCE_PIN')
exec(compile(raw, str(entry), 'exec'), {'__name__': '__main__', '__file__': str(entry)})
"@
    & $python -I -S -B -c $loader $entry $BundleSha256 $ArbSha256 $RqSha256
    if ($LASTEXITCODE -ne 0) {throw ('MARS_DEPLOY_ENTRY_EXIT '+$LASTEXITCODE)}
} finally { $runtime.Dispose() }