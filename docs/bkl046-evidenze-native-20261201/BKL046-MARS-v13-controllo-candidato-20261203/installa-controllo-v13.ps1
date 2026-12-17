[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Source,
    [Parameter(Mandatory)][string]$ManifestSha256,
    [ValidateSet('Inspect','InspectFixture','Install')][string]$Mode = 'Inspect'
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$base = 'O:\BKL046-MARS-custodia-v13'
$sourceFull = [IO.Path]::GetFullPath($Source).TrimEnd('\')
if ([Environment]::MachineName -ine 'DSG-SHARED' -or
    ($Mode -eq 'InspectFixture' -and ([IO.Path]::GetDirectoryName($sourceFull) -cne ([IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')) -or
     [IO.Path]::GetFileName($sourceFull) -cnotmatch '^dsg-mars-v13-control-fixture-[a-f0-9]{32}$')) -or
    ($Mode -ne 'InspectFixture' -and $sourceFull -cnotmatch '^O:\\BKL046-MARS-custodia-v13\\iscrizione-v13-[a-f0-9]{32}$') -or
    $ManifestSha256 -cnotmatch '^[a-f0-9]{64}$') {
    throw 'MARS_CONTROL_SCOPE'
}
$install = 'C:\Program Files\DSG-MARS-UI-v13'
$target = 'C:\Program Files\DSG-MARS-UI-control-v13'
$fixture = $Mode -eq 'InspectFixture'
if ($fixture) { $install = 'U:\coordinatore-r4-bkl046\BKL046-MARS-v13-staging-console-20261203\staging' }
$planRoot = Join-Path $install 'BKL046-MARS-roundtrip-qualifica-runtime-v10'
function Read-Regular([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        $item.Length -lt 1 -or $item.Length -gt 8MB) {
        throw 'MARS_CONTROL_FILE_TYPE'
    }
    return ,([IO.File]::ReadAllBytes($item.FullName))
}
function Get-Sha([byte[]]$Raw) {
    $s = [Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($s.ComputeHash($Raw)).Replace('-','').ToLowerInvariant() }
    finally { $s.Dispose() }
}
$rawIndex = Read-Regular (Join-Path $sourceFull 'publication.json')
if ((Get-Sha $rawIndex) -cne $ManifestSha256) { throw 'MARS_CONTROL_PUBLICATION_PIN' }
$index = [Text.Encoding]::UTF8.GetString($rawIndex) | ConvertFrom-Json
$names = @('trust.json','subject.json','arb.json','rq.json','deployment.json','operator.json',
    'launcher-manifest.json','python-deployment.json','runtime-manifest.json','production-anchor.json')
if ($index.schema -cne 'BKL046_MARS_PROTECTED_ACTIVATION_V1' -or $index.sequence -notin 1,2 -or
    @($index.files.PSObject.Properties.Name).Count -ne $names.Count) {
    throw 'MARS_CONTROL_PUBLICATION_SCHEMA'
}
$content = @{}
foreach ($name in $names) {
    $pin = $index.files.PSObject.Properties[$name].Value
    $raw = Read-Regular (Join-Path $sourceFull $name)
    if ($pin -cnotmatch '^[a-f0-9]{64}$' -or (Get-Sha $raw) -cne $pin) { throw ('MARS_CONTROL_PIN ' + $name) }
    $content[$name] = $raw
}
$runPath = Join-Path $planRoot ('piani\avvio-' + $index.sequence)
foreach ($name in 'launcher-manifest.json','python-deployment.json') {
    if ((Get-Sha (Read-Regular (Join-Path $runPath $name))) -cne (Get-Sha $content[$name])) {
        throw ('MARS_CONTROL_INSTALLED_PIN ' + $name)
    }
}
$frozen = Read-Regular (Join-Path $runPath 'subject.json')
$canonical = $content['subject.json']
$subjectPins = @{
    1 = 'fdc51777afe07ae9827acdd8e09d79b396b6779b6f22772460ac5ed375b0e281'
    2 = '8b57fe4e837fee4705fc2e97abb63d07521fd52aa5746466ccc07ebe47c2325f'
}
if ($frozen.Length -ne ($canonical.Length + 1) -or $frozen[$frozen.Length - 1] -ne 10 -or
    (Get-Sha ([byte[]]$frozen[0..($frozen.Length - 2)])) -cne $subjectPins[[int]$index.sequence] -or
    (Get-Sha $canonical) -cne $subjectPins[[int]$index.sequence]) {
    throw 'MARS_CONTROL_CANONICAL_SUBJECT_PIN'
}
if ((Get-Sha (Read-Regular (Join-Path $planRoot 'rilettura-2\manifest-runtime.json'))) -cne
    (Get-Sha $content['runtime-manifest.json'])) { throw 'MARS_CONTROL_RUNTIME_PIN' }
$anchor = [Text.Encoding]::UTF8.GetString($content['production-anchor.json']) | ConvertFrom-Json
$deployment = ([Text.Encoding]::UTF8.GetString($content['deployment.json']) | ConvertFrom-Json).body
$operator = ([Text.Encoding]::UTF8.GetString($content['operator.json']) | ConvertFrom-Json).body
if ($anchor.schema -cne 'MARS_FORMAT_UI_QUALIFICATION_ANCHOR_V1' -or
    $anchor.subjectSha256 -cne (Get-Sha $content['subject.json']) -or
    $anchor.manifestSha256 -cne (Get-Sha $content['launcher-manifest.json']) -or
    $anchor.trustSha256 -cne (Get-Sha $content['trust.json']) -or
    $operator.enrollmentSha256 -cne (Get-Sha $content['deployment.json']) -or
    $anchor.sessionNonce -cne $deployment.sessionNonce -or $anchor.sessionNonce -cne $operator.sessionNonce -or
    $operator.expiresAtMs -le [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()) { throw 'MARS_CONTROL_CONTEXT' }
$id = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
$admin = $id.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($Mode -in 'Inspect','InspectFixture') {
    [pscustomobject]@{ checked = $names.Count; sequence = $index.sequence; administrativeToken = $admin;
        targetExists = Test-Path -LiteralPath $target; installed = $false; fixture = $fixture } | ConvertTo-Json -Compress
    return
}
$canonical = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$state = (Get-Item -LiteralPath (Join-Path $canonical 'state') -ErrorAction Stop).FullName
$lock = [IO.File]::Open((Join-Path $state 'host.lock'),'Open','ReadWrite','None')
try {
    if ((Get-Sha (Read-Regular (Join-Path $canonical 'CURRENT.json'))) -cne 'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd' -or
        (Test-Path -LiteralPath (Join-Path $state 'active.json')) -or (Get-Process PixInsight -ErrorAction SilentlyContinue)) {
        throw 'MARS_CONTROL_R4_NOT_READY'
    }
if (!$admin -or $PSVersionTable.PSEdition -ne 'Desktop') { throw 'MARS_CONTROL_ADMIN_TOKEN_REQUIRED' }
if (Test-Path -LiteralPath $target) { throw 'MARS_CONTROL_TARGET_EXISTS' }
$dirDacl = [Security.AccessControl.DirectorySecurity]::new()
$dirDacl.SetSecurityDescriptorSddlForm('O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)(A;OICI;0x1200a9;;;BU)')
$fileDacl = [Security.AccessControl.FileSecurity]::new()
$fileDacl.SetSecurityDescriptorSddlForm('O:BAG:BAD:P(A;;FA;;;BA)(A;;FA;;;SY)(A;;0x1200a9;;;BU)')
$work = Join-Path 'C:\Program Files' ('DSG-MARS-UI-control-v13-stage-' + [guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $work) { throw 'MARS_CONTROL_UNEXPECTED_DIRECTORY' }
$null = [IO.Directory]::CreateDirectory($work,$dirDacl)
foreach ($name in $names) {
    $path = Join-Path $work $name
    $handle = [IO.FileStream]::new($path,[IO.FileMode]::CreateNew,
        [Security.AccessControl.FileSystemRights]::Write,[IO.FileShare]::None,4096,
        [IO.FileOptions]::WriteThrough,$fileDacl)
    try { $handle.Write($content[$name],0,$content[$name].Length); $handle.Flush($true) }
    finally { $handle.Dispose() }
    if ((Get-Sha (Read-Regular $path)) -cne (Get-Sha $content[$name])) { throw 'MARS_CONTROL_WRITE_READBACK' }
}
[IO.Directory]::Move($work,$target)
[pscustomobject]@{ installed = $true; files = $names.Count; sequence = $index.sequence;
    publicationSha256 = $ManifestSha256; anchorSha256 = (Get-Sha $content['production-anchor.json']) } | ConvertTo-Json -Compress

} finally { $lock.Dispose() }
