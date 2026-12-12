param(
    [Parameter(Mandatory)][string]$Package,
    [Parameter(Mandatory)][string]$Binding,
    [Parameter(Mandatory)][string]$Seed,
    [Parameter(Mandatory)][string]$Work,
    [switch]$Launch
)

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') { throw 'Eseguire su DSG-Shared.' }

$project = (Get-Item -LiteralPath 'U:\coordinatore-r4-bkl046').FullName.TrimEnd('\')
$local = Join-Path $env:LOCALAPPDATA 'DSG-A826-linux-reference'
$Package = (Get-Item -LiteralPath $Package).FullName
$Binding = (Get-Item -LiteralPath $Binding).FullName
$Seed = (Get-Item -LiteralPath $Seed).FullName
$Work = [IO.Path]::GetFullPath($Work)
foreach ($p in $Package,$Binding,$Seed) {
    if (!$p.StartsWith($project + '\', [StringComparison]::OrdinalIgnoreCase) -or $p -match '[,\r\n]') {
        throw 'Ingressi fuori dallo storage H del progetto.'
    }
}
if (!$Work.StartsWith($local + '\', [StringComparison]::OrdinalIgnoreCase) -or
    $Work -match '[,\r\n]' -or (Test-Path -LiteralPath $Work)) {
    throw 'La directory di lavoro locale deve essere nuova.'
}
function Assert-Digest([string]$Path, [string]$Expected) {
    if ($Expected -notmatch '^[a-f0-9]{64}$' -or
        (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ine $Expected) {
        throw "Impronta difforme per $Path"
    }
}

$deliveryPath = Join-Path $Package 'consegna-combinazione.json'
$inputTar = Join-Path $Package 'combinazione.tar'
$seedPath = Join-Path $Seed 'seed.iso'
$seedProof = Get-Content -Raw -LiteralPath (Join-Path $Seed 'seed-verificato.json') | ConvertFrom-Json
$delivery = Get-Content -Raw -LiteralPath $deliveryPath | ConvertFrom-Json
$proof = Get-Content -Raw -LiteralPath $Binding | ConvertFrom-Json
if ($delivery.stage -cne 'muse_exp_combine' -or $seedProof.stage -cne $delivery.stage -or
    $proof.historicalBindingSha256 -cne '08cd6d3321572c5085236dec593debe52d8f7da8d47ba68530ccbf833b6851e3' -or
    $delivery.gridReceiptSha256 -cne '454b768f2c71cfc9832ba82785a6f90c87fc3fb19e4f8eb9187a3996557e9a02' -or
    $delivery.wcsSha256 -cne '71eb59ca6b5ea8ea5d9edcdfd0464ee5f82684c2355c62d0bc92980ce542d4cb' -or
    $delivery.combineExecuted -ne $false -or $seedProof.recipeExecuted -ne $false -or
    !$seedProof.allIsoMembersReread -or $seedProof.members.PSObject.Properties.Name.Count -ne 7 -or
    $proof.orderedInputs.Count -ne 4 -or $delivery.windows.Count -ne 4 -or
    $delivery.cases.PSObject.Properties.Name.Count -ne 5) {
    throw 'La consegna e la ISO non descrivono le cinque combinazioni A826.'
}
foreach ($i in 0..3) {
    $bound = $proof.orderedInputs[$i]
    $window = $delivery.windows[$i]
    if ($bound.index -ne ($i + 1) -or $window.pose -ne ($i + 1) -or
        $bound.raw -cne $window.raw -or $bound.sha256 -cne $window.originalSha256) {
        throw 'Una finestra non appartiene alla posa verificata.'
    }
}
if ($delivery.archive.name -cne 'combinazione.tar' -or
    $seedProof.sourceTar.sha256 -cne $delivery.archive.sha256 -or
    $seedProof.sourceTar.bytes -ne $delivery.archive.bytes -or
    (Get-Item -LiteralPath $seedPath).Length -ne $seedProof.seedBytes -or
    (Get-Item -LiteralPath $inputTar).Length -ne $delivery.archive.bytes -or
    [long]$delivery.archive.bytes -le 0 -or [long]$delivery.archive.bytes -gt 2GB -or
    [long]$delivery.archive.bytes % 512 -ne 0) {
    throw 'Disco sorgente o ISO difformi dalla ricevuta.'
}
Assert-Digest $Binding $delivery.bindingSha256
Assert-Digest $deliveryPath $seedProof.receiptSha256
Assert-Digest $seedPath $seedProof.seedSha256
Assert-Digest $inputTar $delivery.archive.sha256

$disks = [ordered]@{
    scratch = Join-Path $Package 'scratch-combine-12g.qcow2'
    output = Join-Path $Package 'risultati-combine-8g.raw'
}
foreach ($p in $disks.Values) {
    if (Test-Path -LiteralPath $p) { throw 'Esiste già un disco del tentativo.' }
}
if (!$Launch) {
    [ordered]@{packageVerified=$true; guestStarted=$false; stage=$delivery.stage} | ConvertTo-Json -Compress
    return
}

$nonce = [Threading.Mutex]::new($false,'Local\DSG-A826-COMBINE-LAUNCH')
$owns = $false
try {
    try { $owns = $nonce.WaitOne(0) } catch [Threading.AbandonedMutexException] { $owns = $true }
    if (!$owns) { throw 'Un secondo avvio delle combinazioni è già in corso.' }
    if ((Get-PSDrive U).Free -lt 24GB -or (Get-PSDrive C).Free -lt 2GB) {
        throw 'Spazio libero insufficiente in H o C.'
    }
    if (Get-CimInstance Win32_Process -Filter "Name='qemu-system-x86_64.exe'" |
        Where-Object CommandLine -Like '*DSGA826CMBOUT*') {
        throw 'Un guest di combinazione A826 è già attivo.'
    }
    $memory = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
    $commit = [long]$memory.CommitLimit - [long]$memory.CommittedBytes
    $guestMiB = 4096
    if ($memory.AvailableBytes -lt 5GB -or $commit -lt 5632MB) {
        throw 'Margine di RAM o commit insufficiente per avviare il guest.'
    }
    $bin = Join-Path $local 'msys64\ucrt64\bin'
    $img = Join-Path $bin 'qemu-img.exe'
    $qemu = Join-Path $bin 'qemu-system-x86_64.exe'
    $backing = Join-Path $local 'reference-overlay.qcow2'
    $base = Join-Path $local 'debian-12-genericcloud-amd64.qcow2'
    Assert-Digest $img '3ec327b8e30d924bf7e6af1ba62580ec6b643fe2e2c72c89f61f9f2681ce2d26'
    Assert-Digest $qemu 'd394ff6fdf64affe5b4087b952684d52d22372d8ada2e4e8da0f411396aabcc8'
    Assert-Digest $backing '47e481431a1f0933b21c54de2d8ad7de0d2db976c643436db419dcf76df53616'
    Assert-Digest $base '7830dc4929f42b44d4add48fa23a326c25924669bd9628d42f903de45fbf2008'
    $info = & $img info --output=json $backing
    if ($LASTEXITCODE -ne 0 -or ($info | ConvertFrom-Json).'full-backing-filename' -ine $base) {
        throw 'Il disco di avvio non poggia sul riferimento previsto.'
    }
    $null = New-Item -ItemType Directory -Path $Work
    $boot = Join-Path $Work 'boot-combine.qcow2'
    function New-QemuDisk([string[]]$Arguments) {
        & $img @Arguments
        if ($LASTEXITCODE -ne 0) { throw "Creazione disco QEMU fallita con codice $LASTEXITCODE." }
    }
    New-QemuDisk @('create','-f','qcow2',$disks.scratch,'12G')
    New-QemuDisk @('create','-f','raw',$disks.output,'8G')
    New-QemuDisk @('create','-f','qcow2','-F','qcow2','-b',$backing,$boot)
    $options = @(
        '-accel','tcg','-m',"$guestMiB",'-smp','2','-display','none','-monitor','none','-no-reboot'
        '-drive',"file=$boot,if=none,id=os,format=qcow2"
        '-device','virtio-blk-pci,drive=os,bootindex=1'
        '-drive',"file=$inputTar,if=none,id=source,format=raw,readonly=on"
        '-device','virtio-blk-pci,drive=source,serial=DSGA826CMBSRC'
        '-drive',"file=$($disks.scratch),if=none,id=scratch,format=qcow2"
        '-device','virtio-blk-pci,drive=scratch,serial=DSGA826CMBWORK'
        '-drive',"file=$($disks.output),if=none,id=output,format=raw"
        '-device','virtio-blk-pci,drive=output,serial=DSGA826CMBOUT'
        '-drive',"file=$seedPath,media=cdrom,format=raw,readonly=on"
        '-chardev',"file,id=serial,path=$Work\serial.log",'-serial','chardev:serial'
        '-nic','none'
    )
    [ordered]@{stage=$delivery.stage; seedSha256=$seedProof.seedSha256; guestMiB=$guestMiB
               availableBytes=$memory.AvailableBytes; commitFreeBytes=$commit
               launchTimeUtc=[DateTime]::UtcNow.ToString('o')} |
        ConvertTo-Json -Compress | Set-Content -Encoding utf8 -LiteralPath (Join-Path $Work 'avvio.json')
    & $qemu @options
    if ($LASTEXITCODE -ne 0) { throw "QEMU terminato con codice $LASTEXITCODE." }
} finally {
    if ($owns) { $nonce.ReleaseMutex() }
    $nonce.Dispose()
}