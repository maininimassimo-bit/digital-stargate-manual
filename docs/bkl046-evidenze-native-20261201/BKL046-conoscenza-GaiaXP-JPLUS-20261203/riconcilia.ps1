param([Parameter(Mandatory=$true)][string]$top)
$ErrorActionPreference='Stop'
$destination=Join-Path $top 'BKL046-conoscenza-GaiaXP-JPLUS-20261203'
$null=New-Item -ItemType Directory -Force -Path $destination
$repo='maininimassimo-bit/digital-stargate-manual'
$commit='bdba0721b27ae55f0919bcfb89497a28b0f8b2b4'
$prefix='docs/bkl046-evidenze-native-20261201'
$refs=[ordered]@{
  baseline='BKL046-conoscenza-CFA-MARS-consegna-20261203/BKL-046-CONOSCENZA.json'
  deliveryAddendum='BKL046-conoscenza-fondo-diffuso-consegna-20261203/conoscenza-addendum.json'
  requirementIndex='BKL046-indice-pubblico-requisiti-20261203/indice.json'
  dr2Pose='BKL046-JPLUS-pose-62598-20261203/fotometria.json'
  dr2Integrity='BKL046-JPLUS-pose-62598-20261203/verifica-byte-fits.json'
  dr4Pose='BKL046-JPLUS-DR4-62598-20261203/fotometria-dr4.json'
  dr4Catalogue='BKL046-GaiaXP-JPLUS-DR4-20261203/riscontro.json'
  dr4NewPair='BKL046-JPLUS-pose-212789-20261203/fotometria.json'
  lamost='BKL046-spectra-418-612-20261203/integrazione-lamost.json'
  covariance='BKL046-GaiaXP-covarianza-418-612-20261203/propagazione.json'
}
$evidence=[ordered]@{}
$source=[ordered]@{}
foreach($key in $refs.Keys){
    $relative=$refs[$key]
    $local=Join-Path $top $relative
    $encoded=gh api "repos/$repo/contents/$prefix/$($relative)?ref=$commit" --jq .content
    if($LASTEXITCODE -ne 0){throw "Sorgente remota non leggibile: $key"}
    $remote=[Convert]::FromBase64String($encoded -join '')
    $hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($remote)).ToLowerInvariant()
    $localHash=(Get-FileHash -LiteralPath $local).Hash.ToLowerInvariant()
    if($hash -cne $localHash){throw "Sorgente remota diversa da H: $key"}
    $evidence[$key]=[ordered]@{commit=$commit;path="$prefix/$relative";sha256=$hash;bytes=$remote.Length;gitBlob=(git hash-object --no-filters -- $local)}
    if($LASTEXITCODE -ne 0){throw "Blob non calcolato: $key"}
    $source[$key]=[Text.Encoding]::UTF8.GetString($remote) | ConvertFrom-Json -AsHashtable
}
$base=$source.baseline
$latest=$source.deliveryAddendum
$index=$source.requirementIndex
if($base.axes.Count -ne 25 -or $base.ownerCriteria.Count -ne 19 -or $base.scientificClosures -ne 0 -or
   $base.exactRequirementCount -ne 4920 -or $index.requirements -ne $base.exactRequirementCount -or
   $latest.requirements -ne $base.exactRequirementCount -or $latest.openScientificAxes -ne $base.axes.Count -or
   $latest.ownerCriteria -ne $base.ownerCriteria.Count -or $latest.scientificClosures -ne 0) {throw 'Perimetro incongruente'}
if(@($base.axes | Where-Object state -ne 'OPEN').Count -ne 0 -or
   @($base.ownerCriteria | Where-Object state -ne 'NOT_YET_SATISFIED').Count -ne 0) {throw 'Stato di chiusura inatteso'}
