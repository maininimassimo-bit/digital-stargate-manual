param([Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$reservation='fe07f35f-ab77-430a-87b7-a529f2187768'
$active=Join-Path $state 'active.json'
$acquired=Join-Path $state "$reservation-acquired.json"
$original=Join-Path $state "$reservation-original.json"
$released=Join-Path $state "$reservation-released.json"
$hash1=(Get-FileHash -LiteralPath $active).Hash
$originalHash=(Get-FileHash -LiteralPath $original).Hash
$lease=Get-Content -Raw -LiteralPath $active | ConvertFrom-Json
$parent=Get-Content -Raw -LiteralPath $original | ConvertFrom-Json
if($lease.reservation -cne $reservation -or $lease.milestone -cne 'BKL-046' -or
   $hash1 -cne (Get-FileHash -LiteralPath $acquired).Hash -or $parent.pid -le 0 -or $parent.callerPid -le 0){
    throw 'La prenotazione corrente e diversa'
}
$children=@(Get-CimInstance Win32_Process -Filter "ParentProcessId=$([int]$parent.pid) AND Name='PixInsight.exe'")
$bound=@($children | Where-Object { $_.CreationDate.ToFileTimeUtc() -gt [long]$parent.creationFiletime })
$observed=@(Get-CimInstance Win32_Process -Filter "ProcessId=$([int]$parent.pid) OR ProcessId=$([int]$parent.callerPid) OR ProcessId=$([int]$lease.coordinatorPid)")
$c=$observed | Where-Object ProcessId -eq $parent.callerPid
$pidCreatedAfterBoundParent=$null -ne $c -and $c.CreationDate.ToFileTimeUtc() -gt [long]$parent.creationFiletime
$parentAbsent=0 -eq @($observed | Where-Object ProcessId -eq $parent.pid).Count
$guardianAbsent=0 -eq @($observed | Where-Object ProcessId -eq $lease.coordinatorPid).Count
$issuer=(Get-Service -Name 'DSGMarsPjsrIssuer').Status.ToString()
$receiptPresent=Test-Path -LiteralPath $released
if($hash1 -cne (Get-FileHash -LiteralPath $active).Hash -or
   $originalHash -cne (Get-FileHash -LiteralPath $original).Hash -or
   $receiptPresent -ne (Test-Path -LiteralPath $released)){
    throw 'Registro mutato durante la rilettura'
}
$result=[ordered]@{
  schema='BKL046_MARS_R4_BOUND_PROCESS_READBACK_V1'
  reservation=$reservation
  activeMatchesAcquired=$true
  originalParentPidMissing=$parentAbsent
  recordedCallerPidNowBelongsToLaterProcess=$pidCreatedAfterBoundParent
  guardianPidMissing=$guardianAbsent
  livePixInsightWithRecordedParentPid=$bound.Count
  pixInsightSessionIds=@($bound.SessionId | Sort-Object -Unique)
  issuerState=$issuer
  authenticReleaseFilePresent=$receiptPresent
  canonicalRecordsStable=$true
  sourceAdmissionRequested=$false
}
$bytes=[Text.Encoding]::UTF8.GetBytes(($result | ConvertTo-Json -Depth 4)+[char]10)
$stream=[IO.File]::Open($Output,'CreateNew','Write','None')
try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
