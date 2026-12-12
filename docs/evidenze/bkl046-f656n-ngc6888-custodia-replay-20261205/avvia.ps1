param(
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{64}$')][string]$ExpectedSeedSha256,
    [switch]$PlanOnly
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'Host inatteso.'}
$lab='O:\BKL046-CALACS-Linux-lab-v1'
$files=[ordered]@{
  qemu=@('qemu\qemu-system-x86_64.exe','a930e028f93d0fa47e4d58bdad2432f7466dc2b6af0ae376f77ef7a298ffdd02')
  qemuImg=@('qemu\qemu-img.exe','6d484fd8cd6e90150772529160347a52a8f48eb50f132acc1228d8a4e7bd2d75')
  kernel=@('kernel\boot\vmlinuz-6.1.0-56-cloud-amd64','51349501a3d1ff83836437d2b365fd2d57f2feb8642d315e5181dec23d4c3275')
  initrd=@('kernel\boot\initrd.img-6.1.0-56-cloud-amd64','115c80d537864fbf0c26cea4e56cfc944927b8dca67451883a7e2a0c8342e34f')
  baseImage=@('debian-12-genericcloud-amd64.qcow2','b94ebc662796cbd4fd1f5053ce63b59ebc56e034f8f550689713c0cae493310e')
}
$verified=@{}
foreach($key in $files.Keys){
  $file,$expected=$files[$key]
  $path=Join-Path $lab $file
  if((Get-FileHash -LiteralPath $path).Hash -ine $expected){throw "File runtime difforme. $key"}
  $verified[$key]=$path
}
$seed=Join-Path $PSScriptRoot 'ngc6888-f656n-seed.iso'
$receipt=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'seed-riscontro.json') -Raw | ConvertFrom-Json
if($receipt.isoSha256 -cne $ExpectedSeedSha256 -or $receipt.readbackAll -ne $true -or
   (Get-Item -LiteralPath $seed).Length -ne $receipt.isoBytes -or
   (Get-FileHash -LiteralPath $seed).Hash -ine $ExpectedSeedSha256){throw 'ISO difforme.'}
function Read-Capacity {
    $os=Get-CimInstance Win32_OperatingSystem
    $mem=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    $commit=[int64]$mem.CommitLimit-[int64]$mem.CommittedBytes
    [pscustomobject]@{
        freeRamBytes=[int64]$os.FreePhysicalMemory*1024
        freeCommitBytes=$commit
        freeLocalBytes=[IO.DriveInfo]::new('C:\').AvailableFreeSpace
        activeGuests=@(Get-Process -Name 'qemu-system-x86_64' -ErrorAction SilentlyContinue).Count
    }
}
function Require-Capacity($state){
    if($state.activeGuests -ne 0 -or $state.freeRamBytes -lt 8GB -or
       $state.freeCommitBytes -lt 7500MB -or $state.freeLocalBytes -lt 24GB){
        throw 'Risorse insufficienti o guest QEMU concorrente.'
    }
}
$state=Read-Capacity
if($PlanOnly){
    [ordered]@{iso=$receipt.isoSha256;filesVerified=$verified.Count;capacity=$state;executed=$false} | ConvertTo-Json -Depth 4 -Compress
    return
}
Require-Capacity $state
# Exclusive creation avoids dual launches of this replay without changing other queues.
$local=Join-Path $env:LOCALAPPDATA 'DSG-NGC6888-f656n-replay'
$null=New-Item -ItemType Directory -Path $local
$copy=Join-Path $local 'seed.iso'
[IO.File]::Copy($seed,$copy,$false)
if((Get-FileHash -LiteralPath $copy).Hash -ine $ExpectedSeedSha256){throw 'Copia locale difforme.'}
$guest=Join-Path $local 'guest.qcow2'
& $verified.qemuImg create -f qcow2 -F qcow2 -b $verified.baseImage $guest 20G
if($LASTEXITCODE -ne 0){throw 'Creazione del disco guest non riuscita.'}
$raw=Join-Path $local 'result.raw'
$s=[IO.File]::Open($raw,'CreateNew','Write','None')
try{$s.SetLength(64MB)}finally{$s.Dispose()}
Require-Capacity (Read-Capacity)
Push-Location -LiteralPath $local
try{
    $opts=@(
        '-machine','q35','-accel','tcg,thread=multi','-cpu','max','-smp','1','-m','6144'
        '-display','none','-monitor','none','-serial','file:serial.log','-no-reboot'
        '-kernel',$verified.kernel,'-initrd',$verified.initrd
        '-append','root=/dev/vda1 rw console=ttyS0 ds=nocloud network-config=disabled systemd.mask=systemd-networkd-wait-online.service'
        '-drive','file=guest.qcow2,if=none,id=os,format=qcow2','-device','virtio-blk-pci,drive=os,bootindex=1'
        '-drive','file=result.raw,if=none,id=out,format=raw','-device','virtio-blk-pci,drive=out,serial=DRIZRESULT'
        '-drive','file=seed.iso,if=none,id=seed,format=raw,readonly=on','-device','virtio-blk-pci,drive=seed,serial=DRIZINPUT'
        '-nic','none'
    )
    & $verified.qemu @opts
    $qemuExit=$LASTEXITCODE
}finally{Pop-Location}
$out=Join-Path $PSScriptRoot 'esito-native'
& $Python -I -S -B (Join-Path $PSScriptRoot 'leggi-esito.py') $raw $out
$readerExit=$LASTEXITCODE
if(Test-Path -LiteralPath $out){
    [IO.File]::Copy((Join-Path $local 'serial.log'),(Join-Path $out 'serial.log'),$false)
}
if($qemuExit -ne 0 -or $readerExit -ne 0){throw 'Esito guest incompleto.'}
$j=Get-Content -LiteralPath (Join-Path $out 'esito-guest.json') -Raw | ConvertFrom-Json
if($j.guestExit -ne 0 -or $j.nativeExecutionVerified -ne $true -or
   @($j.runs.psobject.Properties).Count -lt 4){throw 'Uno o più rami del replay sono incompleti.'}
$j | Select-Object guestExit,nativeExecutionVerified,scientificClosure,runs | ConvertTo-Json -Depth 6
