[CmdletBinding()]
param(
    [ValidateSet('Inspect','Before','After','Fixture')][string]$Mode = 'Inspect',
    [string]$EarliestUtc,
    [string]$ArchiveRoot = 'U:\coordinatore-r4-bkl046'
)

$ErrorActionPreference = 'Stop'
if ([Environment]::MachineName -cne 'DSG-SHARED' -or $PSVersionTable.PSEdition -cne 'Desktop') {
    throw 'PJSR_ARCHIVE_READBACK_HOST'
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$fixed = @(
    'U:\coordinatore-r4-bkl046'
    'C:\Users\DSGSetup\Documents\ChatGPT\ADR\BKL046-MARS-ripresa-portatile-v478\archivi'
)
if ($ArchiveRoot -cnotin $fixed) { throw 'PJSR_ARCHIVE_READBACK_ROOT' }
$verifierPin = '3ae99592fce7b6b947cba5fa0c888389f2ed40ca0d4b2f40e082cb52d9721949'
$manifestPin = 'd5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146'

function Read-PinnedZipLeaf([string]$Path, [string]$Name, [string]$Pin, [int]$MaxBytes) {
    $package = [IO.Compression.ZipFile]::OpenRead($Path)
    try {
        $matches = @($package.Entries | Where-Object FullName -CEQ $Name)
        if ($matches.Count -ne 1 -or $matches[0].Length -le 0 -or $matches[0].Length -gt $MaxBytes) {
            throw 'PJSR_ARCHIVE_READBACK_MEMBER'
        }
        $entry = $matches[0].Open()
        $buffer = [IO.MemoryStream]::new()
        try {
            $chunk = [byte[]]::new(8192)
            while (($read = $entry.Read($chunk,0,$chunk.Length)) -gt 0) {
                if ($buffer.Length + $read -gt $MaxBytes) { throw 'PJSR_ARCHIVE_READBACK_MEMBER' }
                $buffer.Write($chunk,0,$read)
            }
            if ($buffer.Length -ne $matches[0].Length) { throw 'PJSR_ARCHIVE_READBACK_MEMBER' }
            $bytes = $buffer.ToArray()
        } finally {
            $buffer.Dispose()
            $entry.Dispose()
        }
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $actual = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() }
        finally { $sha.Dispose() }
        if ($actual -cne $Pin) { throw 'PJSR_ARCHIVE_READBACK_PIN' }
        [Text.UTF8Encoding]::new($false,$true).GetString($bytes)
    } finally { $package.Dispose() }
}

function New-ArchiveReadback([string]$Source, [string]$Manifest) {
    $assignment = '(?m)^\$source=''O:\\BKL046-MARS-PJSR-commissioning-v375''\r?$'
    $original = '(?m)^\$manifest=Require-Leaf \(Join-Path \$source ''commissioning-manifest\.json''\)\r?\nif\(\(Get-FileHash -LiteralPath \$manifest\.FullName\)\.Hash -ine \$manifestPin\)\{throw ''PJSR_VERIFY_MANIFEST_PIN''\}\r?\n\$spec=Get-Content -LiteralPath \$manifest\.FullName -Raw \| ConvertFrom-Json\r?$'
    foreach ($pattern in $assignment,$original) {
        if ([regex]::Matches($Source,$pattern).Count -ne 1) { throw 'PJSR_ARCHIVE_READBACK_STRUCTURE' }
    }
    # The verifier still checks the canonical files and installed service. The only substitution is the archival manifest source.
    $literal = [Convert]::ToBase64String([Text.UTF8Encoding]::new($false,$true).GetBytes($Manifest))
    $sourceBlock = @(
        '$manifestBytes = [Convert]::FromBase64String(''MANIFEST_BASE64'')'
        '$manifestHasher = [Security.Cryptography.SHA256]::Create()'
        'try { $received = [BitConverter]::ToString($manifestHasher.ComputeHash($manifestBytes)).Replace(''-'','''').ToLowerInvariant() }'
        'finally { $manifestHasher.Dispose() }'
        'if ($received -cne $manifestPin) { throw ''PJSR_VERIFY_MANIFEST_PIN'' }'
        '$spec = [Text.UTF8Encoding]::new($false,$true).GetString($manifestBytes) | ConvertFrom-Json'
    ) -join "`n"
    $replace = [Text.RegularExpressions.MatchEvaluator]{param($ignored) $sourceBlock.Replace('MANIFEST_BASE64',$literal)}
    $edited = [regex]::Replace($Source,$assignment,'')
    $edited = [regex]::Replace($edited,$original,$replace)
    [scriptblock]::Create($edited)
}

$verifier = Read-PinnedZipLeaf (Join-Path $archiveRoot 'BKL046-MARS-PJSR-SCM-riscontro-v390.zip') 'verifica-sonda.ps1' $verifierPin 65536
$manifest = Read-PinnedZipLeaf (Join-Path $archiveRoot 'BKL046-MARS-PJSR-commissioning-v375.zip') 'commissioning-manifest.json' $manifestPin 200000
$readback = New-ArchiveReadback $verifier $manifest
& $readback -Mode $Mode -EarliestUtc $EarliestUtc
