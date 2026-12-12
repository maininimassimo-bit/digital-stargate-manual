param(
    [Parameter(Mandatory)][string]$Root,
    [Parameter(Mandatory)][string]$Work,
    [Parameter(Mandatory)][string]$Archive
)
$ErrorActionPreference='Stop'
$q = Join-Path $Root 'msys64\ucrt64\bin'
$inputTar = Join-Path $Archive 'ingressi.tar'
$described = [IO.File]::ReadAllText((Join-Path $Work 'inputs.json')) | ConvertFrom-Json
if ((Get-Item -LiteralPath $inputTar).Length -ne $described.tarBytes) { throw 'Input TAR size differs' }
if (Test-Path -LiteralPath (Join-Path $Work 'serial.log')) { throw 'This run already has a console log' }
$qemuOptions=@(
    '-accel','tcg','-m','5120','-smp','3','-display','none','-monitor','none','-no-reboot'
    '-drive',"file=$Work\boot.qcow2,if=none,id=os,format=qcow2"
    '-device','virtio-blk-pci,drive=os,bootindex=1'
    '-drive',"file=$inputTar,if=none,id=source,format=raw,readonly=on"
    '-device','virtio-blk-pci,drive=source,serial=DSGA826SRC'
    '-drive',"file=$Work\scratch.qcow2,if=none,id=scratch,format=qcow2"
    '-device','virtio-blk-pci,drive=scratch,serial=DSGA826SCRATCH'
    '-drive',"file=$Work\slots.raw,if=none,id=result,format=raw"
    '-device','virtio-blk-pci,drive=result,serial=DSGA826RESULT'
    '-drive',"file=$Work\seed.iso,media=cdrom,format=raw,readonly=on"
    '-chardev',"file,id=serial,path=$Work\serial.log",'-serial','chardev:serial'
    '-nic','user,model=virtio-net-pci,restrict=on'
)
& "$q\qemu-system-x86_64.exe" @qemuOptions
if ($LASTEXITCODE) {throw "QEMU failed with exit $LASTEXITCODE"}