param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$u='U:\coordinatore-r4-bkl046'
$k='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$base='543af83775061b0d396db4d54371ccf1d7f33787'
$tip='ec68a619029863d3b3340ad3e7e204fecd64b6f4'
$prefixM42='docs/bkl046-evidenze-native/cfa-m42-controllo-originali/'
$prefixRegional='docs/project/bkl046-cfa-concordanza-regionale-due-campi-20261204/'
$m42Root=Join-Path $u 'BKL046-CFA-M42-originali-controllo-20261204'
$regionalRoot=Join-Path $u 'BKL046-CFA-concordanza-regionale-due-campi-20261204'

function Hash([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Api([string]$Target) {
    $out=gh api $Target
    if($LASTEXITCODE -ne 0){throw "Lettura GitHub interrotta: $Target"}
    ($out -join [Environment]::NewLine)|ConvertFrom-Json -AsHashtable
}

function Verify-File([string]$Remote,[string]$Local,[string]$ExpectedSha) {
    $result=Api "repos/$repo/contents/$($Remote)?ref=$tip"
    $localBytes=[IO.File]::ReadAllBytes($Local)
    if($result.type -cne 'file' -or $result.encoding -cne 'base64' -or
       $result.size -ne $localBytes.Length -or
       ($result.content -replace '\s','') -cne [Convert]::ToBase64String($localBytes) -or
       ($ExpectedSha -and $result.sha -cne $ExpectedSha)){
        throw "Copia GitHub difforme: $Remote"
    }
    [ordered]@{path=$Remote;sha256=(Hash $Local);gitBlob=$result.sha;bytes=$localBytes.Length}
}

function Read-Local([string]$File) {
    [IO.File]::ReadAllText($File)|ConvertFrom-Json -AsHashtable
}

$c=Api "repos/$repo/compare/$base...$tip"
if($c.ahead_by -ne 7 -or $c.behind_by -ne 0 -or $c.commits.Count -ne 7 -or
   $c.files.Count -ne 28 -or $c.merge_base_commit.sha -cne $base -or
   $c.commits[-1].sha -cne $tip){
    throw 'La sequenza GitHub non coincide con la finestra attesa.'
}
$files=@(foreach($entry in $c.files) {
    if($entry.status -cne 'added'){throw "Stato non previsto: $($entry.filename)"}
    $name=$entry.filename
    if($name.StartsWith($prefixM42,[StringComparison]::Ordinal)){
        $folder=$m42Root
        $leaf=$name.Substring($prefixM42.Length)
    } elseif($name.StartsWith($prefixRegional,[StringComparison]::Ordinal)){
        $folder=$regionalRoot
        $leaf=$name.Substring($prefixRegional.Length)
    } else {
        throw "Riscontro sconosciuto: $name"
    }
    if($leaf -notmatch '^[a-zA-Z0-9._-]+\.(json|md|py)$'){throw "Nome estraneo: $name"}
    Verify-File $name (Join-Path $folder $leaf) $entry.sha
})

$oldPath=Join-Path $u 'DSG-conoscenza-BKL046-BKL051-v15-20261204\conoscenza.json'
$oldRemote='docs/bkl046-evidenze-native-20261201/DSG-conoscenza-BKL046-BKL051-v15-20261204/conoscenza.json'
$oldIdentity=Verify-File $oldRemote $oldPath ''
$old=Read-Local $oldPath
if($oldIdentity.sha256 -cne 'fedd9caedb89caab96bcf8457d0700d7cb2af6976704cb04385e1ec3c561777c'){
    throw 'Predecessore v15 difforme.'
}
$closurePath=Join-Path $u 'BKL046-matrice-chiusura-riscontri-v2-20261204\matrice.json'
$closure=Verify-File $old.closureAudit.path $closurePath $old.closureAudit.gitBlob
$matrix=Read-Local $closurePath
if($closure.sha256 -cne $old.closureAudit.sha256 -or $matrix.scientificClosures -ne 0 -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or
   $matrix.openOwnerCriteria.Count -ne 19 -or
   @(Compare-Object @($matrix.openAxes|ForEach-Object id) $old.matrix.openAxisIds).Count -or
   @(Compare-Object @($matrix.openOwnerCriteria|ForEach-Object id) $old.matrix.openFinalCriterionIds).Count){
    throw 'La nuova ricognizione non conserva la matrice aperta.'
}
$axes=@('CFA_DITHER_DRIZZLE/1','CFA_DITHER_DRIZZLE/2','CFA_DITHER_DRIZZLE/4','NOISE_FLUX/1','NOISE_FLUX/2')
foreach($id in $axes){if($id -cnotin $old.matrix.openAxisIds){throw "Asse sconosciuto: $id"}}

$cfa=Read-Local (Join-Path $regionalRoot 'riscontro.json')
$registrazione=Read-Local (Join-Path $m42Root 'riscontro-incrocio-identita-gaia.json')
$raw=Read-Local (Join-Path $m42Root 'riscontro-raw.json')
$flux=Read-Local (Join-Path $m42Root 'riscontro-fotometria-gaia.json')
$replay=Read-Local (Join-Path $m42Root 'replica-fotometria-gaia.json')
$flat=Read-Local (Join-Path $m42Root 'riscontro-flat-gaia-supporto.json')
$check=@('3/onePixelMatched/only','3/pointSevenPixelMatched/only',
         '5/onePixelMatched/only','5/pointSevenPixelMatched/only')
$disagreement=@(foreach($label in $check) {
    $record=$cfa.selections[$label]
    [ordered]@{name=$label;regions=$record['0'].compared;
       opposite=$record['0'].opposite;oppositeAtTwoPercent=$record['0.02'].opposite}
})
if($raw.rawOriginalsVerified -ne 31 -or $raw.scientificClosures -ne 0 -or
   $raw.nativePixInsightRuns -ne 0 -or $raw.matchedBiasAndFlatDarkAvailable -ne $false -or
   $cfa.nativePixInsightRuns -ne 0 -or $cfa.samePhysicalCalibrationAttested -ne $false -or
   $registrazione.gaiaCommonAcrossFrames -ne 187 -or
   $registrazione.identityByRadiusGreenGridPx['1.25'].differentGaiaIds -ne 66 -or
   $flux.kept -ne 44 -or $flux.test -ne 24 -or $replay.independentlyRecomputed.Count -ne 6 -or
   $flat.unflattenedReplayMaxADU -ne 0 -or
   (Hash (Join-Path $m42Root 'dettaglio-fotometria-gaia.json')) -cne $replay.detailsSha256 -or
   (Hash (Join-Path $m42Root 'dettaglio-flat-gaia-supporto.json')) -cne
     (Hash (Join-Path $m42Root 'dettaglio-flat-gaia.json'))){
    throw 'Evidenza CFA o fotometrica difforme.'
}
$f06Root=Join-Path $k 'BKL051-F06-loader-sigillato-M51-20261204'
foreach($pair in @(
    @('ARB-tecnica-ingresso.json',$old.f06.arbReceiptSha256),
    @('RQ-tecnica-ingresso.json',$old.f06.rqReceiptSha256),
    @('F06-M51-ingresso-operativo-candidata.zip',$old.f06.archiveSha256)
)){
    if((Hash (Join-Path $f06Root $pair[0])) -cne $pair[1]){throw "Provenienza F06 difforme: $($pair[0])"}
}
$delivery="$u\BKL046-payload-consegna-riservata-20261204\BKL046-trasferimento-riservato-v1146-originali33.zip"
if((Hash $delivery) -cne $old.delivery.localPackageSha256){throw 'Archivio riservato difforme.'}
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$active=Read-Local "$state\active.json"
$id=$active.reservation
$activeHash=Hash "$state\active.json"
$originalHash=Hash "$state\$id-original.json"
$released=Test-Path -LiteralPath "$state\$id-released.json"
if($env:COMPUTERNAME -ine 'DSG-SHARED' -or $id -cne $old.marsR4.reservation -or $released -or
   $activeHash -cne 'dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9' -or
   $originalHash -cne '628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4'){
    throw 'Stato della prenotazione diverso dal perimetro di questa istantanea.'
}
$result=[ordered]@{
  schema='DSG_BKL046_BKL051_CONSOLIDATED_KNOWLEDGE_V16'
  remoteEvidence=[ordered]@{from=$base;to=$tip;commits=@($c.commits|ForEach-Object sha);files=$files}
  previousKnowledge=$oldIdentity
  closureAudit=$closure
  closureState=$old.matrix
  scientificEvidence=[ordered]@{
    axesWithNewEvidenceAndStillOpen=$axes
    cfaRegional=[ordered]@{crossFieldSignDisagreement=$disagreement;physicalCalibrationMatched=$false}
    m42=[ordered]@{
      captureRecords=$raw.rawOriginalsVerified
      commonGaiaAcross16Frames=$registrazione.gaiaCommonAcrossFrames
      identityAuditAt1_25GreenPixels=$registrazione.identityByRadiusGreenGridPx['1.25']
      holdoutResidualP90SensorPixels=$registrazione.gaiaResidualP90SensorPxRange
      photometry=[ordered]@{stars=$flux.kept;heldOut=$flux.test;
        variants=$flux.measurementsCompared;flatSensitivity=$flat.results;
        disjointFlatP95DisagreementPercent=$flat.perPhaseFlatSplitDisagreementPct[2]}
      matchedBiasAndDarkFlat=$false
      nativePixInsightRunsInIncrement=0
    }
  }
  marsR4=[ordered]@{reservation=$id;releasePresent=$released;activeSha256=$activeHash;originalSha256=$originalHash;
    transitionSubjectSha256=$old.marsR4.transitionSubjectSha256}
  f06=[ordered]@{verifiedCandidate=$old.f06;remainingInputs=$old.remainingF06Inputs}
  delivery=$old.delivery
}
$bytes=[Text.Encoding]::UTF8.GetBytes(($result|ConvertTo-Json -Depth 14)+[char]10)
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
[ordered]@{verifiedFiles=$files.Count;commits=$c.commits.Count;sha256=(Hash $Report);
  matrixAxes=$matrix.openAxes.Count;scientificClosures=$matrix.scientificClosures} | ConvertTo-Json -Compress