$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'Host inatteso'}
$repo='maininimassimo-bit/digital-stargate-manual'
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$active=Join-Path $state 'active.json'
$first=(Get-FileHash -LiteralPath $active).Hash
$lease=Get-Content -LiteralPath $active -Raw | ConvertFrom-Json
$oldReceipt=Test-Path -LiteralPath (Join-Path $state ($lease.reservation+'-released.json')) -PathType Leaf
$pi=@(Get-Process -Name PixInsight -ErrorAction SilentlyContinue | Sort-Object Id | ForEach-Object {
  [ordered]@{pid=$_.Id;session=$_.SessionId;createdUtc=$_.StartTime.ToUniversalTime().ToString('o')}
})
$ids=@(Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -match '^USB\\VID_1618&PID_(6952|6953)'} |
  Sort-Object InstanceId | Select-Object -ExpandProperty InstanceId)
$issuer=(Get-Service -Name DSGMarsPjsrIssuer).Status.ToString()
$prs=foreach($n in 648,659){
  $raw=gh api "repos/$repo/issues/$n/comments?per_page=100" --paginate --slurp
  if($LASTEXITCODE){throw "Commenti PR $n non leggibili"}
  $comments=@(ConvertFrom-Json -InputObject ($raw -join [Environment]::NewLine) | ForEach-Object {$_} | ForEach-Object {$_})
  $reservation=@($comments | Where-Object {$_.body -match [regex]::Escape($lease.reservation)} | Select-Object -ExpandProperty id)
  $trust=@($comments | Where-Object {$_.body -match 'BKL046_MARS_V12_TRANSITION_TRUST_V1|CAL-SERIES-04'} | Select-Object -ExpandProperty id)
  [ordered]@{pr=$n;total=$comments.Count;matchesForExactReservation=$reservation;matchesForTrustMarkers=$trust}
}
$second=(Get-FileHash -LiteralPath $active).Hash
if($first -cne $second){throw 'Il record attivo è cambiato durante la rilettura'}
[ordered]@{
  schema='BKL051_F06_VM_ADMISSION_PREREQUISITES_READBACK_V1'
  computer=$env:COMPUTERNAME
  activeReservation=[ordered]@{id=$lease.reservation;milestone=$lease.milestone;operation=$lease.operation;releaseReceiptPresent=$oldReceipt;sha256=$first}
  pixInsight=$pi
  issuer=$issuer
  physicalQhyPnP=$ids
  authorizationCommentScan=@($prs)
  commentScanCoversIssuesCommentsOnly=$true
  admissionRequested=$false
} | ConvertTo-Json -Depth 7
