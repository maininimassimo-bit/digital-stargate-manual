
param([string]$Nonce,[string]$Result)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED' -or $Nonce -cnotmatch '^[a-f0-9]{24}$'){throw 'Replica inattesa'}
$root='O:\BKL046-R3-QtReplica-'+$Nonce
$state=Join-Path $root 'state'
$terminalPath=Join-Path $root 'service-out\terminal.json'
$activePath=Join-Path $state 'active.json'
$terminal=$null
$active=$null
if([IO.File]::Exists($terminalPath)){$terminal=[IO.File]::ReadAllText($terminalPath)|ConvertFrom-Json}
if([IO.File]::Exists($activePath)){$active=[IO.File]::ReadAllText($activePath)|ConvertFrom-Json}
if($terminal -and $terminal.nonce -cne $Nonce){throw 'Identita terminale difforme'}
$id=$active.reservation
$files=@()
$exitObserved=$null
$released=$null
if($id){
  if($id -cnotmatch '^[a-f0-9-]{36}$'){throw 'Identita record non valida'}
  $work=Join-Path $root $id
  $exitObserved=[IO.File]::Exists((Join-Path $work 'orientation-exit-release.json'))
  $released=[IO.File]::Exists((Join-Path $state "$id-released.json"))
  foreach($p in $activePath,"$state\$id-acquired.json","$state\$id-original.json","$work\orientation-close-observation.json","$work\orientation-original-window.png",$terminalPath){
    if([IO.File]::Exists($p)){
      $files+=@{name=[IO.Path]::GetFileName($p);bytes=([IO.FileInfo]::new($p)).Length;sha256=(Get-FileHash -LiteralPath $p).Hash}
    }
  }
}
$events=@('issue_enter','observer_enter','observer_return','verify_enter','pin_enter','node_enter','node_time_refused','node_other_refused','node_pass','issue_pass','fixture_expiry_delay_begin','fixture_expiry_delay_end')
$marks=@()
$last=-1
foreach($row in @($terminal.timing | Where-Object { $null -ne $_ })){
 if($row.Count -ne 4 -or $row[0] -notin 0,1,2 -or $row[1] -notin 0,1,2 -or $row[2] -cnotin $events -or $row[3] -lt $last){throw 'Telemetria difforme'}
 $last=$row[3]
 $marks+=,[object[]]@($row)
}
if($marks.Count -gt 48){throw 'Telemetria troppo lunga'}
[ordered]@{
  nonce=$Nonce;reservation=$id;outcome=$terminal.outcome;reason=$terminal.reason
  elapsed=$marks;activePresent=($null -ne $active);exitProofPresent=$exitObserved;releaseReceiptPresent=$released
  files=$files;servicesRemaining=@(Get-Service -Name 'DSGZtfR3*').Count
  pixInsightRunning=@(Get-Process PixInsight -ErrorAction SilentlyContinue).Count
}|ConvertTo-Json -Depth 7|Out-File -LiteralPath $Result -Encoding UTF8 -NoClobber
