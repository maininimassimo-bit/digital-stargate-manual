param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='33b7d98936ab8686d787d567ee980c63c36406cb'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','DSG-conoscenza-BKL046-BKL051-v38-20261205','docs/dsg-conoscenza-bkl046-bkl051-v38-20261205','conoscenza.json')
   ,@('H','BKL046-matrice-chiusura-riscontri-v12-20261205','docs/project/bkl046-matrice-chiusura-riscontri-v12-20261205','matrice.json')
   ,@('H','BKL046-F656N-SN1987A-parallelo-registrazione-20261205','docs/evidenze/bkl046-sn1987a-f656n-fotometria-registrata-20261205','fotometria-UVIS1-a.json')
   ,@('H','BKL046-F656N-SN1987A-parallelo-registrazione-20261205','docs/evidenze/bkl046-sn1987a-f656n-fotometria-registrata-20261205','fotometria-UVIS2-a.json')
   ,@('K','BKL051-F06-calibrazione-originali-trigger-ottico-20261205','docs/bkl051-f06-calibrazione-originali-trigger-ottico-20261205','riscontro.json')
   ,@('K','BKL051-F06-trigger-limiti-fisici-288-v2-20261205','docs/bkl051-f06-trigger-limiti-fisici-288-v2-20261205','riscontro.json')
   ,@('H', 'BKL046-30Dor-A826-OH-quattro-pose-20261205','docs/project/bkl046-30dor-a826-oh-quattro-pose-20261205','riscontro-quattro-pose-complete.json')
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
$matrix=Get-Content -LiteralPath "$H\BKL046-matrice-chiusura-riscontri-v12-20261205\matrice.json" -Raw | ConvertFrom-Json
if($rows[0].sha256 -cne '21bf8869a1a363520f762b13b07072f8043a55b119fdba3e0bc1f893897dc600' -or
   $rows[1].sha256 -cne '330219ae8497a0a0956e8f9bae1c3f108a109a3704225464feac56ed59fad15c' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){throw 'Matrice di stato difforme.'}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V39'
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