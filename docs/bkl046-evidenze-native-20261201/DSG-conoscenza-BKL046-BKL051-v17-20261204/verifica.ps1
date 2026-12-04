param([Parameter(Mandatory=$true)][string]$Report)

$ErrorActionPreference='Stop'
$h='U:\coordinatore-r4-bkl046'
$k='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$before='9eb29abf743480744e1bf4c257f35f7822319c71'
$after='f2e9c6a3594a93aa62fa5398eb6828b5b0237ac8'
$remote=gh api "repos/$repo/compare/$before...$after" | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $remote.status -cne 'ahead' -or
    $remote.ahead_by -ne 13 -or $remote.commits[-1].sha -cne $after) {
    throw 'Intervallo remoto difforme.'
}

$folders=@{
    '30dor-nuclei-emissione-appaiati-20261204'='BKL046-30Dor-nuclei-emissione-appaiati-20261204'
    'bkl046-mars-v12-qt-custodia-replica-20261204'='BKL046-MARS-v12-Qt-tentativo-durabile-20261204'
    'bkl046-ngc1850-copertura-spettrale-617-20261204'='BKL046-NGC1850-spettro-risorsa-CDS-v2-20261204'
    'cfa-m42-controllo-originali'='BKL046-M42-registro-flusso-fotometria-incrociata-20261204'
}
$aliases=@{
    'riscontro-api-xml.json'='riscontro.json'
    'protocollo-registro-flusso.json'='protocollo.json'
    'registro-flusso-incrociato.md'='README.md'
    'riscontro-registro-flusso.json'='riscontro-incrociato.json'
    'verifica-registro-flusso.py'='verifica.py'
}
function GitBlob([byte[]]$Bytes) {
    $header=[Text.Encoding]::ASCII.GetBytes("blob $($Bytes.Length)"+[char]0)
    [Convert]::ToHexString([Security.Cryptography.SHA1]::HashData([byte[]]($header+$Bytes))).ToLowerInvariant()
}

$objects=@(
    foreach ($entry in $remote.files) {
        if ($entry.status -cne 'added') {throw "GitHub riporta una modifica fuori perimetro: $($entry.filename)"}
        $parts=$entry.filename.Split('/')
        $leaf=$parts[-1]
        $parent=$parts[-2]
        $archiveVolume=$h
        if ($parent -like 'bkl051-*') { $archiveVolume=$k }
        $folder=if ($folders.ContainsKey($parent)) { $folders[$parent] } else { $parent }
        if ($aliases.ContainsKey($leaf)) { $leaf=$aliases[$leaf] }
        $local=Join-Path (Join-Path $archiveVolume $folder) $leaf
        $bytes=$null
        if (Test-Path -LiteralPath $local -PathType Leaf) { $bytes=[IO.File]::ReadAllBytes($local) }
        $origin='original_archive'
        if ($null -eq $bytes -or (GitBlob $bytes) -cne $entry.sha) {
            $destination=Join-Path (Join-Path $PSScriptRoot 'copia-da-github') $entry.filename
            $origin='verified_remote_copy'
            if (!(Test-Path -LiteralPath $destination -PathType Leaf)) {
                $content=gh api "repos/$repo/contents/$($entry.filename)?ref=$after" --jq .content
                if ($LASTEXITCODE -ne 0) {throw "Rilettura GitHub fallita: $($entry.filename)"}
                $bytes=[Convert]::FromBase64String($content -join '')
                if ((GitBlob $bytes) -cne $entry.sha) {throw "Git blob difforme: $($entry.filename)"}
                $null=New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination)
                $stream=[IO.File]::Open($destination,'CreateNew','Write','None')
                try { $stream.Write($bytes,0,$bytes.Length) } finally { $stream.Dispose() }
            }
            $bytes=[IO.File]::ReadAllBytes($destination)
        }
        $actual=GitBlob $bytes
        if ($actual -cne $entry.sha) { throw "Git blob difforme: $($entry.filename)" }
        [ordered]@{
            github=$entry.filename
            gitBlob=$actual
            sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
            bytes=$bytes.Length
            origin=$origin
            archive=if ($origin -eq 'verified_remote_copy' -or $archiveVolume -eq $h) {'H'} else {'K'}
        }
    }
)
$p=Join-Path $h 'BKL046-MARS-v12-fascicolo-transizione-amministrativa-20261204\MARS-v12-transizione-fascicolo-revisione.zip'
$archive=(Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant()
if ($archive -cne 'bd6faab1660b99d40ca7b21ab0d086f67227c4b72ca168acfc447160f3a98b53') {
    throw 'Archivio MARS difforme.'
}
$r4='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$active=(Get-FileHash -LiteralPath (Join-Path $r4 'active.json')).Hash.ToLowerInvariant()
$released=Test-Path -LiteralPath (Join-Path $r4 'fe07f35f-ab77-430a-87b7-a529f2187768-released.json')
if ($active -cne 'dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9' -or $released) {
    throw 'La prenotazione corrente è cambiata.'
}
$result=[ordered]@{
    schema='DSG_KNOWLEDGE_BKL046_BKL051_V17'
    previousKnowledgeCommit=$before
    evidenceEndCommit=$after
    reconciledCommits=$remote.commits.sha
    verifiedObjects=$objects
    marsTransitionReview=[ordered]@{
        archiveSha256=$archive
        productionSubjectSha256='b11dd36f2d582f1c4b68d01c6c6292f4cff3774774462ac3bac84b24be9b8532'
        reviewInputs=25
        reservationRetained=$true
        productionAuthorized=$false
    }
    scope='evidence increment, offline review material and independent archive'
    nativeExecutionsByThisAudit=0
    scientificClosuresClaimed=0
}
$b=[Text.Encoding]::UTF8.GetBytes(($result | ConvertTo-Json -Depth 14)+[Environment]::NewLine)
$f=[IO.File]::Open($Report,'CreateNew','Write','None')
try { $f.Write($b,0,$b.Length) } finally { $f.Dispose() }
"File verified: $($objects.Count)"
