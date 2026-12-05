param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='5d09ca3c678269a640f8a163a13344fa91a2e266'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v40-20261205','docs/dsg-conoscenza-bkl046-bkl051-v40-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v13-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v13-20261205','matrice.json')
   ,@('H','BKL046-30Dor-A826-OH-quattro-pose-20261205','docs/project/bkl046-30dor-a826-oh-quattro-pose-20261205','rollup-24-a.json')
   ,@('H','BKL046-30Dor-A826-OH-quattro-pose-20261205','docs/project/bkl046-30dor-a826-oh-quattro-pose-20261205','supporto-24-a.json')
   ,@('H','BKL046-F656N-NGC1850-provenienza-superbias-20261205','docs/evidenze/bkl046-ngc1850-f656n-provenienza-superbias-20261205','riscontro.json')
   ,@('H','BKL046-M42-GaiaDR4-ali-RGB-20261205','docs/evidenze/bkl046-m42-gaiadr4-ali-rgb-20261205','riscontro.json')
   ,@('H','BKL046-MARS-v12-separazione-mandati-20261205','docs/bkl046-evidenze-native-20261201/mars-v12-separazione-mandati-20261205','riscontro.json')
   ,@('K','BKL051-F06-contatore-monotono-288-20261205','docs/architecture/evidence/bkl051-f06-contatore-monotono-288-20261205','riscontro-a.json')
   ,@('K','BKL051-F06-contatore-trasporto-node-20261205','docs/architecture/evidence/bkl051-f06-contatore-trasporto-node-20261205','riscontro-a.json')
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
if($rows[0].sha256 -cne '9bcb50caf2ccecaa50e358feed42ff1909da90ce390f7a42f0483cea481b4231' -or
   $rows[1].sha256 -cne '034240f312d69f8e106feb9267721299ba9ca543e9d0bb984baf86b397513046' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V41'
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