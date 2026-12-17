param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$nominal=Get-Content -Raw -LiteralPath (Join-Path $Root 'nominale-riletto.txt')|ConvertFrom-Json
$recovery=Get-Content -Raw -LiteralPath (Join-Path $Root 'recupero.json')|ConvertFrom-Json
$github=Get-Content -Raw -LiteralPath (Join-Path $Root 'attestazione.json')|ConvertFrom-Json
$plan=Get-Content -Raw -LiteralPath (Join-Path $Root 'plan-only.json')|ConvertFrom-Json
$subject=(Get-FileHash -LiteralPath (Join-Path $Root 'subject.json')).Hash.ToLowerInvariant()
$trust=(Get-FileHash -LiteralPath (Join-Path $Root 'trust-candidato.json')).Hash.ToLowerInvariant()
$roles='arb','rq','deployment','operator'
if($nominal.host -ne 'DSG-SHARED' -or $nominal.status -ne 'PASSED' -or
   $nominal.phases.Count -ne 8 -or !$nominal.cleanupVerified -or !$nominal.productionServicesUnchanged -or
   $nominal.admissionRequested -or $nominal.pixInsightStarted -or $nominal.error){
    throw 'Ricevuta nominale difforme'
}
if($nominal.authorityReadback.stateCalls -ne 0 -or !$nominal.authorityReadback.bridgeVerified -or
   !$nominal.authorityReadback.crossRoleRefused -or !$nominal.authorityReadback.alteredGrantRefused -or
   $nominal.authorityReadback.subjectSha256 -cne $subject -or $nominal.authorityReadback.trustSha256 -eq $trust){
    throw 'Vincolo nominale difforme'
}
foreach($role in $roles){
    $phases=@($nominal.phases|Where-Object role -eq $role)
    if($phases.Count -ne 2 -or (($phases.phase|Sort-Object) -join ',') -ne 'enroll,sign' -or
       @($phases|Where-Object {$_.start -ne 0 -or $_.exit -ne 0 -or $_.serviceExit -ne 0}).Count){
        throw "Fase non verificata: $role"
    }
    $value=$nominal.receiptHashes.$role
    if($value -notmatch '^[a-f0-9]{64}$' -or $value -ine $nominal.authorityReadback.receiptHashes.$role){
        throw "Impronta incoerente: $role"
    }
}
if($recovery.status -ne 'PASSED' -or $recovery.checks.Count -ne 3 -or
   @($recovery.checks|Where-Object {$_.serviceStartsDuringRecovery -ne 0 -or !$_.replicaPreserved}).Count -or
   $recovery.admissionRequested -or $recovery.pixInsightStarted){
    throw 'Recuperi difformi'
}
if($plan.mode -ne 'plan' -or $plan.sources -ne 18 -or $plan.scmChanged -or
   $github.schema -ne 'ZTF_ORIENTATION_GITHUB_OBSERVATION_V1' -or $github.subjectSha256 -cne $subject -or
   $github.trustSha256 -cne $trust -or @($github.matches).Count){
    throw 'Preflight o osservazione GitHub difformi'
}
[ordered]@{
  schema='BKL046_R3_FIXTURE_AND_PRODUCTION_BOUNDARY_V1'
  nominalFixtureReportedPassed=$true
  nominalFixturePhases=$nominal.phases.Count
  nominalFixtureTrustSha256=$nominal.authorityReadback.trustSha256
  candidateTrustSha256=$trust
  subjectSha256=$subject
  recoveryCheckpoints=$recovery.checks.checkpoint
  planSources=$plan.sources
  inspectedGithubComments=$github.checkedComments
  matchingOwnerAttestations=0
  productionReceiptsVerified=$false
  admissionRequested=$false
  pixInsightStarted=$false
} | ConvertTo-Json -Depth 4