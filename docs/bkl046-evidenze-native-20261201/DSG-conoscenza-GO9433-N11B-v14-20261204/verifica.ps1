param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
$r='U:\coordinatore-r4-bkl046'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='9d9fd372bf36de4693a6d4b5fdedce0a25e329a5'
$old='DSG-conoscenza-GO9433-N11B-v13-20261204'
$references=[ordered]@{
    "docs/bkl046-evidenze-native-20261201/$old/conoscenza.json"="$old\conoscenza.json"
    'docs/project/30dor-anello-soglia-inversione-20261204/riscontro.json'='BKL046-30Dor-anello-soglia-inversione-20261204\prima\riscontro.json'
    'docs/project/30dor-anelli-radiali-20261204/riscontro.json'='BKL046-30Dor-anelli-radiali-20261204\prima\riscontro.json'
    'docs/project/30dor-residui-stellari-firmati-20261204/riscontro.json'='BKL046-30Dor-residui-stellari-firmati-20261204\riscontro.json'
}
$evidence=@(foreach($row in $references.GetEnumerator()){
    $file=Join-Path $r $row.Value
    $local=[IO.File]::ReadAllBytes($file)
    $response=gh api "repos/$repo/contents/$($row.Key)?ref=$tip"
    if($LASTEXITCODE){throw "Errore GitHub $($row.Key)"}
    $back=$response|ConvertFrom-Json
    if(($back.content -replace '\s','') -cne [Convert]::ToBase64String($local)){throw "File difforme $($row.Key)"}
    [ordered]@{path=$row.Key;gitBlob=$back.sha;bytes=$local.Length;sha256=(Get-FileHash -LiteralPath $file).Hash.ToLowerInvariant()}
})
function PinnedRead([string]$Relative,[string]$Pin){
    $path=Join-Path $r $Relative
    if((Get-FileHash -LiteralPath $path).Hash -ine $Pin){throw "Impronta inattesa $Relative"}
    Get-Content -LiteralPath $path -Raw|ConvertFrom-Json -AsHashtable
}
$prev=Get-Content -LiteralPath "$r\$old\conoscenza.json" -Raw|ConvertFrom-Json -AsHashtable
$radial=PinnedRead 'BKL046-30Dor-anelli-radiali-20261204\prima\riscontro.json' 'ea441d762bb2dbe0bbce987e6a3137dcd09779499500ffe61ba41244d8b497cf'
$star=PinnedRead 'BKL046-30Dor-residui-stellari-firmati-20261204\riscontro.json' 'cf97b7e9f6e7719d5656309fb202601bf4930b2b9c5e57565df2425c52f8ec25'
$mask=PinnedRead 'BKL046-30Dor-maschera-residui-negativi-20261204\prima\riscontro.json' 'e3afed0769ccb4ddb3c2f0130621fad9a8f28ab102d71f3dc30702bcfe8564d3'
$qual=PinnedRead 'BKL046-MARS-v12-qualifica-elevata-20261204\vincoli-revisione.json' '5d6cab27d8bae51a25bbeb4abf3a801e1bd1dfc2cddd10a35fbe5521d7cfc8a4'
$subjectHash=(Get-FileHash -LiteralPath "$r\BKL046-MARS-v12-ingresso-produzione-20261204\subject.json").Hash.ToLowerInvariant()
if($subjectHash -cne 'b11dd36f2d582f1c4b68d01c6c6292f4cff3774774462ac3bac84b24be9b8532'){throw 'Soggetto di transizione difforme'}
if((Get-FileHash -LiteralPath "$r\BKL046-MARS-v12-ingresso-produzione-20261204\manifest.json").Hash -ine 'e2b486fd16151d047a1431b0850fa20e719db76305ad37b14c7066d6e090c383'){throw 'Manifest della transizione difforme'}
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$id=$qual.reservation
foreach($file in 'active.json',"$id-acquired.json"){if((Get-FileHash -LiteralPath "$state\$file").Hash -ine $prev.r4.activeSha256){throw 'R4 difforme'}}
if((Get-FileHash -LiteralPath "$state\$id-original.json").Hash -ine $prev.r4.originalSha256 -or
   (Test-Path -LiteralPath "$state\$id-released.json") -or (Get-Service DSGMarsPjsrIssuer).Status -ne 'Stopped'){throw 'R4 oppure servizio cambiato'}
