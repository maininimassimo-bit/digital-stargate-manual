#Requires -Version 7.0
param([Parameter(Mandatory=$true)][string] $OutFile)

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') { throw 'Eseguire su DSG-Shared.' }
$work = Split-Path -Parent $PSScriptRoot
$sourceRoot = 'U:\coordinatore-r4-bkl046'
$destRoot = '\\172.30.246.1\DSG-K-Work$\BKL046-archivi-scientifici'
$groups = [ordered]@{
    'BKL046-Orion-F660N-Controllo-CCD-20261209' = @('97C918DA3C8D4524344F621C4344DD46F0B1C40360677BFA552EFCBCE303F607', 8)
    'BKL046-Orion-F660N-Terza-Visita-20261209' = @('A96DAA9F4140621A99441A3F68818AE936BA27E9E04C4A2921667ECC3B73A57E', 4)
}

function Assert-PlainDirectory([string] $Path) {
    $item = Get-Item -LiteralPath $Path
    if (!$item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw ('Directory inattesa: ' + $Path)
    }
}

function Copy-Checked($From, $To, $Pin, $Length) {
    $input = [IO.File]::Open($From, 'Open', 'Read', 'Read')
    try {
        if ($input.Length -ne $Length -or (Get-FileHash -InputStream $input).Hash -ine $Pin) {
            throw ('Origine difforme: ' + $From)
        }
        if (![IO.File]::Exists($To)) {
            $input.Position = 0
            $output = [IO.File]::Open($To, 'CreateNew', 'Write', 'None')
            try {
                $input.CopyTo($output, 1048576)
                $output.Flush($true)
            } finally {
                $output.Dispose()
            }
        }
    } finally {
        $input.Dispose()
    }
    $file = Get-Item -LiteralPath $To
    if (($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $file.Length -ne $Length -or
        (Get-FileHash -LiteralPath $To).Hash -ine $Pin) {
        throw ('Copia difforme: ' + $To)
    }
}

Assert-PlainDirectory '\\172.30.246.1\DSG-K-Work$\'
Assert-PlainDirectory $sourceRoot
$manifests = @{}
foreach ($group in $groups.GetEnumerator()) {
    $manifestPath = Join-Path (Join-Path $work $group.Key) 'acquisizione.json'
    if ((Get-FileHash -LiteralPath $manifestPath).Hash -ine $group.Value[0]) { throw 'Manifesto difforme.' }
    $rows = @(Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json)
    if ($rows.Count -ne $group.Value[1] -or @($rows.file | Sort-Object -Unique).Count -ne $rows.Count -or
        @($rows | Where-Object { $_.file -cnotmatch '^jcaz(?:02|04|06)[a-z0-9]{3}_flc\.fits$' -or
                                 $_.sha256 -cnotmatch '^[0-9a-f]{64}$' -or $_.bytes -ne 168451200 }).Count) {
        throw 'Elenco FITS differente da quello fissato.'
    }
    $manifests[$group.Key] = $rows
}
if (!(Test-Path -LiteralPath $destRoot)) { $null = New-Item -ItemType Directory -Path $destRoot }
Assert-PlainDirectory $destRoot

$receipt = foreach ($group in $groups.GetEnumerator()) {
    $folder = $group.Key + '-FLC'
    $fromDir = Join-Path $sourceRoot $folder
    Assert-PlainDirectory $fromDir
    $toDir = Join-Path $destRoot $folder
    if (!(Test-Path -LiteralPath $toDir)) { $null = New-Item -ItemType Directory -Path $toDir }
    Assert-PlainDirectory $toDir
    foreach ($row in $manifests[$group.Key]) {
        Copy-Checked (Join-Path $fromDir $row.file) (Join-Path $toDir $row.file) $row.sha256 $row.bytes
        Write-Host ('Riletto su H e K: ' + $row.file)
    }
    $roster = @(Get-ChildItem -LiteralPath $toDir -Force)
    if ($roster.Count -ne $manifests[$group.Key].Count -or
        @($roster | Where-Object { $_.PSIsContainer -or $_.Name -cnotin $manifests[$group.Key].file }).Count) {
        throw ('Elenco di destinazione imprevisto: ' + $folder)
    }
    [ordered]@{
        folder = $folder
        manifestSha256 = $group.Value[0]
        fitsVerified = $manifests[$group.Key].Count
        bytesVerified = ($manifests[$group.Key] | Measure-Object -Property bytes -Sum).Sum
    }
}
$result = [ordered]@{host = $env:COMPUTERNAME; physicalKWorkSubdirectory = 'BKL046-archivi-scientifici';
    copiesReadBack = 2; inputs = @($receipt); scientificClosure = $false; nativeExecutions = 0}
$stream = [IO.File]::Open($OutFile, 'CreateNew', 'Write', 'None')
try {
    $data = [Text.UTF8Encoding]::new($false).GetBytes(($result | ConvertTo-Json -Depth 6) + [char]10)
    $stream.Write($data, 0, $data.Length)
} finally {
    $stream.Dispose()
}
