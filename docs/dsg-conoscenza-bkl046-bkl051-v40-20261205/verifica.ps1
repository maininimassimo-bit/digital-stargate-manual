param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='59dff62d55dac50e91f6f71832a8f3cf40151818'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v39-20261205','docs/dsg-conoscenza-bkl046-bkl051-v39-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v13-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v13-20261205','matrice.json')
   ,@('H','BKL046-F656N-SN1987A-UVIS2-astrometria-Gaia-20261205','docs/evidenze/bkl046-sn1987a-f656n-uv2-astrometria-gaia-20261205','riscontro-deboli.json')
   ,@('H','BKL046-F656N-SN1987A-UVIS2-fotometria-censimento-20261205','docs/evidenze/bkl046-sn1987a-f656n-uv2-fotometria-censimento-20261205','riscontro.json')
   ,@('H','BKL046-F656N-NGC1850-prodotti-CTE-20261205','docs/evidenze/bkl046-ngc1850-f656n-prodotti-cte-20261205','riscontro.json')
   ,@('H','BKL046-A826-memoria-cielo-24IFU-20261205','docs/project/bkl046-a826-memoria-cielo-24ifu-20261205','riscontro.json')
   ,@('K','BKL051-F06-QHY-rilevamento-trasporto-DSG-Shared-20261205','docs/project/bkl051-f06-qhy-rilevamento-trasporto-dsg-shared-20261205','riscontro.json')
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
$matrix=Get-Content -LiteralPath "$H\BKL046-matrice-chiusura-riscontri-v13-20261205\matrice.json" -Raw | ConvertFrom-Json
if($rows[0].sha256 -cne 'd7fe4b164880e581c4d15fe82046a2cc66913370a1d498ab874b499129c96cd3' -or
   $rows[1].sha256 -cne '034240f312d69f8e106feb9267721299ba9ca543e9d0bb984baf86b397513046' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V40'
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