param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='1f97a079b142afb2141db30df0c712a1bf0324fd'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v42-20261205','docs/dsg-conoscenza-bkl046-bkl051-v42-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v15-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v15-20261205','matrice.json')
   ,@('H','BKL046-F656N-NGC6888-guida-e-riduzione-20261205','docs/evidenze/bkl046-f656n-ngc6888-guida-e-riduzione-20261205','riscontro-a.json')
   ,@('H','BKL046-F656N-NGC6888-stadi-DQ-20261205','docs/evidenze/bkl046-f656n-ngc6888-stadi-dq-20261205','riscontro-a.json')
   ,@('H','BKL046-F656N-NGC6888-stadi-DQ-20261205','docs/evidenze/bkl046-f656n-ngc6888-associazioni-drizzlepac-20261205','associazioni-a.json')
   ,@('H','BKL046-F656N-NGC6888-replay-DrizzlePac-20261205','docs/evidenze/bkl046-f656n-ngc6888-iso-coda-20261205','seed-riscontro.json')
   ,@('K','BKL051-F06-ordine-doppie-esclusioni-20261205','docs/evidenze/bkl051-f06-ordine-doppie-esclusioni-20261205','riscontro-a.json')
   ,@('K','BKL051-F06-estensione-controbilanciata-336-20261205','docs/evidenze/bkl051-f06-estensione-controbilanciata-336-20261205','riscontro-a.json')
   ,@('K','BKL051-F06-estensione-controbilanciata-336-20261205','docs/evidenze/bkl051-f06-roster-336-revisione-20261205','distinta-a.json')
   ,@('K','BKL051-F06-provenienza-temporale-336-20261205','docs/evidenze/bkl051-f06-provenienza-temporale-336-20261205','riscontro-a.json')
   ,@('K','BKL051-F06-collaudo-integrato-336-20261205','docs/evidenze/bkl051-f06-collaudo-integrato-336-20261205','riscontro-a.json')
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
$matrix=Get-Content -LiteralPath "$H\BKL046-matrice-chiusura-riscontri-v15-20261205\matrice.json" -Raw | ConvertFrom-Json
if($rows[0].sha256 -cne 'ed4f784d3aacdb927524c7039fbeac4a845a4c80e3dc6d028c86745b55e5656d' -or
   $rows[1].sha256 -cne '94aeeeee5756d91f1d21f7876d3ba30fc39f1e5ed60e9557c73e8b45a2325984' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V43'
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