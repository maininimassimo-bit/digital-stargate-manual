param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='8e68125f5d287c527d1ea8e6496f6030aa225428'
$base='docs/bkl046-evidenze-native-20261201'
function Read-Verified([string]$Remote,[string]$Local,[string]$Ref=$tip) {
    $request='repos/{0}/contents/{1}?ref={2}' -f $repo,$Remote,$Ref
    $reply=gh api $request | ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or $reply.encoding -ne 'base64'){throw "Lettura GitHub fallita per $Remote"}
    $remoteBytes=[Convert]::FromBase64String($reply.content)
    $localBytes=[IO.File]::ReadAllBytes((Join-Path $root $Local))
    if([Convert]::ToBase64String($localBytes) -cne [Convert]::ToBase64String($remoteBytes)){throw "Byte diversi per $Remote"}
    $sha=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($remoteBytes)).ToLowerInvariant()
    [pscustomobject]@{
        Record=[ordered]@{path=$Remote;gitBlob=$reply.sha;length=$remoteBytes.Length;sha256=$sha}
        Body=([Text.Encoding]::UTF8.GetString($remoteBytes)|ConvertFrom-Json -AsHashtable -DateKind String)
    }
}
function Read-New([string]$Folder,[string]$Name,[string]$File='riscontro.json'){
   Read-Verified "docs/$Name/$File" "$Folder\$File"
}
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v7-20261205/matrice.json' 'BKL046-matrice-chiusura-riscontri-v7-20261205\matrice.json' 'e4781d12c70d166fb84bda48963a95f0237b867b'
$knowledge=Read-New 'DSG-conoscenza-BKL046-BKL051-v35-20261205' 'dsg-conoscenza-bkl046-bkl051-v35-20261205' 'conoscenza.json'
$noise=Read-New 'BKL046-F656N-NGC6440-copertura-congiunta-20261205' 'bkl046-f656n-ngc6440-copertura-congiunta-20261205' 'copertura.json'
$hh=Read-New 'BKL046-F656N-HH666-gruppi-simulati-20261205' 'bkl046-f656n-hh666-gruppi-simulati-20261205'
$wide=Read-New 'BKL046-F656N-TR16-sovrapposizione-orientamento-20261205' 'bkl046-f656n-tr16-sovrapposizione-orientamento-20261205'
$closest=Read-New 'BKL046-F656N-TR16-lati-pubblici-20261205' 'bkl046-f656n-tr16-lati-pubblici-20261205'
$sky=Read-New 'BKL046-A826-riscontro-cpu-io-20261205' 'bkl046-a826-riscontro-cpu-io-20261205' 'riscontro-thread.json'
$stage=Read-New 'BKL046-30Dor-A826-scipost-ingressi-20261205' 'bkl046-a826-collaudo-passaggio-pose02-04-20261205' 'collaudo-passaggio-pose02-04.json'
$cubes=Read-New 'BKL046-30Dor-A826-finestra-combinazione-20261205' 'bkl046-a826-collaudo-passaggio-combinazione-20261205' 'collaudo-passaggio-combinazione.json'
$mars=Read-New 'BKL046-MARS-v12-fascicolo-rilettura-indipendente-20261205' 'bkl046-mars-v12-fascicolo-rilettura-indipendente-20261205'
$matrix=$previous.Body
if($previous.Record.sha256 -cne '4b6efb419167bce5eb102801ce3f43955d86a1a41cc10a6bfc9660990a47f209' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
   throw 'Matrice di partenza difforme.'
}
if($knowledge.Body.evidence.Count -ne 10 -or
   $noise.Body.results.commonSources -ne 21 -or $noise.Body.results.intervals.nominal.coveredBoth -ne 16 -or
   $noise.Body.results.intervals.floor.coveredBoth -ne 21 -or $noise.Body.independentConfirmation -ne $false -or
   $hh.Body.realWcsVerified -ne $false -or $wide.Body.futureWcsVerified -ne $false -or
   $closest.Body.datasets.Count -ne 3 -or $closest.Body.restrictedTr16PixelsRead -ne $false -or
   $sky.Body.guestTerminalMarkerSeen -ne $false -or $sky.Body.cpuSecondsDelta -le 0 -or
   $stage.Body.fixtureOnly -ne $true -or $cubes.Body.fixtureOnly -ne $true -or
   $mars.Body.totalArchiveMembers -ne 26 -or $mars.Body.productionAttestationsIncluded -ne $false){
    throw 'Esito dei nuovi riscontri difforme.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V8'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$matrix.latestKnowledgeReconciliation=$knowledge.Record
$add=@(
 [ordered]@{axis='NOISE_FLUX/2';reviewedEvidence=@($noise.Record);measuredDomain='Copertura simultanea Gauss e Moffat sulle stesse 21 sorgenti NGC 6440.'
  supported='La copertura congiunta passa da 16 a 21 con gli intervalli calibrati. Il punteggio medio peggiora anche omettendo una sorgente di verifica per volta.'
  remaining='Confermare la copertura su altre coppie di visite e campi con sorgenti distinte.'}
 [ordered]@{axis='FILTER_COLOR/3';reviewedEvidence=@($hh.Record,$wide.Record,$closest.Record);measuredDomain='Cinque abbinamenti F656N annunciati, controlli sulle pose pubbliche e proiezioni nominali per le due coppie residue.'
  supported='Tutte e cinque le coppie restano sotto la soglia per chip singolo. HH666 ha un margine ristretto nel modello a due chip.'
  remaining='Verificare WCS, DQ e fotometria reale quando i FITS TR16 saranno pubblici. Qualificare separatamente il trasferimento fra chip.'}
 [ordered]@{axis='DIFFUSE_BACKGROUND/3';reviewedEvidence=@($sky.Record,$stage.Record,$cubes.Record);measuredDomain='Calcolo A826 del cielo attivo nel campione osservato e collaudi della catena di post-elaborazione.'
  supported='Le repliche controllano ordine delle quattro pose, arresto per esaurimento memoria o mancata convergenza, e attesa delle ricevute prima del confronto dei cinque cubi.'
  remaining='Rileggere il risultato reale del cielo, verificare la convergenza, completare quattro scipost e confrontare cinque cubi reali.'}
)
$matrix.evidenceByAxis=@($matrix.evidenceByAxis)+$add
foreach($entry in $add){
    if(@($matrix.openAxes|Where-Object id -eq $entry.axis).Count -ne 1){throw 'Asse non riconosciuto.'}
    $name=$entry.axis.Split('/')[0]
    $family=@($matrix.families|Where-Object family -eq $name)
    if($family.Count -ne 1){throw 'Famiglia non riconciliata.'}
    $family[0].reviewedEvidence=@($family[0].reviewedEvidence)+$entry.reviewedEvidence
}
$family=@($matrix.families|Where-Object family -eq 'VERSION_BACKEND')
if($family.Count -ne 1){throw 'Famiglia VERSION_BACKEND non riconciliata.'}
$family[0].reviewedEvidence=@($family[0].reviewedEvidence)+@($mars.Record)
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes((($matrix|ConvertTo-Json -Depth 20)+[char]10));$stream.Write($data,0,$data.Length)}
finally{$stream.Dispose()}