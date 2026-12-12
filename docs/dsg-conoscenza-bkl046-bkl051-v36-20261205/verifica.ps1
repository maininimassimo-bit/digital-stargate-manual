param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='4e49cbcc3761cff3479c47cc63cf13c13fa46746'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v35-20261205','docs/dsg-conoscenza-bkl046-bkl051-v35-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v9-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v9-20261205','matrice.json')
   ,@('H','BKL046-CFA-M42-Square-fondo-20261205','docs/bkl046-cfa-m42-square-fondo-20261205','riscontro.json')
   ,@('H','BKL046-CFA-M42-Square-flat-20261205','docs/bkl046-cfa-m42-square-flat-20261205','riscontro.json')
   ,@('H','BKL046-CFA-IC1805-Square-fondo-20261205','docs/bkl046-cfa-ic1805-square-fondo-20261205','riscontro.json')
   ,@('H','BKL046-A826-prontezza-ingressi-20261205','docs/project/bkl046-a826-prontezza-ingressi-20261205','riscontro.json')
   ,@('K','BKL051-F06-tempo-acquisizione-20261205','docs/bkl051-f06-tempo-acquisizione-20261205','riscontro.json')
   ,@('K','BKL051-F06-provenienza-temporale-288-20261205','docs/bkl051-f06-provenienza-temporale-288-20261205','riscontro.json')
   ,@('K','BKL051-F06-originali-XISF-288-20261205','docs/bkl051-f06-originali-xisf-288-20261205','riscontro.json')
   ,@('K','BKL051-F06-catena-acquisizione-288-20261205','docs/bkl051-f06-catena-acquisizione-288-20261205','riscontro.json')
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
$matrix=Get-Content -LiteralPath "$H\BKL046-matrice-chiusura-riscontri-v9-20261205\matrice.json" -Raw | ConvertFrom-Json
if($rows[0].sha256 -cne '3fbbb029eb61e997a2a9a04d412fa641aa87929e33b92d24610cb0a35891a301' -or
   $rows[1].sha256 -cne 'd6c919deb451a698282ccdee0343ca9d35cc345b154b090120b06d10749dbef3' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V36'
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