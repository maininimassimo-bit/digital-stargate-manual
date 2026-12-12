param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$prefix='docs/bkl046-evidenze-native-20261201'
$H='U:\coordinatore-r4-bkl046'
$K='\\172.30.246.1\DSG-K-Work$'
$items=@(
   ,@('H','BKL046-NGC288-rimozione-DQ4096-coorte-intera-20261205','bkl046-ngc288-rimozione-dq4096-coorte-intera-20261205','riscontro.json','7e161e282e5a9f5bf7f21d5d751b18287fbcd8e3')
   ,@('H','BKL046-ACS17656-ricorrenza-DQ-fra-visite-20261205','bkl046-acs17656-ricorrenza-dq-fra-visite-20261205','riscontro.json','90962e55e249fd88110f55caeed3a48a461d3862')
   ,@('H','BKL046-ACS17656-dark-disgiunti-20261205','bkl046-acs17656-dark-disgiunti-20261205','riscontro.json','9afa632c15723374d38a2cb91781f2411b70ac6e')
   ,@('H','BKL046-ACS17656-dark-pari-esposizione-20261205','bkl046-acs17656-dark-pari-esposizione-20261205','riscontro-calibrato.json','dced5e8b85e6e06cbe0e7166eb2256fe520a34b9')
   ,@('H','BKL046-ACS17656-dark-apertura-fotometrica-20261205','bkl046-acs17656-dark-apertura-fotometrica-20261205','riscontro.json','017e57d72d8e5d70dd66d2d274fe8cdefebee8ec')
   ,@('K','BKL051-F06-trascinamento-tra-blocchi-20261205','bkl051-f06-trascinamento-tra-blocchi-20261205','riscontro.json','108465a4cfbd945dd77067d27f6393211de2a970')
   ,@('K','BKL051-F06-modello-congiunto-trascinamento-20261205','bkl051-f06-modello-congiunto-trascinamento-20261205','riscontro.json','0ddfd6e0ed27aeae77e82733e20591c88f536d8f')
   ,@('K','BKL051-F06-quartetto-aggiuntivo-candidato-20261205','bkl051-f06-quartetto-aggiuntivo-candidato-20261205','riscontro.json','9bc08cdc70fc42cc02e78d63960b787ca1271953')
   ,@('K','BKL051-F06-quartetto-con-riconnessione-preservata-20261205','bkl051-f06-quartetto-con-riconnessione-preservata-20261205','candidata.json','34ec76c2f8d06b2de4efe6d35484762500d99ad4')
   ,@('K','BKL051-F06-quartetto-con-riconnessione-preservata-20261205','bkl051-f06-quartetto-con-riconnessione-preservata-20261205','candidata.csv','34ec76c2f8d06b2de4efe6d35484762500d99ad4')
)
$rows=@(foreach($i in $items){
    $volume,$folder,$pub,$file,$commit=$i
    $base=if($volume -eq 'H'){$H}else{$K}
    $local=Join-Path (Join-Path $base $folder) $file
    $bytes=[IO.File]::ReadAllBytes($local)
    $location=if($commit -eq '7e161e282e5a9f5bf7f21d5d751b18287fbcd8e3'){$prefix}else{'docs'}
    $route='repos/{0}/contents/{1}/{2}/{3}?ref={4}' -f $repo,$location,$pub,$file,$commit
    $remote=gh api $route --jq .content
    if($LASTEXITCODE -ne 0 -or (($remote -join '') -replace '\s','') -cne [Convert]::ToBase64String($bytes)){
        throw "Confronto remoto fallito: $pub/$file"
    }
    [ordered]@{storage=$volume;artifact="$pub/$file";sourceCommit=$commit
      sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()}
})
$previous=Join-Path $H 'DSG-conoscenza-BKL046-BKL051-v34-20261205\conoscenza.json'
if((Get-FileHash -LiteralPath $previous).Hash -ine '6b481f609d75e10a314c77f7887afc997b9feba2f6b1056b3e23793ee5351a02'){
    throw 'La base v34 è difforme.'
}
$state=Join-Path $H 'BKL046-matrice-chiusura-riscontri-v7-20261205\matrice.json'
if((Get-FileHash -LiteralPath $state).Hash -ine '4b6efb419167bce5eb102801ce3f43955d86a1a41cc10a6bfc9660990a47f209'){
    throw 'La matrice di chiusura è difforme.'
}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_PUBLIC_KNOWLEDGE_V35'
  previousCommit='719a3def755ef40df9741c60b0f4c7e712421c9c'
  closureMatrixCommit='e4781d12c70d166fb84bda48963a95f0237b867b'
  inputHeadCommit='34ec76c2f8d06b2de4efe6d35484762500d99ad4'
  evidence=$rows
  establishedScientificClosuresByTheseRecords=0
}
$data=($result|ConvertTo-Json -Depth 7)+[Environment]::NewLine
$stream=[IO.File]::Open($Output,'CreateNew','Write','None')
try{$bytes=[Text.Encoding]::UTF8.GetBytes($data);$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}