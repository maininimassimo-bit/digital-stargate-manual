param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='c00ab60347390e6399bab38c583ac17059f24c0c'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v37-20261205','docs/dsg-conoscenza-bkl046-bkl051-v37-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v11-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v11-20261205','matrice.json')
   ,@('H','BKL046-NGC288-CALACS-intermedi-timeout-20261205','docs/project/bkl046-ngc288-calacs-intermedi-timeout-20261205','riscontro.json')
   ,@('H','BKL046-NGC288-FLT-FLC-fotometria-breve-20261205','docs/project/bkl046-ngc288-flt-flc-fotometria-breve-20261205','riscontro.json')
   ,@('H','BKL046-NGC288-ripetibilita-FLT-FLC-supporto-comune-20261205','docs/project/bkl046-ngc288-ripetibilita-flt-flc-supporto-comune-20261205','riscontro.json')
   ,@('H','BKL046-capacita-O-identita-NTFS-20261205','docs/project/dsg-shared-capacita-output-20261205','riscontro-pubblico.json')
   ,@('K','BKL051-F06-rilettura-trigger-288-20261205','docs/bkl051-f06-rilettura-trigger-288-20261205','riscontro.json')
   ,@('K','BKL051-F06-trigger-originali-288-20261205','docs/bkl051-f06-trigger-originali-288-20261205','riscontro.json')
   ,@('K','BKL051-F06-trigger-limiti-fisici-288-v2-20261205','docs/bkl051-f06-trigger-limiti-fisici-288-v2-20261205','riscontro.json')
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
$matrix=Get-Content -LiteralPath "$H\BKL046-matrice-chiusura-riscontri-v11-20261205\matrice.json" -Raw | ConvertFrom-Json
if($rows[0].sha256 -cne 'f720e5b7f1fe266463c49b2c4e2bda86291a54e5ce2b8062e91d4685ffaedc97' -or
   $rows[1].sha256 -cne 'cadc744fe9cc8f9ad40f86311d218294f16f99338dc02f636fd498b9ac2de030' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V38'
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