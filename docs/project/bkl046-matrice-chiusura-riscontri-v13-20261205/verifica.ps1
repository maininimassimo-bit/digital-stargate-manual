param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='f2623cbf85cd35a01fc8ce25003df559e652434f'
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
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v12-20261205/matrice.json' 'BKL046-matrice-chiusura-riscontri-v12-20261205\matrice.json'
$knowledge=Read-Verified 'docs/dsg-conoscenza-bkl046-bkl051-v39-20261205/conoscenza.json' 'DSG-conoscenza-BKL046-BKL051-v39-20261205\conoscenza.json'
$gaia=Read-Verified 'docs/evidenze/bkl046-sn1987a-f656n-uv2-astrometria-gaia-20261205/riscontro-deboli.json' 'BKL046-F656N-SN1987A-UVIS2-astrometria-Gaia-20261205\riscontro-deboli.json'
$photometry=Read-Verified 'docs/evidenze/bkl046-sn1987a-f656n-uv2-fotometria-censimento-20261205/riscontro.json' 'BKL046-F656N-SN1987A-UVIS2-fotometria-censimento-20261205\riscontro.json'
$cte=Read-Verified 'docs/evidenze/bkl046-ngc1850-f656n-prodotti-cte-20261205/riscontro.json' 'BKL046-F656N-NGC1850-prodotti-CTE-20261205\riscontro.json'
$science=Read-Verified 'docs/project/bkl046-30dor-a826-oh-quattro-pose-20261205/riscontro-quattro-pose-complete.json' 'BKL046-30Dor-A826-OH-quattro-pose-20261205\riscontro-quattro-pose-complete.json'
$matrix=$previous.Body
if($previous.Record.sha256 -cne '330219ae8497a0a0956e8f9bae1c3f108a109a3704225464feac56ed59fad15c' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
   throw 'Matrice di partenza difforme.'
}
$dates=@($photometry.Body.results|Where-Object status -ne 'excluded_same_utc_date')
if($gaia.Record.sha256 -cne 'ae55fdbdd092e0b136c2d99e3ed54d589c3146f84b6669f12a18831473a9e5a3' -or
   $photometry.Record.sha256 -cne '90cf355579abac9fca095ef1aa7e3d10db1edcc50c3219081c3045af14f245fc' -or
   $cte.Record.sha256 -cne '679068b4a44b59f07b7ea7fd982c235b4101493d81655fa4b02b4e6df849fd76' -or
   $science.Record.sha256 -cne '488a951c269508148acd8e1c7467d30886402d80e58e0003ce7f8a7f95f04cb5' -or
   $knowledge.Record.sha256 -cne 'd7fe4b164880e581c4d15fe82046a2cc66913370a1d498ab874b499129c96cd3' -or
   $photometry.Body.pins.astrometry -cne $gaia.Record.sha256 -or $dates.Count -ne 32 -or
   $photometry.Body.results.Count -ne 45 -or ($dates.profileTrainingSNR20|Measure-Object -Maximum).Maximum -ne 12 -or
   @($dates | Where-Object status -ne 'insufficient_profile_training').Count -or
   $cte.Body.earlyExposurePublicFLC -ne $false -or
   $science.Body.completeScibasicSlots -ne 96 -or $science.Body.physicalSkyModelVerified -ne $false -or
   $science.Body.scipostExecuted -ne $false -or $knowledge.Body.openAxes -ne 25){
   throw 'Nuove evidenze difformi.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V13'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$matrix.latestKnowledgeReconciliation=$knowledge.Record
$add=@(
 [ordered]@{axis='NOISE_FLUX/2';reviewedEvidence=@($gaia.Record,$photometry.Record,$cte.Record)
  measuredDomain='Dieci pose pubbliche UVIS2 F656N su SN 1987A, con traslazioni verificate su stelle Gaia tenute fuori dalla stima per due pose. Verifica separata dei prodotti F656N tra epoche in NGC 1850.'
  supported='Sulle 32 coppie di SN 1987A su date diverse il massimo è 12 stelle a SNR almeno 20 nel gruppo di profilo. Il catalogo dei prodotti documenta RAW e FLT per la posa NGC 1850 del 2010 e FLC per la visita 2015.'
  remaining='Serve un insieme indipendente con almeno 20 stelle per gruppo per verificare la copertura. Una ricalibrazione dedicata del ritaglio di NGC 1850 richiede una qualifica CTE propria.'}
 [ordered]@{axis='DIFFUSE_BACKGROUND/3';reviewedEvidence=@($science.Record)
  measuredDomain='Base di riferimento MUSE A826 per quattro pose di 30 Doradus.'
  supported='La ricevuta verifica 96 tabelle scibasic, 24 IFU per ogni posa, e il marcatore terminale della base scientifica.'
  remaining='Verificare il modello di cielo, ottenere i quattro prodotti scipost e confrontare le combinazioni con il riferimento ESO.'}
)
$matrix.evidenceByAxis=@($matrix.evidenceByAxis)+$add
foreach($entry in $add){
    if(@($matrix.openAxes|Where-Object id -eq $entry.axis).Count -ne 1){throw 'Asse non riconosciuto.'}
    $name=$entry.axis.Split('/')[0]
    $family=@($matrix.families|Where-Object family -eq $name)
    if($family.Count -ne 1){throw 'Famiglia non riconciliata.'}
    $family[0].reviewedEvidence=@($family[0].reviewedEvidence)+$entry.reviewedEvidence
}
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes((($matrix|ConvertTo-Json -Depth 20)+[char]10));$stream.Write($data,0,$data.Length)}
finally{$stream.Dispose()}