#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=2
unset MUSE_COLLAPSE_PIXTABLE
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_SKY_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT

install -d /mnt/dsg-seed /mnt/dsg-sky
seed="$(blkid -L cidata || blkid -L CIDATA)"
mount -o ro "$seed" /mnt/dsg-seed
source=/dev/disk/by-id/virtio-DSGA826SKYSRC
scratch=/dev/disk/by-id/virtio-DSGA826SKYWORK
swap=/dev/disk/by-id/virtio-DSGA826SKYSWAP
read -r input_bytes < /mnt/dsg-seed/input-bytes.txt
for dev in "$source" "$scratch" "$swap"; do
    test "$(lsblk -dn -o TYPE "$dev")" = disk
done
test "$(blockdev --getro "$source")" -eq 1
test "$(blockdev --getro "$scratch")" -eq 0
test "$(blockdev --getro "$swap")" -eq 0
test "$(blockdev --getsize64 "$source")" -eq "$input_bytes"
test "$(blockdev --getsize64 "$scratch")" -eq 19327352832
test "$(blockdev --getsize64 "$swap")" -eq 51539607552
test "$(readlink -f "$scratch")" != "$(readlink -f "$swap")"
test -z "$(blkid -p "$scratch" || true)"
test -z "$(blkid -p "$swap" || true)"
test "$(tail -n +2 /proc/swaps | wc -l)" -eq 0
mkfs.ext4 -q -m 0 "$scratch"
mount "$scratch" /mnt/dsg-sky
mkswap -L DSG-A826-SKY "$swap"
swapon -p 10 "$swap"
install -d /mnt/dsg-sky/input /mnt/dsg-sky/result

test "$(grep -c ' PIXTABLE_SKY$' /mnt/dsg-seed/stage.sof)" -eq 24
test "$(wc -l < /mnt/dsg-seed/stage.sof)" -eq 29
test "$(wc -l < /mnt/dsg-seed/SHA256SUMS)" -eq 29
tar -xf "$source" -C /mnt/dsg-sky/input
(cd /mnt/dsg-sky/input; sha256sum -c /mnt/dsg-seed/SHA256SUMS)
dpkg-query -W esorex cpl-plugin-muse
echo DSG_SKY_INPUT_VERIFIED
result=/mnt/dsg-sky/result
cd "$result"
dpkg-query -W esorex cpl-plugin-muse > packages.txt
sha256sum /usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_create_sky.so > plugin.sha256
grep -E '^(pswpin|pswpout|oom_kill) ' /proc/vmstat > counters-before.txt
echo DSG_SKY_BEGIN
esorex --time --suppress-prefix --output-dir="$result" muse_create_sky /mnt/dsg-seed/stage.sof > execution.log 2>&1 &
pid=$!
while kill -0 "$pid" 2>/dev/null; do
    awk '/VmHWM:/ { print $2 }' "/proc/$pid/status" 2>/dev/null | tr '\n' ' ' || true
    awk '/SwapFree:/ { print $2 }' /proc/meminfo
    sleep 5
done > memory-samples.txt
rc=0
wait "$pid" || rc=$?
grep -E '^(pswpin|pswpout|oom_kill) ' /proc/vmstat > counters-after.txt
printf '%s\n' "$rc" > exit-code.txt
tail -n 40 execution.log
test "$rc" -eq 0
if grep -Fq 'Master sky fit failed with error code' execution.log; then
    echo NOT_CONVERGED > fit-status.txt
elif test "$(grep -Fc 'Starting master sky fit' execution.log)" -eq 1 &&
     test "$(grep -Fc 'Master sky fit finished successfully.' execution.log)" -eq 1; then
    echo CONVERGED_IN_RECIPE_LOG > fit-status.txt
else
    echo NO_UNAMBIGUOUS_RESULT > fit-status.txt
fi
printf 'DSG_SKY_FIT_STATE=%s\n' "$(cat fit-status.txt)"
set -- SKY_IMAGE.fits SKY_MASK.fits SKY_SPECTRUM.fits SKY_LINES.fits SKY_CONTINUUM.fits
for product do
    test -s "$product"
done
sha256sum "$@" > products.sha256
tar --format=ustar -cf result.tar "$@" products.sha256 execution.log \
    counters-before.txt counters-after.txt memory-samples.txt exit-code.txt fit-status.txt packages.txt plugin.sha256
test "$(stat -c '%s' result.tar)" -lt 16777216
sha256sum result.tar
echo DSG_SKY_TAR_BEGIN > /dev/ttyS0
gzip -c -1 result.tar | base64 -w 72 > /dev/ttyS0
echo DSG_SKY_TAR_END > /dev/ttyS0
swapoff "$swap"
echo DSG_SKY_OK