param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$u='U:\coordinatore-r4-bkl046'
$k='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='ff36d4fe71d7cb5e3367a70d8d8d1874892c1543'
function Hash([string]$File){
    (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Evidence([string]$Remote,[string]$Local,[string]$Pin){
    $payload=gh api "repos/$repo/contents/$($Remote)?ref=$tip"
    if($LASTEXITCODE -ne 0){throw "Lettura GitHub interrotta: $Remote"}
    $blob=$payload|ConvertFrom-Json
    $raw=[Convert]::FromBase64String($blob.content)
    if((Hash $Local) -cne $Pin -or [Convert]::ToBase64String($raw) -cne [Convert]::ToBase64String([IO.File]::ReadAllBytes($Local))){
        throw "Copia o impronta difforme: $Remote"
    }
    [pscustomobject]@{
        identity=[ordered]@{path=$Remote;sha256=$Pin;gitBlob=$blob.sha;bytes=$raw.Length}
        body=([Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json -AsHashtable)
    }
}
$previous=Evidence 'docs/bkl046-evidenze-native-20261201/DSG-conoscenza-GO9433-N11B-v14-20261204/conoscenza.json' "$u\DSG-conoscenza-GO9433-N11B-v14-20261204\conoscenza.json" 'ce4f9fbf8ae08f9bedf8ed44178685910e8f261f823ae8c54fc284c6156254ab'
$matrix=Evidence 'docs/project/bkl046-matrice-chiusura-riscontri-v2-20261204/matrice.json' "$u\BKL046-matrice-chiusura-riscontri-v2-20261204\matrice.json" 'a00162762e0e93719015c692568597cefa5b799df45dacf428ae97fae77f5177'
$acs=Evidence 'docs/project/bkl046-acs17656-dq4096-confronto-ngc288-20261204/riscontro.json' "$u\BKL046-ACS17656-DQ4096-confronto-NGC288-20261204\riscontro.json" '70f94c24a7e71ecba0a7d0e358c840f2fe5aeae8bd59bdebca2bcc38ab854376'
$tuc=Evidence 'docs/project/bkl046-go9433-ripetizione-per-compagno-20261204/riscontro.json' "$u\BKL046-GO9433-ripetizione-per-compagno-20261204\riscontro.json" 'a19a89511fb93a68e4ef19ea4702e9752c4fe249d5188f416297f11c2f3b9db6'
$colour=Evidence 'docs/project/bkl046-ngc1850-muse-fattori-controlli-20261204/riscontro.json' "$u\BKL046-NGC1850-MUSE-fattori-controlli-20261204\riscontro.json" 'c297e7fef9972d60ab71e2299c8dbe5724373435cacd3f75d957624dc70ea847'
$f06=Evidence 'docs/project/bkl051-f06-dossier-ingressi-qualifica-20261204/riscontro.json' "$k\BKL051-F06-dossier-ingressi-qualifica-20261204\riscontro.json" '23afc2dae6e487906f3dda7fad52aece83001a41d7c9187ad29124ef2200634c'
$obs="$u\BKL046-MARS-v12-finestra-capacita-e-ingressi-20261204\riscontro.json"
$obsPin='2e9547d4a69f0c2a4b84514544cf9ebe4f0d7d1ca86bf8130cd60141ae699df9'
if((Hash $obs) -cne $obsPin){throw 'Osservazione MARS difforme.'}
$observation=Get-Content -LiteralPath $obs -Raw|ConvertFrom-Json -AsHashtable
$old=$previous.body
$m=$matrix.body
if($m.scientificClosures -ne 0 -or $m.families.Count -ne 7 -or $m.openAxes.Count -ne 25 -or
   $m.openOwnerCriteria.Count -ne 19 -or
   @(Compare-Object @($m.openAxes|ForEach-Object id) $old.matrix.openAxisIds).Count -or
   @(Compare-Object @($m.openOwnerCriteria|ForEach-Object id) $old.matrix.openFinalCriterionIds).Count){
    throw 'La matrice non conserva lo stato approvato.'
}
foreach($entry in $acs,$tuc,$colour){
    if($entry.body.scientificClosures -ne 0 -or $entry.body.nativePixInsightRuns -ne 0){
        throw 'Riscontro scientifico fuori perimetro.'
    }
}
if($acs.body.acs17656.jfdp02vdq.cases.'4096'.commonPixels -ne 303 -or
   $acs.body.acs17656.jfdp02vdq.cases.'4096'.meetsCoverageAndTrail -ne $false -or
   $tuc.body.resolvedShortSelection.recurrence[0].bothVisits -ne 10 -or
   $tuc.body.resolvedShortSelection.recurrence[1].bothVisits -ne 8 -or
   $tuc.body.weakCatalogueSelection.recurrence[0].bothVisits -ne 1 -or
   $tuc.body.weakCatalogueSelection.recurrence[1].bothVisits -ne 0 -or
   $colour.body.comparisons.Count -ne 36 -or @($colour.body.comparisons|Where-Object {$_.targetLog -ge 0}).Count){
    throw 'Riscontro sintetico numericamente difforme.'
}
if($f06.body.loader.archiveSha256 -cne $old.f06.archiveSha256 -or $f06.body.loader.subjectSha256 -cne $old.f06.subjectSha256 -or
   $f06.body.operational.signedProductionSubjectVerified -ne $false -or $f06.body.operational.nativeAdmissionRequested -ne $false){
    throw 'Confronto F06 difforme.'
}
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$id=$old.marsR4.reservation
if($observation.r4Reservation -cne $id -or $observation.subjectSha256 -cne $old.marsR4.transitionSubjectSha256 -or
   $observation.stablePinnedRecords -ne $true -or (Test-Path -LiteralPath "$state\$id-released.json")){
    throw 'Riscontro R4 cambiato.'
}
if((Hash "$state\active.json") -cne 'dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9' -or
   (Hash "$state\$id-original.json") -cne '628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4'){
    throw 'Impronte del registro cambiate.'
}
$private="$u\BKL046-payload-consegna-riservata-20261204\BKL046-trasferimento-riservato-v1146-originali33.zip"
if((Hash $private) -cne $old.delivery.localPackageSha256){throw 'Pacchetto privato difforme.'}
$result=[ordered]@{
    schema='DSG_KNOWLEDGE_BKL046_BKL051_V15'
    evidenceReadBackTip=$tip;previousKnowledge=$previous.identity
    matrix=$old.matrix;closureAudit=$matrix.identity
    scientificFindings=[ordered]@{
        saturationTransfer=[ordered]@{axis='SATURATION_BLEND/1';reference=$acs.identity;
            recoveredInNGC288=$acs.body.ngc288ApertureRecovery;independentACS17656SupportedPixels=303;
            expectedAperturePixels=317;bit4096AlonePassed=$false}
        repeatedCompanions=[ordered]@{axis='SATURATION_BLEND/2';reference=$tuc.identity;
            shortResolvedPassingOneDetectionEachVisit=10;shortResolvedPassingTwoEachVisit=8;
            independentFaintCompanionLostByTwoEachVisit=$true;falseSplitRateQualified=$false}
        filterModels=[ordered]@{axis='FILTER_COLOR/4';reference=$colour.identity;
            pairedModelContrasts=36;negativeContrasts=36;
            moreExtremeThanAllControls=(@($colour.body.comparisons|Where-Object targetOutsideControlGap).Count);
            independentSpectrum617Qualified=$false}
    }
    priorScientificEvidence=[ordered]@{go9433=$old.go9433;n11b=$old.n11b;doradus=$old.doradus}
    marsR4=$old.marsR4
    localCapacityObservation=[ordered]@{sha256=$obsPin;samples=$observation.samples.Count;
        sampledMemoryThresholdsMet=$observation.observationMeetsMemoryThresholds;
        provesPerformanceUnderPixInsightLoad=$false}
    f06=$old.f06;remainingF06Inputs=$f06.identity
    delivery=$old.delivery
}
$json=$result|ConvertTo-Json -Depth 20
$fp=[IO.File]::Open($Report,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try {$data=[Text.UTF8Encoding]::new($false).GetBytes($json+[char]10);$fp.Write($data,0,$data.Length)}
finally {$fp.Dispose()}
