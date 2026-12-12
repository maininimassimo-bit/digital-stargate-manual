param(
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$Binding,
    [Parameter(Mandatory)][string]$Work,
    [switch]$Launch
)
$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') { throw 'Eseguire su DSG-Shared.' }
$project = (Get-Item -LiteralPath 'U:\coordinatore-r4-bkl046').FullName.TrimEnd('\')
$local = Join-Path $env:LOCALAPPDATA 'DSG-A826-linux-reference'
$Package = (Get-Item -LiteralPath $Package).FullName
$Binding = (Get-Item -LiteralPath $Binding).FullName
$Work = [IO.Path]::GetFullPath($Work)
foreach ($p in $Package, $Binding) {
    if (!$p.StartsWith($project + '\', [StringComparison]::OrdinalIgnoreCase) -or
        ($p -match '[,\r\n]')) { throw 'Ingressi fuori dallo storage H del progetto.' }
}
if (!$Work.StartsWith($local + '\', [StringComparison]::OrdinalIgnoreCase) -or
    ($Work -match '[,\r\n]') -or (Test-Path -LiteralPath $Work)) {
    throw 'La directory di lavoro locale deve essere nuova.'
}
$seed = Join-Path $Package 'seed.iso'
$inputTar = Join-Path $Package 'ingressi.tar'
$deliveryPath = Join-Path $Package 'consegna.json'
$delivery = Get-Content -Raw -LiteralPath $deliveryPath | ConvertFrom-Json
$seedProof = Get-Content -Raw -LiteralPath (Join-Path $Package 'seed-verificato.json') | ConvertFrom-Json
$proof = Get-Content -Raw -LiteralPath $Binding | ConvertFrom-Json
$pose = @($proof.stages | Where-Object stage -CEQ $delivery.stage)
if ($pose.Count -ne 1 -or -not $pose[0].readyForControlledScipost -or
    $pose[0].missingIfus.Count -ne 0 -or $pose[0].products.PSObject.Properties.Name.Count -ne 24 -or
    -not $proof.sky.'SKY_LINES.fits' -or -not $proof.sky.'SKY_CONTINUUM.fits' -or
    (Get-FileHash -LiteralPath $Binding).Hash -ine $delivery.authoritySha256) {
    throw 'Pausa scientifica. La posa e il cielo non risultano qualificati per il confronto.'
}
if ($seedProof.stage -cne $delivery.stage -or -not $seedProof.allIsoMembersReread -or
    $seedProof.verifiedTransferMemberCount -ne 32 -or $delivery.inputOrder.Count -ne 32 -or
    (Get-Item -LiteralPath $seed).Length -ne $seedProof.seedBytes -or
    (Get-FileHash -LiteralPath $seed).Hash -ine $seedProof.seedSha256 -or
    (Get-FileHash -LiteralPath $deliveryPath).Hash -ine $seedProof.deliverySha256 -or
    (Get-Item -LiteralPath $inputTar).Length -ne $delivery.transfer.bytes -or
    [long]$delivery.transfer.bytes -le 0 -or [long]$delivery.transfer.bytes -gt 16GB) {
    throw 'Pacchetto o ISO difformi dalla ricevuta.'
}
$disks = [ordered]@{
    scratch = Join-Path $Package 'scratch-scipost-40g.qcow2'
    swap = Join-Path $Package 'swap-scipost-48g.raw'
    output = Join-Path $Package 'risultati-scipost-32g.raw'
}
foreach ($p in $disks.Values) {
    if (Test-Path -LiteralPath $p) { throw 'Esiste già un disco del tentativo.' }
}
if (-not $Launch) {
    [ordered]@{stage=$delivery.stage; packageVerified=$true; guestStarted=$false} |
        ConvertTo-Json -Compress
    return
}
if ((Get-PSDrive U).Free -lt 120GB -or (Get-PSDrive C).Free -lt 2GB) {
    throw 'Spazio libero insufficiente in H o C.'
}
if (Get-CimInstance Win32_Process -Filter "Name='qemu-system-x86_64.exe'" |
    Where-Object CommandLine -Like '*DSGA826PSTOUT*') {
    throw 'Una post-elaborazione A826 è già attiva.'
}
$mem = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
$freeCommit = [long]$mem.CommitLimit - [long]$mem.CommittedBytes
$guestMiB = 0
foreach ($candidate in 7680,6656,6144,5632,5120) {
    if ($mem.AvailableBytes -ge $candidate * 1MB + 1GB -and $freeCommit -ge $candidate * 1MB + 1536MB) {
        $guestMiB = $candidate
        break
    }
}
if (-not $guestMiB) { throw 'Margine di RAM o commit insufficiente per avviare il guest.' }
$q = Join-Path $local 'msys64\ucrt64\bin'
$img = Join-Path $q 'qemu-img.exe'
$boot = Join-Path $Work 'boot.qcow2'
$backing = Join-Path $local 'reference-overlay.qcow2'
$null = Get-Item -LiteralPath $img,$backing,(Join-Path $q 'qemu-system-x86_64.exe')
$null = New-Item -ItemType Directory -Path $Work
function New-QemuDisk([string[]]$Arguments) {
    & $img @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Creazione disco QEMU fallita con codice $LASTEXITCODE." }
}
New-QemuDisk @('create','-f','qcow2',$disks.scratch,'40G')
New-QemuDisk @('create','-f','raw',$disks.swap,'48G')
New-QemuDisk @('create','-f','raw',$disks.output,'32G')
New-QemuDisk @('create','-f','qcow2','-F','qcow2','-b',$backing,$boot)
$options = @(
    '-accel','tcg','-m',"$guestMiB",'-smp','3','-display','none','-monitor','none','-no-reboot'
    '-drive',"file=$boot,if=none,id=os,format=qcow2"
    '-device','virtio-blk-pci,drive=os,bootindex=1'
    '-drive',"file=$inputTar,if=none,id=source,format=raw,readonly=on"
    '-device','virtio-blk-pci,drive=source,serial=DSGA826PSTSRC'
    '-drive',"file=$($disks.scratch),if=none,id=scratch,format=qcow2"
    '-device','virtio-blk-pci,drive=scratch,serial=DSGA826PSTWORK'
    '-drive',"file=$($disks.swap),if=none,id=swap,format=raw"
    '-device','virtio-blk-pci,drive=swap,serial=DSGA826PSTSWAP'
    '-drive',"file=$($disks.output),if=none,id=output,format=raw"
    '-device','virtio-blk-pci,drive=output,serial=DSGA826PSTOUT'
    '-drive',"file=$seed,media=cdrom,format=raw,readonly=on"
    '-chardev',"file,id=serial,path=$Work\serial.log",'-serial','chardev:serial'
    '-nic','user,model=virtio-net-pci,restrict=on'
)
[ordered]@{stage=$delivery.stage; seedSha256=$seedProof.seedSha256; guestMiB=$guestMiB
           availableBytes=$mem.AvailableBytes; commitFreeBytes=$freeCommit; launchTimeUtc=[DateTime]::UtcNow.ToString('o')} |
    ConvertTo-Json -Compress | Set-Content -Encoding utf8 -LiteralPath (Join-Path $Work 'avvio.json')
& (Join-Path $q 'qemu-system-x86_64.exe') @options
if ($LASTEXITCODE -ne 0) { throw "QEMU terminato con codice $LASTEXITCODE." }