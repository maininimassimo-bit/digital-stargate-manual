param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='8806ddc517183e3dc0465a59124db689ec222038'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v36-20261205','docs/dsg-conoscenza-bkl046-bkl051-v36-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v10-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v10-20261205','matrice.json')
   ,@('H','BKL046-M42-GaiaDR4-residuo-massimo-20261205','docs/bkl046-m42-gaiadr4-residuo-massimo-20261205','riscontro.json')
   ,@('H','BKL046-M42-45Ori-riferimento-brillante-20261205','docs/bkl046-m42-45ori-riferimento-brillante-20261205','sintetica-a.json')
   ,@('H','BKL046-30Dor-A826-OH-sensibilita-IFU-20261205','docs/bkl046-30dor-a826-oh-sensibilita-ifu-20261205','riscontro.json')
   ,@('K','BKL051-F06-catena-acquisizione-288-20261205','docs/bkl051-f06-catena-acquisizione-288-20261205','riscontro.json')
   ,@('K','BKL051-F06-trigger-out-288-20261205','docs/bkl051-f06-trigger-out-288-20261205','riscontro.json')
)
$rows=@(foreach($i in $items){
    $volume,$folder,$pub,$file=$i
    $base=if($volume -eq 'H'){$H}else{$K}
    $bytes=[IO.File]::ReadAllBytes((Join-Path (Join-Path $base $folder) $file))
    $route='repos/{0}/contents/{1}/{2}?ref={3}' -f $repo,$pub,$file,$tip
    $remote=gh api $route | ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or $remote.encoding -cne 'base64' -or
       ($remote.content -replace '\s','') -cne [Convert]::ToBase64String($bytes)){
        throw "Confronto remoto fallito: $pub/$file"
    }
    [ordered]@{storage=$volume;artifact="$pub/$file";gitBlob=$remote.sha
      sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()}
})
$matrix=Get-Content -LiteralPath "$H\BKL046-matrice-chiusura-riscontri-v10-20261205\matrice.json" -Raw | ConvertFrom-Json
if($rows[0].sha256 -cne '9c1bdc66fdd0e067aec735a1b5ad8deb8248a2a1b7f6d59f5c79638564d838fb' -or
   $rows[1].sha256 -cne '3bae7ed7352ca18535ca20ef0b75bf8e8dbbb4d04352c483cf1b0f8fa0cfe4be' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V37'
  inputHeadCommit=$tip
  evidence=$rows
  openFamilies=$matrix.families.Count
  openAxes=$matrix.openAxes.Count
  openOwnerCriteria=$matrix.openOwnerCriteria.Count
  establishedScientificClosuresByTheseRecords=0
}
$data=($result|ConvertTo-Json -Depth 7)+[Environment]::NewLine
$stream=[IO.File]::Open($Output,'CreateNew','Write','None')
try{$bytes=[Text.Encoding]::UTF8.GetBytes($data);$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}