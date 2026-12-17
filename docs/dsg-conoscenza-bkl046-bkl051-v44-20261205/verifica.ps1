param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='ce4c04d44d803f317463b37c2b52a60dfc25133d'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v43-20261205','docs/dsg-conoscenza-bkl046-bkl051-v43-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v16-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v16-20261205','matrice.json')
   ,@('H','BKL046-30Dor-A826-OH-bande-laterali-20261205','docs/evidenze/bkl046-a826-oh-bande-laterali-20261205','gruppi-24-omessi4-a.json')
   ,@('H','BKL046-30Dor-A826-OH-bande-laterali-20261205','docs/evidenze/bkl046-a826-oh-omissioni-estreme-20261205','omissioni-a.json')
   ,@('H','BKL046-30Dor-A826-OH-cubi-campionamento-20261205','docs/evidenze/bkl046-a826-oh-cubi-campionamento-20261205','storico-a.json')
   ,@('H','BKL046-30Dor-A826-OH-consegna-IFU-20261205','docs/evidenze/bkl046-a826-oh-consegna-24-ifu-20261205','riscontro-remoto.json')
   ,@('H','BKL046-v571-verifica-vettori-remoti-20261205','docs/evidenze/bkl046-v571-verifica-vettori-remoti-20261205','riscontro-a.json')
   ,@('K','BKL051-F06-profilo-pixel-336-20261205','docs/evidenze/bkl051-f06-profilo-pixel-336-20261205','collaudo-a.json')
   ,@('K','BKL051-F06-trasporto-contatori-336-20261205','docs/evidenze/bkl051-f06-trasporto-contatori-336-20261205','riscontro-a.json')
   ,@('K','BKL051-F06-dossier-riscontri-336-20261205','docs/project/bkl051-f06-dossier-riscontri-336-20261205','riscontro-a.json')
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
$matrix=Get-Content -LiteralPath "$H\BKL046-matrice-chiusura-riscontri-v16-20261205\matrice.json" -Raw | ConvertFrom-Json
if($rows[0].sha256 -cne '1e9d467231bdd46ea77ab46d5a42cddae5b420091a7e7258156060867dc8aa38' -or
   $rows[1].sha256 -cne '1af25a3ad4815c4ac131c40cace248aed7512af04421baddfa82bcc6bd60810d' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V44'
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