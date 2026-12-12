$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$env:PSModulePath=Join-Path $PSHOME 'Modules'
$base='C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-ispezione-boot24-v482'
$python='C:\Program Files\DSG-MARS-PJSR-1719-Control\runtime\python\python.exe'
$p=Join-Path $base 'ispeziona.py'
$identity=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if ($env:COMPUTERNAME -cne 'DSG-SHARED' -or $PSVersionTable.PSEdition -cne 'Desktop' -or
    !$identity.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'PJSR_POSTBOOT_ADMIN' }
$runtime=[IO.File]::Open($python,'Open','Read','Read')
try {
    $sha=[Security.Cryptography.SHA256]::Create()
    try { $h=[BitConverter]::ToString($sha.ComputeHash($runtime)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
    if ($h -cne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') { throw 'PJSR_POSTBOOT_PYTHON' }
    $loader=@"
from hashlib import sha256
from pathlib import Path
import sys
entry=Path(sys.argv[1])
raw=entry.read_bytes()
if sha256(raw).hexdigest() != 'ea35a29da4078163521cfb78b810b7a3c69e8295a84709f0f8fb8d39444cb54d':
    raise ValueError('PJSR_POSTBOOT_INSPECTOR_PIN')
exec(compile(raw, str(entry), 'exec'), {'__name__': '__main__', '__file__': str(entry)})
"@
    $result=& $python -I -S -B -c $loader $p
    if ($LASTEXITCODE -ne 0) { throw ('PJSR_POSTBOOT_EXIT ' + $LASTEXITCODE) }
    $value=$result | ConvertFrom-Json
    if ($value.schema -cne 'BKL046_MARS_POSTBOOT_INSPECTION_ONLY_V1' -or $value.bootId -ne 24 -or
        $value.dispatchAuthorized -cne $false -or $value.previousBootWithoutStartProven -cne $false -or
        $value.serviceStarted -cne $false -or $value.pixInsightStarted -cne $false) {
        throw 'PJSR_POSTBOOT_INSPECTOR_RESULT'
    }
    $result
} finally { $runtime.Dispose() }
