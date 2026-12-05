$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($env:COMPUTERNAME -ine 'DSG-SHARED') {throw 'Host inatteso'}
if (Test-Path -LiteralPath 'uvis-mask-serial.log') {throw 'Avvio gia presente'}
if (Get-Process qemu-system-x86_64 -ErrorAction SilentlyContinue) {throw 'QEMU gia in esecuzione'}
if ((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory -lt 8MB) {throw 'RAM libera inferiore a 8 GiB'}
$lab='O:\BKL046-CALACS-Linux-lab-v1'
$kernel=Join-Path $lab 'kernel\boot\vmlinuz-6.1.0-56-cloud-amd64'
$initrd=Join-Path $lab 'kernel\boot\initrd.img-6.1.0-56-cloud-amd64'
$qemu=Join-Path $lab 'qemu\qemu-system-x86_64.exe'
& $qemu -machine q35 -accel tcg,thread=multi -cpu max -smp 2 -m 5632 -display none -monitor none -serial file:uvis-mask-serial.log -no-reboot -kernel $kernel -initrd $initrd -append 'root=/dev/vda1 rw console=ttyS0 ds=nocloud network-config=disabled systemd.mask=systemd-networkd-wait-online.service' -drive file=uvis-mask-overlay.qcow2,if=none,id=os,format=qcow2 -device virtio-blk-pci,drive=os,bootindex=1 -drive file=uvis-mask-result.raw,if=none,id=out,format=raw -device virtio-blk-pci,drive=out,serial=DRIZRESULT -drive file=uvis-mask-seed.iso,if=none,id=seed,format=raw,readonly=on -device virtio-blk-pci,drive=seed,serial=DRIZINPUT -nic none
exit $LASTEXITCODE
