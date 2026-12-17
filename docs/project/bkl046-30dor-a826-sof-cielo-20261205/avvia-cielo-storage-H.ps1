param(
    [Parameter(Mandatory)][string]$Base,
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$Work,
    [Parameter(Mandatory)][string]$LauncherRoot
)
$ErrorActionPreference='Stop'
$Base=(Get-Item -LiteralPath $Base).FullName
$Package=(Get-Item -LiteralPath $Package).FullName
$workspaceRoot=(Get-Item -LiteralPath 'U:\coordinatore-r4-bkl046').FullName.TrimEnd('\')+'\'
$Work=[IO.Path]::GetFullPath($Work)
$localRoot=(Join-Path $env:LOCALAPPDATA 'DSG-A826-linux-reference').TrimEnd('\')+'\'
if (!$Package.StartsWith($workspaceRoot,[StringComparison]::OrdinalIgnoreCase) -or
    !$Work.StartsWith($localRoot,[StringComparison]::OrdinalIgnoreCase) -or
    (Test-Path -LiteralPath $Work)) {
    throw 'Usare il pacchetto archiviato su H e una nuova cartella di lavoro locale.'
}
$receipt=Get-Content -LiteralPath (Join-Path $Package 'consegna.json') -Raw | ConvertFrom-Json
$inputTar=Join-Path $Package 'ingressi.tar'
$seed=Join-Path $Package 'seed.iso'
if ($receipt.inputCount -ne 29 -or (Get-Item -LiteralPath $inputTar).Length -ne $receipt.inputTarBytes -or
    (Get-FileHash -LiteralPath $seed).Hash -ine $receipt.seedSha256) {
    throw 'Pacchetto del cielo difforme dal riscontro di consegna.'
}
if (Get-CimInstance Win32_Process -Filter "Name='qemu-system-x86_64.exe'" |
    Where-Object CommandLine -Like '*a826-scibasic-all*') {
    throw 'Il lotto che produce gli ingressi della ricetta è ancora attivo.'
}
$profilePath=Join-Path $LauncherRoot 'seleziona-memoria-cielo.ps1'
. ([scriptblock]::Create([IO.File]::ReadAllText($profilePath)))
$hostMemory=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
$limits=@{
    AvailableBytes=$hostMemory.AvailableBytes
    CommitLimit=$hostMemory.CommitLimit
    CommittedBytes=$hostMemory.CommittedBytes
}
$selection=Select-DsgSkyMemory @limits
$guestMiB=$selection.GuestMiB
Write-Host ($selection | ConvertTo-Json -Compress)
$swap=Join-Path $Package 'swap-cielo-48g.raw'
$scratch=Join-Path $Package 'scratch-cielo-18g.qcow2'
if ((Test-Path -LiteralPath $swap) -or (Test-Path -LiteralPath $scratch)) { throw 'Il disco swap del tentativo esiste già.' }
if ((Get-PSDrive U).Free -lt 66GB -or (Get-PSDrive C).Free -lt 2GB) {
    throw 'Spazio attualmente insufficiente per i dischi dedicati al guest.'
}
$q=Join-Path $Base 'msys64\ucrt64\bin'
New-Item -ItemType Directory -Path $Work | Out-Null
& "$q\qemu-img.exe" create -f raw $swap 48G
if ($LASTEXITCODE) {throw 'Creazione del disco swap non riuscita.'}
& "$q\qemu-img.exe" create -f qcow2 $scratch 18G
if ($LASTEXITCODE) {throw 'Creazione del disco di lavoro non riuscita.'}
& "$q\qemu-img.exe" create -f qcow2 -F qcow2 -b "$Base\reference-overlay.qcow2" "$Work\boot.qcow2"
if ($LASTEXITCODE) {throw 'Creazione del disco di avvio non riuscita.'}
$options=@(
    '-accel','tcg','-m',"$guestMiB",'-smp','3','-display','none','-monitor','none','-no-reboot'
    '-drive',"file=$Work\boot.qcow2,if=none,id=os,format=qcow2"
    '-device','virtio-blk-pci,drive=os,bootindex=1'
    '-drive',"file=$inputTar,if=none,id=source,format=raw,readonly=on"
    '-device','virtio-blk-pci,drive=source,serial=DSGA826SKYSRC'
    '-drive',"file=$scratch,if=none,id=scratch,format=qcow2"
    '-device','virtio-blk-pci,drive=scratch,serial=DSGA826SKYWORK'
    '-drive',"file=$swap,if=none,id=swap,format=raw"
    '-device','virtio-blk-pci,drive=swap,serial=DSGA826SKYSWAP'
    '-drive',"file=$seed,media=cdrom,format=raw,readonly=on"
    '-chardev',"file,id=serial,path=$Work\serial.log",'-serial','chardev:serial'
    '-nic','user,model=virtio-net-pci,restrict=on'
)
& "$q\qemu-system-x86_64.exe" @options
if ($LASTEXITCODE) {throw "QEMU terminato con exit $LASTEXITCODE."}
