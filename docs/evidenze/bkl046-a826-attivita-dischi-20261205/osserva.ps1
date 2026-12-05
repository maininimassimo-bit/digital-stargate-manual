param([Parameter(Mandatory)][string]$Project,[Parameter(Mandatory)][string]$Serial,
      [Parameter(Mandatory)][string]$Output)
$ErrorActionPreference='Stop'
$recordPath=Join-Path $Project 'avvio-completo-verificato.json'
$record=Get-Content -Raw -LiteralPath $recordPath|ConvertFrom-Json -DateKind String
$start=[datetimeoffset]::Parse($record.qemuStartUtc).UtcDateTime
$guestPid=[int]$record.qemuPid
$pkg=Join-Path $Project 'pacchetto-completo'

function Observe {
    $q=Get-Process -Id $guestPid
    if([math]::Abs(($q.StartTime.ToUniversalTime()-$start).Ticks) -gt 100){throw 'Identità del guest difforme.'}
    $p=Get-CimInstance Win32_Process -Filter "ProcessId=$guestPid"
    if(!$p){throw 'Contatori del guest non disponibili.'}
    $disk=@(foreach($name in 'scratch-cielo-18g.qcow2','swap-cielo-48g.raw'){
        $item=Get-Item -LiteralPath (Join-Path $pkg $name)
        [ordered]@{name=$name;logicalBytes=$item.Length;lastWriteUtc=$item.LastWriteTimeUtc.ToString('o')}
    })
    $log=Get-Item -LiteralPath $Serial
    [ordered]@{utc=[datetime]::UtcNow.ToString('o');cpuSeconds=$q.CPU;processReadBytes=$p.ReadTransferCount
        processWriteBytes=$p.WriteTransferCount;workingSetBytes=$p.WorkingSetSize;privateBytes=$p.PrivatePageCount
        disk=$disk;serialBytes=$log.Length}
}
$first=Observe
Start-Sleep -Seconds 15
$middle=Observe
Start-Sleep -Seconds 15
$last=Observe
$report=[ordered]@{
  schema='BKL046_A826_LIVE_RESOURCE_PROGRESS_20261205_V1'
  processIdentityVerified=$true
  launchReceiptSha256=(Get-FileHash -LiteralPath $recordPath).Hash.ToLowerInvariant()
  snapshots=@($first,$middle,$last)
  elapsedSeconds=[math]::Round(([datetime]$last.utc-[datetime]$first.utc).TotalSeconds,3)
  cpuSecondsDelta=[math]::Round($last.cpuSeconds-$first.cpuSeconds,3)
  readBytesDelta=[int64]$last.processReadBytes-[int64]$first.processReadBytes
  writeBytesDelta=[int64]$last.processWriteBytes-[int64]$first.processWriteBytes
  diskLastWriteChanges=@(for($i=0;$i -lt 2;$i++){if($first.disk[$i].lastWriteUtc -cne $last.disk[$i].lastWriteUtc){$last.disk[$i].name}})
  guestStartMarkerSeen=[bool](Select-String -Quiet -LiteralPath $Serial -Pattern '^DSG_SKY_BEGIN$')
  guestTerminalMarkerSeen=[bool](Select-String -Quiet -LiteralPath $Serial -Pattern '^(DSG_SKY_OK|DSG_SKY_ABORT\b)')
  internalStageVerified=$false
}
$bytes=[Text.Encoding]::UTF8.GetBytes(($report|ConvertTo-Json -Depth 9)+[char]10)
$stream=[IO.File]::Open($Output,'CreateNew','Write','None')
try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
[pscustomobject]$report|Select-Object elapsedSeconds,cpuSecondsDelta,readBytesDelta,writeBytesDelta,diskLastWriteChanges,guestTerminalMarkerSeen | ConvertTo-Json -Compress
