param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$work='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='7f14bdca047f1294821435268ffe18ad14e74346'
function Read-Verified([string]$Remote,[string]$Local) {
    $request='repos/{0}/contents/{1}?ref={2}' -f $repo,$Remote,$tip
    $reply=gh api $request | ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or $reply.encoding -ne 'base64'){throw "Lettura GitHub fallita per $Remote"}
    $bytes=[IO.File]::ReadAllBytes($Local)
    if(($reply.content -replace '\s','') -cne [Convert]::ToBase64String($bytes)){throw "Byte diversi per $Remote"}
    [pscustomobject]@{
        Record=[ordered]@{path=$Remote;gitBlob=$reply.sha;length=$bytes.Length
            sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()}
        Body=([Text.Encoding]::UTF8.GetString($bytes)|ConvertFrom-Json -AsHashtable -DateKind String)
    }
}
$previous=Read-Verified 'docs/project/bkl051-f06-dossier-ingressi-qualifica-20261204/riscontro.json' "$work\BKL051-F06-dossier-ingressi-qualifica-20261204\riscontro.json"
$loader=Read-Verified 'docs/project/bkl051-f06-perimetro-correzione-arb-r4-20261205/riscontro.json' "$work\BKL051-F06-perimetro-correzione-ARB-R4-20261205\riscontro.json"
$design=Read-Verified 'docs/evidenze/bkl051-f06-roster-336-revisione-20261205/distinta-a.json' "$work\BKL051-F06-estensione-controbilanciata-336-20261205\distinta-a.json"
$limits=Read-Verified 'docs/evidenze/bkl051-f06-collaudo-integrato-336-20261205/riscontro-a.json' "$work\BKL051-F06-collaudo-integrato-336-20261205\riscontro-a.json"
$transport=Read-Verified 'docs/evidenze/bkl051-f06-trasporto-contatori-336-20261205/riscontro-a.json' "$work\BKL051-F06-trasporto-contatori-336-20261205\riscontro-a.json"
$pixel=Read-Verified 'docs/evidenze/bkl051-f06-profilo-pixel-336-20261205/collaudo-a.json' "$work\BKL051-F06-profilo-pixel-336-20261205\collaudo-a.json"
$weights=Read-Verified 'docs/evidenze/bkl051-f06-pesi-contrasti-336-20261205/collaudo-a.json' "$work\BKL051-F06-pesi-contrasti-336-20261205\collaudo-a.json"

$roster=$design.Body.candidateSha256
if($loader.Body.historicalCorrection.finding -cne 'ARB-APIOP-R4-001' -or
   $loader.Body.historicalCorrection.historicalCapsules -ne 2 -or
   $loader.Body.candidate.launcherMembers.Count -ne 24 -or
   $loader.Body.candidate.subjectSha256 -cne $previous.Body.loader.subjectSha256 -or
   $previous.Body.loader.scope -cne 'APPROVED_TECHNICAL_FIXTURE_ONLY' -or
   $loader.Body.productionPreflightPassed -ne $false -or
   $design.Body.reviewOnly -ne $true -or $roster -cne '263ec43ff4c0ad7c6f3fc05097550a0823715240b1943913396b8b19305da807' -or
   $limits.Body.evidence.rosterSha256 -cne $roster -or $limits.Body.evidence.checkedXisfStreams -ne 336 -or
   $limits.Body.checkedPhysicalPauses -ne 56 -or $limits.Body.productionQualified -ne $false -or
   $transport.Body.rosterSha256 -cne $roster -or @($transport.Body.cases | Where-Object byteExactForwardedEvents -ne 336).Count -or
   $pixel.Body.blocks -ne 56 -or $pixel.Body.physicalEvidenceAccepted -ne $false -or
   $weights.Body.fitCases.Count -ne 14 -or $weights.Body.scientificClosure -ne $false){
    throw 'Ambito delle prove difforme.'
}
$r4='K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$state=Join-Path $r4 'state'
$active=Join-Path $state 'active.json'
$current=Join-Path $r4 'CURRENT.json'
$a=(Get-FileHash -LiteralPath $active).Hash
$record=Get-Content -Raw -LiteralPath $active | ConvertFrom-Json
$qhy=@(Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -match 'VID_1618&PID_695[23]' -or $_.FriendlyName -match 'QHY'})
$pi=@(Get-Process -Name PixInsight -ErrorAction SilentlyContinue)
if((Get-FileHash -LiteralPath $active).Hash -cne $a -or
   (Get-FileHash -LiteralPath $current).Hash -ine 'DA446F4272522FD192F6DE3DAB61FB63B22A0F4F8491772AE4475CA0CB2518DD' -or
   (Get-FileHash -LiteralPath (Join-Path $r4 'coordinator.py')).Hash -ine $loader.Body.gate.coordinatorSha256){
    throw 'Stato o binari R4 cambiati durante la rilettura.'
}
$result=[ordered]@{
  schema='BKL051_F06_OPEN_QUALIFICATION_CHAIN_336_V1'
  githubReadBackCommit=$tip
  priorDossier=$previous.Record
  historicalApiProbeCorrection=$loader.Record
  historicalCorrectionScope=$loader.Body.historicalCorrection
  technicalLoaderSubject=$previous.Body.loader
  candidateRosterSha256=$roster
  offlineEvidence=@($design.Record,$limits.Record,$transport.Record,$pixel.Record,$weights.Record)
  firstFrame=[ordered]@{syntheticPoses=336;syntheticPauses=56;syntheticPixelBlocks=56
      remaining=$previous.Body.firstFrame.missing}
  photonTransfer=[ordered]@{remaining=$previous.Body.photonTransfer.missing}
  operational=[ordered]@{remaining=$previous.Body.operational.missing;reviewCandidateIsQualified=$false;admissionRequested=$false}
  vmReadOnly=[ordered]@{host=$env:COMPUTERNAME;qhyMatchingDevices=$qhy.Count
      activeMilestone=$record.milestone
      releasePresent=(Test-Path -LiteralPath (Join-Path $state "$($record.reservation)-released.json") -PathType Leaf)
      pixInsightProcessCount=$pi.Count;activeBytesStable=$true}
  pixInsightStarted=$false
}
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes((($result|ConvertTo-Json -Depth 16)+[char]10));$stream.Write($data,0,$data.Length)}
finally{$stream.Dispose()}
