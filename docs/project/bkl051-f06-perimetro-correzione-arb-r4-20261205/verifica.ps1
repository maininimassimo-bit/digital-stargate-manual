param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='\\172.30.246.1\DSG-K-Work$';$h='U:\coordinatore-r4-bkl046'
$stage='O:\BKL051-M51-F06-candidata-ingresso-operativo-20261204'
$gate='K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
function Read-Pin([string]$Path,[string]$Pin){
    $bytes=[IO.File]::ReadAllBytes($Path)
    $hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
    if($hash -cne $Pin){throw "Impronta cambiata: $(Split-Path -Leaf $Path)"}
    [Text.Encoding]::UTF8.GetString($bytes)
}
$historicalPin='741111e971e785b8bd80e5d97993ce8f5a121c3809b76d1f0186b3bcc0cdf237'
$historical=Read-Pin "$h\BKL046-API-probe-R4-capsule-installate-r2-20261203\riscontro.json" $historicalPin | ConvertFrom-Json
$preflightPin='c0d37461eee8f65be08ee30825887a6c646217e651b50f9c23a7b6a1ed14f9e0'
$previous=Read-Pin "$root\BKL051-F06-preflight-installato-DSG-Shared-20261204\riscontro.json" $preflightPin | ConvertFrom-Json
$subjectPin='3a8e3c275a9f63f0fbcda3f1952e90a6b3ccdd52ff916818edb814b871970fd3'
$candidate=Read-Pin "$stage\review-subject.json" $subjectPin | ConvertFrom-Json
if($historical.finding -cne 'ARB-APIOP-R4-001' -or $historical.historicalOperations.Count -ne 2 -or
   @($historical.historicalOperations|Where-Object {$_.capsuleMembersVerified -ne 312 -or $_.scientificAcceptance -ne $false}).Count -or
   $previous.productionPreflightPassed -ne $false -or
   $candidate.protocol -cne 'DSG_BKL051_F06_REVIEW_SUBJECT_V2'){
    throw 'Perimetro delle evidenze difforme.'
}
$state=Join-Path $gate 'state\active.json'
$reservationPin=(Get-FileHash -LiteralPath $state).Hash
$localPins=[ordered]@{}
foreach($item in ($candidate.launcherMembersSha256.PSObject.Properties|Sort-Object Name)){
    $file=Join-Path "$stage\launcher" $item.Name
    if ((Get-FileHash -LiteralPath $file).Hash -ine $item.Value){throw "Modulo launcher difforme: $($item.Name)"}
    $localPins[$item.Name]=$item.Value
}
if ($localPins.Count -ne 24){throw 'Il censimento dei moduli è cambiato.'}
$guardian=Read-Pin "$gate\CURRENT.json" 'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd' | ConvertFrom-Json
$coordinatorHash=(Get-FileHash -LiteralPath "$gate\coordinator.py").Hash.ToLowerInvariant()
if ($guardian.manifestSha256 -cne '61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150' -or
    $coordinatorHash -cne 'd09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335'){
    throw 'Il coordinatore installato non corrisponde al binding F06.'
}
if ($reservationPin -cne (Get-FileHash -LiteralPath $state).Hash){throw 'Registro cambiato durante la rilettura.'}
$r=[ordered]@{
  schema='BKL051_F06_ARB_R4_SCOPE_READBACK_V1'
  historicalCorrection=[ordered]@{finding=$historical.finding;reportSha256=$historicalPin;commonModuleSha256=$historical.installedCommonSha256;historicalCapsules=2}
  candidate=[ordered]@{subjectSha256=$subjectPin;previousRuntimeEvidenceSha256=$preflightPin;launcherMembers=$localPins}
  gate=[ordered]@{manifestSha256=$guardian.manifestSha256;coordinatorSha256=$coordinatorHash;activeUnchanged=$true}
  remaining=@('production trust','controlled camera and monitor acquisitions','PixInsight inventory and canonical R4 admission')
  productionPreflightPassed=$false
  admissionRequested=$false
  pixInsightStarted=$false
}
$f=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes(($r|ConvertTo-Json -Depth 9)+[char]10);$f.Write($data,0,$data.Length)}finally{$f.Dispose()}
