#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=1
unset MUSE_COLLAPSE_PIXTABLE
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_SKY_PILOT_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT
install -d /mnt/dsg-sky-pilot /var/tmp/dsg-sky-pilot
seed="$(blkid -L cidata || blkid -L CIDATA)"
mount -o ro "$seed" /mnt/dsg-sky-pilot
(cd /mnt/dsg-sky-pilot; sha256sum -c SHA256SUMS)
test "$(grep -c ' PIXTABLE_SKY$' /mnt/dsg-sky-pilot/stage.sof)" -eq 2
test "$(wc -l < /mnt/dsg-sky-pilot/stage.sof)" -eq 7
cd /var/tmp/dsg-sky-pilot
echo DSG_SKY_PILOT_BEGIN
dpkg-query -W esorex cpl-plugin-muse > packages.txt
sha256sum /usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_create_sky.so > plugin.sha256
rc=0
esorex --time --suppress-prefix --output-dir=/var/tmp/dsg-sky-pilot \
    muse_create_sky --lambdamin=6535 --lambdamax=6605 /mnt/dsg-sky-pilot/stage.sof > execution.log 2>&1 || rc=$?
printf '%s\n' "$rc" > exit-code.txt
tail -n 35 execution.log
if (( rc == 0 )); then
    set -- SKY_IMAGE.fits SKY_MASK.fits SKY_SPECTRUM.fits SKY_LINES.fits SKY_CONTINUUM.fits
    sha256sum "$@" > products.sha256
else
    set --
    : > products.sha256
fi
out=/dev/disk/by-id/virtio-DSGA826SKYPILOT
test "$(blockdev --getsize64 "$out")" -eq 67108864
test "$(lsblk -dn -o TYPE "$out")" = disk
tar --format=ustar -cf result.tar "$@" products.sha256 execution.log packages.txt plugin.sha256 exit-code.txt
test "$(stat -c '%s' result.tar)" -lt 67108864
sha256sum result.tar
printf 'DSG_SKY_PILOT_TAR_BYTES=%s\n' "$(stat -c '%s' result.tar)"
dd if=result.tar of="$out" bs=1M conv=fsync,notrunc status=none
echo DSG_SKY_PILOT_TRANSFERRED
test "$rc" -eq 0
echo DSG_SKY_PILOT_OK