$k='\\172.30.246.1\DSG-K-Work$\BKL051-F06-loader-sigillato-M51-20261204'
if((Get-FileHash -LiteralPath "$k\F06-M51-ingresso-operativo-candidata.zip").Hash -ine $prev.f06.archiveSha256 -or
   (Get-FileHash -LiteralPath "$k\ARB-tecnica-ingresso.json").Hash -ine $prev.f06.arbReceiptSha256 -or
   (Get-FileHash -LiteralPath "$k\RQ-tecnica-ingresso.json").Hash -ine $prev.f06.rqReceiptSha256){throw 'Soggetto F06 difforme'}
$private="$r\BKL046-payload-consegna-riservata-20261204\BKL046-trasferimento-riservato-v1146-originali33.zip"
if((Get-FileHash -LiteralPath $private).Hash -ine $prev.delivery.localPackageSha256){throw 'Archivio riservato difforme'}

$result=[ordered]@{
    schema='DSG_KNOWLEDGE_BKL046_BKL051_V14'
    evidenceReadBackTip=$tip
    previousKnowledge=$evidence[0]
    evidence=$evidence
    matrix=$prev.matrix
    go9433=$prev.go9433
    n11b=$prev.n11b
    doradus=[ordered]@{
       originalComparableCases=$radial.summary.full.cases
       contradictorySignsFullAnnulus=$radial.summary.full.oppositeSignsAllVariants
       contradictorySignsInnerAnnulus=$radial.summary.inner.oppositeSignsAllVariants
       innerAnnulusCoveragePassed=$radial.summary.inner.passed
       outerAnnulusCoveragePassed=0
       negativeStellarFits=($star.tiles.Values|Measure-Object -Property negativeInRawFit -Sum).Sum
       testedStellarFits=($star.tiles.Values|Measure-Object -Property count -Sum).Sum
       repeatedStarsNegativeInBothTilesOutsideControls=$star.repeated.sameSignedAmplitudeInBothTiles
       identifiedStarsExcludedByExtendedMask=$mask.identifiedNegativeStars
       extendedMaskRemovedAnyPixel=$false
       maskCaseContrastsUnchanged=$mask.summary.'2.1'.allContrastsExactlyUnchanged
       minDistanceToUsedApertureArcsec=($mask.cases|ForEach-Object {$_.mask.observedApertureNearestArcsec}|Measure-Object -Minimum).Minimum
       minDistanceToUsedAnnulusArcsec=($mask.cases|ForEach-Object {$_.mask.observedAnnulusNearestArcsec}|Measure-Object -Minimum).Minimum
       maskReportLocalSha256='e3afed0769ccb4ddb3c2f0130621fad9a8f28ab102d71f3dc30702bcfe8564d3'
       commonPsfQualified=$false
       scientificClosures=0
    }
    marsR4=[ordered]@{
       reservation=$id
       originalRecordsVerified=$true
       releasePresent=$false
       stoppedServiceVerified=$true
       bootstrapLeavesAbsentUnderReportedElevatedObservation=$true
       protectedAdministratorsReplicaQualified=$qual.elevatedReplicaReportedSuccessful
       transitionSubjectSha256=$subjectHash
       productionTrustAttested=$false
       productionDeploymentApplied=$false
       productionAdmissionRequested=$false
    }
    f06=$prev.f06
    delivery=$prev.delivery
}
if($result.matrix.counts.scientificClosures -ne 0 -or $result.matrix.counts.scientificFamiliesOpen -ne 7){throw 'Matrice alterata'}
$json=$result|ConvertTo-Json -Depth 16
$f=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes($json+[char]10);$f.Write($data,0,$data.Length)}finally{$f.Dispose()}