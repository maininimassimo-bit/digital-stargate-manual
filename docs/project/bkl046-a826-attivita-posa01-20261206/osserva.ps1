[CmdletBinding()]
param([string]$Root,[string]$Output)
$ErrorActionPreference='Stop'
$package=Join-Path $Root 'BKL046-30Dor-A826-scipost-ingressi-20261205\pacchetto-posa-01'
$serial=Join-Path $env:LOCALAPPDATA 'DSG-A826-linux-reference\a826-scipost-pose01\serial.log'
$expectedStart=[DateTimeOffset]::Parse('2026-12-05T17:16:15.6782703+01:00').UtcDateTime
$names=@('scratch-scipost-40g.qcow2','swap-scipost-48g.raw','risultati-scipost-32g.raw')
$rows=[Collections.Generic.List[object]]::new()
for($i=0;$i -lt 7;$i++){
    $process=Get-Process -Id 8916 -ErrorAction SilentlyContinue
    if(!$process -or [math]::Abs(($process.StartTime.ToUniversalTime()-$expectedStart).Ticks) -gt 100){break}
    $io=Get-CimInstance Win32_Process -Filter 'ProcessId=8916'
    if(!$io -or [math]::Abs(($io.CreationDate.ToUniversalTime()-$expectedStart).Ticks) -gt 100){break}
    $memory=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    $disks=[ordered]@{}
    foreach($name in $names){
        $item=Get-Item -LiteralPath (Join-Path $package $name)
        $disks[$name]=[ordered]@{ length=[long]$item.Length; lastWriteUtc=$item.LastWriteTimeUtc.ToString('o') }
    }
    $rows.Add([ordered]@{
        sampleUtc=[datetime]::UtcNow.ToString('o'); cpuSeconds=$process.CPU
        readTransferBytes=[long]$io.ReadTransferCount; writeTransferBytes=[long]$io.WriteTransferCount
        workingSetBytes=[long]$io.WorkingSetSize; privatePagesBytes=[long]$io.PrivatePageCount
        windowsAvailableBytes=[long]$memory.AvailableBytes
        windowsAvailableCommitBytes=([long]$memory.CommitLimit-[long]$memory.CommittedBytes)
        windowsPagesInputPerSecond=[long]$memory.PagesInputPersec
        windowsPagesOutputPerSecond=[long]$memory.PagesOutputPersec
        disks=$disks
    })
    if($i -lt 6){Start-Sleep -Seconds 8}
}
$markers=@(Get-Content -LiteralPath $serial | Where-Object { $_ -match '^DSG_SCIPOST_' })
$process=Get-Process -Id 8916 -ErrorAction SilentlyContinue
$live=[bool]($process -and [math]::Abs(($process.StartTime.ToUniversalTime()-$expectedStart).Ticks) -le 100)
$summary=$null
if($rows.Count -ge 2){
    $a=$rows[0];$b=$rows[$rows.Count-1]
    $summary=[ordered]@{
        wallSeconds=([datetime]$b.sampleUtc-[datetime]$a.sampleUtc).TotalSeconds
        cpuSeconds=$b.cpuSeconds-$a.cpuSeconds
        readTransferBytes=$b.readTransferBytes-$a.readTransferBytes
        writeTransferBytes=$b.writeTransferBytes-$a.writeTransferBytes
        scratchLogicalGrowthBytes=$b.disks[$names[0]].length-$a.disks[$names[0]].length
        scratchLastWriteChanged=($a.disks[$names[0]].lastWriteUtc -ne $b.disks[$names[0]].lastWriteUtc)
        swapLastWriteChanged=($a.disks[$names[1]].lastWriteUtc -ne $b.disks[$names[1]].lastWriteUtc)
        outputLastWriteChanged=($a.disks[$names[2]].lastWriteUtc -ne $b.disks[$names[2]].lastWriteUtc)
    }
}
$report=[ordered]@{
    schema='BKL046_A826_SCIPOST_HOST_IO_ACTIVITY_V1';environment='DSG-Shared';qemuPid=8916
    expectedCreationUtc=$expectedStart.ToString('o');activeAtEnd=$live;summary=$summary
    terminalMarkers=$markers;scope='Windows process I/O and metadata; not guest resource counters or science completion';samples=$rows
}
$json=$report|ConvertTo-Json -Depth 9
$data=[Text.Encoding]::UTF8.GetBytes($json+[char]10)
$f=[IO.File]::Open($Output,'CreateNew','Write','None')
try{$f.Write($data,0,$data.Length)}finally{$f.Dispose()}
[ordered]@{live=$live;sampleCount=$rows.Count;summary=$summary;markers=$markers}|ConvertTo-Json -Depth 5 -Compress
