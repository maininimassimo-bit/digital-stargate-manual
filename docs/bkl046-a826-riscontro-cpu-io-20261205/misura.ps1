param([Parameter(Mandatory)][string]$LaunchRecord,[Parameter(Mandatory)][string]$Serial,
      [Parameter(Mandatory)][string]$Output,[ValidateRange(1,45)][int]$Seconds=20)
$ErrorActionPreference='Stop'
$reference=Get-Content -Raw -LiteralPath $LaunchRecord | ConvertFrom-Json -DateKind String
$pidObserved=[int]$reference.qemuPid
$start=[datetimeoffset]::Parse($reference.qemuStartUtc).UtcDateTime
function Read-Observation {
    $q=Get-Process -Id $pidObserved -ErrorAction Stop
    if([Math]::Abs(($q.StartTime.ToUniversalTime()-$start).Ticks) -gt 100){throw 'Identita guest differente'}
    $c=Get-CimInstance Win32_Process -Filter "ProcessId=$pidObserved"
    if(!$c){throw 'Contatori di processo non disponibili'}
    $memory=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    $threads=@{}
    foreach($thread in $q.Threads){
        try{$threads[$thread.Id]=$thread.TotalProcessorTime.TotalSeconds}catch [InvalidOperationException]{}
    }
    [pscustomobject]@{
      utc=[datetime]::UtcNow
      cpu=[double]$q.CPU
      threads=$threads
      read=[long]$c.ReadTransferCount
      written=[long]$c.WriteTransferCount
      available=[long]$memory.AvailableBytes
      commit=[long]$memory.CommitLimit-[long]$memory.CommittedBytes
      guestLogLength=(Get-Item -LiteralPath $Serial).Length
    }
}
$first=Read-Observation
Start-Sleep -Seconds $Seconds
$last=Read-Observation
$wall=($last.utc-$first.utc).TotalSeconds
$deltas=@(foreach($id in $first.threads.Keys){if($last.threads.ContainsKey($id)){$last.threads[$id]-$first.threads[$id]}})
$result=[ordered]@{
  schema='BKL046_A826_LIVE_RESOURCE_OBSERVATION_V1'
  processIdentityVerified=$true
  elapsedSampleSeconds=[math]::Round($wall,3)
  cpuSecondsDelta=[math]::Round($last.cpu-$first.cpu,3)
  mostActiveThreadCpuSecondsDelta=[math]::Round(($deltas | Measure-Object -Maximum).Maximum,3)
  processReadBytesDelta=$last.read-$first.read
  processWriteBytesDelta=$last.written-$first.written
  guestSerialByteDelta=$last.guestLogLength-$first.guestLogLength
  guestStartMarkerSeen=[bool](Select-String -Quiet -LiteralPath $Serial -Pattern '^DSG_SKY_BEGIN$')
  guestTerminalMarkerSeen=[bool](Select-String -Quiet -LiteralPath $Serial -Pattern '^(DSG_SKY_OK|DSG_SKY_ABORT\b)')
  availableMemoryBytesAfter=$last.available
  availableCommitBytesAfter=$last.commit
  historicalRecipeSeconds=436
  historicalPipelineVersion='1.6.1'
  currentGuestPipelineVersion='2.8.7'
  inGuestRecipeStageVerified=$false
}
$bytes=[Text.Encoding]::UTF8.GetBytes(($result | ConvertTo-Json -Depth 4)+[char]10)
$stream=[IO.File]::Open($Output,'CreateNew','Write','None')
try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
