[CmdletBinding()]
param([ValidateSet('Inspect','Resume')][string]$Mode = 'Inspect')

$ErrorActionPreference = 'Stop'
if ([Environment]::MachineName -cne 'DSG-SHARED' -or $PSVersionTable.PSEdition -cne 'Desktop') {
    throw 'PJSR_PORTABLE_HOST'
}
$base = 'C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-ripresa-portatile-v478'
$python = 'C:\Program Files\DSG-MARS-PJSR-1719-Control\runtime\python\python.exe'
$runner = Join-Path $base 'portatile.py'

function Read-Pinned([string]$Path,[string]$Pin) {
    $file = Get-Item -LiteralPath $Path -Force
    if ($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        $file.Length -gt 1MB) { throw 'PJSR_PORTABLE_SOURCE' }
    $bytes = [IO.File]::ReadAllBytes($Path)
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $actual = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
    if ($actual -cne $Pin) { throw 'PJSR_PORTABLE_SOURCE_PIN' }
    [Text.UTF8Encoding]::new($false,$true).GetString($bytes)
}

function Require-Inspection($result) {
    if ($result.schema -cne 'BKL046_MARS_PROBE_RESUME_INSPECT_V1' -or
        $result.bootId -ne 23 -or $result.dispatch -cne $false -or $result.terminal -cne $false -or
        $result.intentSha256 -cne 'df05fe24426141f2cb759a66bf43bcfcace370c6ccb339575f0d75344eab9fda') {
        throw 'PJSR_PORTABLE_INSPECT_RESULT'
    }
}

$helper = Read-Pinned (Join-Path $base 'Verifica-Custodia.ps1') '7d83ce589dad461c11b63c64ab5861948d9354e585ef0a44fac974e11f4605e9'
. ([scriptblock]::Create($helper))
$manifest = Read-Pinned (Join-Path $base 'manifest.json') '5f0235badaeaa3b315b9b5221f02115aa0212a3b202cdd774666ce575f0833b8' | ConvertFrom-Json
if ($manifest.schema -cne 'BKL046_MARS_PROBE_ADMIN_LAYOUT_V1' -or $manifest.files.Count -ne 14 -or
    $manifest.host -cne 'DSG-SHARED' -or $manifest.serviceChanges -ne $false) { throw 'PJSR_PORTABLE_MANIFEST' }
$code = @"
from hashlib import sha256
from pathlib import Path
import sys
entry = Path(sys.argv.pop(1))
raw = entry.read_bytes()
if sha256(raw).hexdigest() != 'b7862256f5aff4c5bbbdd4ba7a228587db8f5b4bf372b3a3e66cc670937cb616':
    raise ValueError('PJSR_PORTABLE_ENTRY_PIN')
exec(compile(raw, str(entry), 'exec'), {'__name__': '__main__', '__file__': str(entry)})
"@
Invoke-MarsProductionCustody $manifest.files {
    $readback = Read-Pinned (Join-Path $base 'Verifica-Sonda-da-Archivio.ps1') 'cb16dd9d3f033bffa0b9db8b4876c1b61167af803f47f8d3670c5a689a52bd3c'
    $before = & ([scriptblock]::Create($readback)) -Mode Before -ArchiveRoot (Join-Path $base 'archivi') | ConvertFrom-Json
    if ($before.filesVerified -ne 800 -or $before.canonicalUnchanged -cne $true -or
        $before.serviceStopped -cne $true -or $before.started -cne $false) { throw 'PJSR_PORTABLE_READBACK_BEFORE' }
    $lease = [DsgMarsInput464]::OpenData($python)
    try {
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $digest = [BitConverter]::ToString($sha.ComputeHash($lease)).Replace('-','').ToLowerInvariant() }
        finally { $sha.Dispose() }
        if ($digest -cne 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') {
            throw 'PJSR_PORTABLE_PYTHON_PIN'
        }
        $inspected = & $python -I -S -B -c $code $runner Inspect
        if ($LASTEXITCODE -ne 0) { throw ('PJSR_PORTABLE_INSPECT_EXIT ' + $LASTEXITCODE) }
        Require-Inspection ($inspected | ConvertFrom-Json)
        if ($Mode -eq 'Inspect') {
            $inspected
            return
        }
        $answer = & $python -I -S -B -c $code $runner Resume
        if ($LASTEXITCODE -ne 0) { throw ('PJSR_PORTABLE_RESUME_EXIT ' + $LASTEXITCODE) }
        $terminal = $answer | ConvertFrom-Json
        if ($terminal.schema -cne 'BKL046_MARS_PROBE_OBSERVED_HANDOFF_V1' -or
            $terminal.terminalObserved -cne $true -or $terminal.canonicallyAdmitted -cne $false -or
            $terminal.pixInsightStarted -cne $false -or
            $terminal.probeTerminalSha256 -cnotmatch '^[a-f0-9]{64}$') {
            throw 'PJSR_PORTABLE_TERMINAL_RESULT'
        }
        $answer
    } finally { $lease.Dispose() }
}
