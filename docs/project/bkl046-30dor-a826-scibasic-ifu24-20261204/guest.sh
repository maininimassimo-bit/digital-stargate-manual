#!/bin/bash
set -Eeuo pipefail
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_SCIBASIC_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT
export OMP_NUM_THREADS=1
echo DSG_SCIBASIC_BEGIN
install -d /var/tmp/dsg-a826 /mnt/dsg-a826
seed="$(blkid -L cidata || blkid -L CIDATA)"
mount -o ro "$seed" /mnt/dsg-a826
(cd /mnt/dsg-a826; sha256sum -c SHA256SUMS)
cd /var/tmp/dsg-a826
esorex --version
esorex --help muse_scibasic > recipe-help.txt
esorex --time --suppress-prefix --output-dir=/var/tmp/dsg-a826 muse_scibasic \
   --nifu=24 /mnt/dsg-a826/stage.sof > execution.log 2>&1 &
pid=$!
while kill -0 "$pid" 2>/dev/null; do
    awk '/VmHWM:/ { print $2 }' "/proc/$pid/status" 2>/dev/null || true
    sleep 0.5
done > rss-samples-kib.txt
set +e
wait "$pid"
rc=$?
set -e
tail -n 35 execution.log
printf '%s\n' "$rc" > exit-code.txt
printf 'DSG_SCIBASIC_EXIT=%s\n' "$rc"
test "$rc" -eq 0
test -s PIXTABLE_SKY_0001-24.fits
test -s SKY_RED_0001-24.fits
sha256sum PIXTABLE_SKY_0001-24.fits SKY_RED_0001-24.fits > products.sha256
cat products.sha256
sort -n rss-samples-kib.txt | tail -n 1
out=/dev/disk/by-id/virtio-DSGA826OUT
test "$(blockdev --getsize64 "$out")" -eq 1073741824
test "$(lsblk -dn -o TYPE "$out")" = disk
tar --format=ustar -cf result.tar PIXTABLE_SKY_0001-24.fits SKY_RED_0001-24.fits \
      products.sha256 recipe-help.txt execution.log rss-samples-kib.txt exit-code.txt
test "$(stat -c %s result.tar)" -lt 1073741824
sha256sum result.tar
printf 'DSG_TAR_BYTES=%s\n' "$(stat -c %s result.tar)"
dd if=result.tar of="$out" bs=4M conv=fsync status=none
echo DSG_SCIBASIC_OK