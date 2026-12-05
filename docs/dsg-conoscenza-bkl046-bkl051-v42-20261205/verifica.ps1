param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='05731cc8c0d72bc77011279a36e79a79c89485c5'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v41-20261205','docs/dsg-conoscenza-bkl046-bkl051-v41-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v14-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v14-20261205','matrice.json')
   ,@('H','BKL046-NGC1850-ESO-grezzi-spettroscopici-20261205','docs/evidenze/bkl046-ngc1850-giraffe-lr6-allocazioni-20261205','riscontro-a.json')
   ,@('H','BKL046-NGC1850-ESO-grezzi-spettroscopici-20261205','docs/evidenze/bkl046-ngc1850-uves580-compagne-giraffe-20261205','riscontro-uves-a.json')
   ,@('H','BKL046-NGC1850-ESO-grezzi-spettroscopici-20261205','docs/evidenze/bkl046-ngc1850-emmi-storico-20261205','EMMI-riscontro-a.json')
   ,@('H','BKL046-NGC1850-ESO-grezzi-spettroscopici-20261205','docs/evidenze/bkl046-ngc1850-emmi-geometria-mos-20261205','EMMI-geometria-a.json')
   ,@('K','BKL051-F06-esclusioni-candidata-288-20261205','docs/architecture/evidence/bkl051-f06-esclusioni-candidata-288-20261205','riscontro-a.json')
   ,@('K','BKL051-F06-ordine-minimax-esclusioni-20261205','docs/architecture/evidence/bkl051-f06-ordine-minimax-esclusioni-20261205','riscontro-a.json')
   ,@('K','BKL051-F06-collaudo-minimax-integrato-20261205','docs/architecture/evidence/bkl051-f06-collaudo-minimax-integrato-20261205','riscontro-a.json')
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
$matrix=Get-Content -LiteralPath "$H\BKL046-matrice-chiusura-riscontri-v14-20261205\matrice.json" -Raw | ConvertFrom-Json
if($rows[0].sha256 -cne '0660d61ec6d6e0d87c87b446336620f43a39a723824b85da2bcd978eb08dca9d' -or
   $rows[1].sha256 -cne 'afa3ac6583e6a433231fdce817e5221913eef363434d93cdeb68c878e33ce27d' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V42'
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