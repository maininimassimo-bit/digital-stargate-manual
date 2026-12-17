param([Parameter(Mandatory=$true)][string]$Report)
$ErrorActionPreference='Stop'
$repo='maininimassimo-bit/digital-stargate-manual'
$prefix='docs/bkl046-evidenze-native-20261201'
$parent='417fc42012e30b0987e5cbaa8d76be8e6b8e7374'
$tip='8acd7bc787c7a2e63860550791ce17e2e8cbb2c1'
$physical='U:\coordinatore-r4-bkl046'
$parentPath='DSG-conoscenza-MARS-F06-v12-20261204/conoscenza.json'
$delta=@(gh api "repos/$repo/compare/$parent...$tip" --jq '.files[].filename')
if($LASTEXITCODE -or $delta.Count -ne 67){throw 'Differenze GitHub inattese'}
$paths=@("$prefix/$parentPath")+$delta
$records=@(foreach($name in $paths){
    if(!$name.StartsWith("$prefix/")){throw "Ambito difforme $name"}
    $suffix=$name.Substring($prefix.Length+1)
    $local=Join-Path $physical $suffix
    $bytes=[IO.File]::ReadAllBytes($local)
    $remote=gh api "repos/$repo/contents/$($name)?ref=$tip"
    if($LASTEXITCODE){throw "Errore GitHub $name"}
    $item=$remote|ConvertFrom-Json
    if(($item.content -replace '\s','') -cne [Convert]::ToBase64String($bytes)){throw "File difforme $name"}
    [ordered]@{path=$name;gitBlob=$item.sha;bytes=$bytes.Length;sha256=(Get-FileHash -LiteralPath $local).Hash.ToLowerInvariant()}
})
$previous=Get-Content -Raw -LiteralPath (Join-Path $physical $parentPath)|ConvertFrom-Json
$private=(Get-FileHash -LiteralPath "$physical\BKL046-payload-consegna-riservata-20261204\BKL046-trasferimento-riservato-v1146-originali33.zip").Hash.ToLowerInvariant()
if($private -cne $previous.delivery.localPackageSha256){throw 'Archivio riservato difforme'}
$result=[ordered]@{
  schema='DSG_KNOWLEDGE_GO9433_N11B_V13'; parentCommit=$parent; evidenceReadBackTip=$tip; evidence=$records
  matrix=$previous.matrix
  go9433=[ordered]@{
     control567IndependentDeep47TucSource=497093; control567Deep47TucBands=@('F606W','F814W')
     registeredControlNuclei=74; validLongObservations=441; cataloguedNeighbours=9; perExposureDiagnosticWindows=54
     frozenRelativeFluxThreshold=0.02; cataloguedNeighboursAtFrozenThreshold=1
     exploredRelativeFluxThreshold=0.01; cataloguedNeighboursAtExploredThreshold=4
     unassociatedOccurrencesAtExploredThreshold=37; recurringUnassociatedNucleiAcrossVisits=5
     positivePeakBothIndependentBands=1563; positivePeakOnlyF814W=1011
     individualClassificationComplete=$false; falseSplitRateQualified=$false; scientificClosures=0
  }
  n11b=[ordered]@{
     winFormsOriginalOcrUnexpectedDuplicateAcceptances=2; correctedBindingVersion=2
     v2WinFormsCapturedPositive=1; v2WinFormsCapturedOrSubstitutedRefusals=5
     completeTranscriptFixtureOnly=$true; realQtTranscriptQualified=$false
     productionAdmissionRequested=$false; authorizesClose=$false
  }
  r4=$previous.r4
  f06=$previous.f06
  delivery=$previous.delivery
}
$payload=$result|ConvertTo-Json -Depth 14
$target=[IO.File]::Open($Report,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try {
    $data=[Text.Encoding]::UTF8.GetBytes($payload+[Environment]::NewLine)
    $target.Write($data,0,$data.Length)
} finally { $target.Dispose() }
$records.Count
