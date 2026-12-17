#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=1
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_OBJECT_CONTROL_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT
install -d /mnt/dsg-science-control /var/tmp/dsg-science-control
seed="$(blkid -L cidata || blkid -L CIDATA)"
mount -o ro "$seed" /mnt/dsg-science-control
(cd /mnt/dsg-science-control; sha256sum -c SHA256SUMS)
test "$(wc -l < /mnt/dsg-science-control/with.sof)" -eq 16
test "$(wc -l < /mnt/dsg-science-control/without.sof)" -eq 14
test "$(grep -cE ' (SKY_LINES|SKY_CONTINUUM)$' /mnt/dsg-science-control/with.sof)" -eq 2
if grep -qE ' (SKY_LINES|SKY_CONTINUUM)$' /mnt/dsg-science-control/without.sof; then
    exit 1
fi
root=/var/tmp/dsg-science-control
cd "$root"
dpkg-query -W esorex cpl-plugin-muse > packages.txt
sha256sum /usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_scibasic.so > plugin.sha256
for trial in without with; do
    mkdir "$trial"
    echo "DSG_OBJECT_CONTROL_BEGIN $trial"
    rc=0
    esorex --time --suppress-prefix --output-dir="$root/$trial" \
        muse_scibasic --nifu=24 "/mnt/dsg-science-control/$trial.sof" > "$trial/execution.log" 2>&1 || rc=$?
    printf '%s\n' "$rc" > "$trial/exit-code.txt"
    tail -n 25 "$trial/execution.log"
    test "$rc" -eq 0
    (
        cd "$trial"
        sha256sum PIXTABLE_OBJECT_0001-24.fits OBJECT_RED_0001-24.fits > products.sha256
    )
    echo "DSG_OBJECT_CONTROL_COMPLETE $trial"
done
out=/dev/disk/by-id/virtio-DSGA826OBJCTL
test "$(blockdev --getsize64 "$out")" -eq 1610612736
test "$(lsblk -dn -o TYPE "$out")" = disk
tar --format=ustar -cf result.tar packages.txt plugin.sha256 \
    without/PIXTABLE_OBJECT_0001-24.fits without/OBJECT_RED_0001-24.fits \
    without/products.sha256 without/execution.log without/exit-code.txt \
    with/PIXTABLE_OBJECT_0001-24.fits with/OBJECT_RED_0001-24.fits \
    with/products.sha256 with/execution.log with/exit-code.txt
test "$(stat -c '%s' result.tar)" -lt 1610612736
sha256sum result.tar
printf 'DSG_OBJECT_CONTROL_BYTES=%s\n' "$(stat -c '%s' result.tar)"
dd if=result.tar of="$out" bs=4M conv=fsync,notrunc status=none
echo DSG_OBJECT_CONTROL_OK