$c=$source.covariance
$pair=$source.dr4Catalogue.thresholds['0.99'].summary['J0378-J0395'].sameTilePairs[0]
if(($pair.rows -join ',') -cne '418,612'){throw 'Coppia catalogo diversa'}
$radius=@($source.dr4NewPair.summary | Where-Object radiusArcsec -eq 1.5)
if($radius.Count -ne 1){throw 'Raggio fotometrico diverso'}
$closure=($pair.observed -ge $c.monteCarlo.signedMag[0] -and $pair.observed -le $c.monteCarlo.signedMag[-1] -and
          $pair.observed -ge $c.monteCarlo.clippedMag[0] -and $pair.observed -le $c.monteCarlo.clippedMag[-1])
if(!$closure -or @($source.lamost.pairs | Where-Object {$_.colors['J0378-J0395'].passesCoverageSNR}).Count -ne 0) {
  throw 'Il risultato scientifico non coincide con la decisione documentata'
}
$preAxes=$base.axes | ConvertTo-Json -Depth 50 -Compress
$preCriteria=$base.ownerCriteria | ConvertTo-Json -Depth 50 -Compress
$base.schema='BKL046_KNOWLEDGE_RECONCILIATION_GAIA_XP_JPLUS_V1'
$base['verifiedSources']=$evidence
$base['sourceAddenda']=@($latest)
$base['scopeAudit']=[ordered]@{
    families=@($base.axes.id | ForEach-Object {($_ -split '/')[0]} | Sort-Object -Unique)
    exactRequirements=$index.requirements
    requirementDispositions=$index.dispositionTotals
    openAxes=$base.axes.Count
    openOwnerCriteria=$base.ownerCriteria.Count
}
if($base.scopeAudit.families.Count -ne 7){throw 'Famiglie incongruenti'}
$base.delivery['verifiedHistoricalFromGitHub']=$latest.historicalDelivery.verifiedFromGitHub
$base.delivery['verifiedHistoricalScope']=$latest.historicalDelivery.scopedOriginals
$base.delivery['remainingHistoricalOriginals']=$latest.historicalDelivery.residualOriginals
$base['filterColorDecision']=[ordered]@{
    updatedAxes=@('FILTER_COLOR/1','FILTER_COLOR/3','FILTER_COLOR/4')
    evidenceKind='Osservazioni pubbliche e calcoli offline'
    status='OPEN'
    nominalXpMag=$c.nominalDifferentialMag
    formalPairXpSigmaMag=$c.linearPairSigmaMag
    jplusCatalogueMag=$pair.observed
    jplusPoseMedianMag=$radius[0].fluxLocal.pairedMedian
    jplusPoseStdevMag=$radius[0].fluxLocal.pairedStdev
    bothFormal95IntervalsContainJplus=$closure
    lamostQualifiedBluePairs=0
    lamostTestedPairings=$source.lamost.pairs.Count
    allowAutomaticClipping=$false
    reuseAsAbsoluteStandard=$false
    nativeValidationClaim=$false
    requiredEvidence=@(
      'Qualificare uno spettro indipendente ad adeguati S/N e copertura in entrambe le bande.',
      'Verificare il controllo di sensibilità spaziale, la correzione di apertura e le incertezze osservazionali.',
      'Congelare una coorte e un protocollo nativo SPCC a curva e versione fissate, con misure ammesse da R4 e fallimenti conservati.'
    )
}
if(($base.axes | ConvertTo-Json -Depth 50 -Compress) -cne $preAxes -or
   ($base.ownerCriteria | ConvertTo-Json -Depth 50 -Compress) -cne $preCriteria){throw 'Modifica involontaria ai criteri'}
[IO.File]::WriteAllText((Join-Path $destination 'BKL-046-CONOSCENZA.json'),($base | ConvertTo-Json -Depth 55)+[Environment]::NewLine)
Get-FileHash (Join-Path $destination 'BKL-046-CONOSCENZA.json') | Select Hash
$base.filterColorDecision | ConvertTo-Json -Depth 6