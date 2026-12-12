#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=2
unset MUSE_COLLAPSE_PIXTABLE
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_SCIPOST_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT

seed=/mnt/dsg-seed
work=/mnt/dsg-scipost
input="$work/input"
result="$work/result"
source=/dev/disk/by-id/virtio-DSGA826PSTSRC
scratch=/dev/disk/by-id/virtio-DSGA826PSTWORK
swap=/dev/disk/by-id/virtio-DSGA826PSTSWAP
output=/dev/disk/by-id/virtio-DSGA826PSTOUT

install -d "$seed" "$work"
mount -o ro "$(blkid -L cidata || blkid -L CIDATA)" "$seed"
test "$(lsblk -dn -o TYPE "$source")" = disk
test "$(blockdev --getro "$source")" -eq 1
declare -A devices=()
devices["$(readlink -f "$source")"]=1
for dev in "$scratch" "$swap" "$output"; do
    test "$(lsblk -dn -o TYPE "$dev")" = disk
    test "$(blockdev --getro "$dev")" -eq 0
    resolved="$(readlink -f "$dev")"
    test -z "${devices[$resolved]:-}"
    devices["$resolved"]=1
    if blkid -p "$dev" >/dev/null; then
        echo "Unexpected filesystem signature: $dev" >&2
        exit 1
    else
        test "$?" -eq 2
    fi
done
test "$(blockdev --getsize64 "$scratch")" -eq 42949672960
test "$(blockdev --getsize64 "$swap")" -eq 51539607552
capacity="$(blockdev --getsize64 "$output")"
test "$capacity" -eq 34359738368
test "$(tail -n +2 /proc/swaps | wc -l)" -eq 0
mkfs.ext4 -q -m 0 "$scratch"
mount "$scratch" "$work"
mkswap -L DSG-A826-PST "$swap"
swapon -p 10 "$swap"
install -d "$result"
plugin=/usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_scipost.so
python3 -I -S -B "$seed/ricevi-ingressi-scipost.py" "$seed" "$source" "$plugin" "$input" "$result/ingressi.json"
echo DSG_SCIPOST_INPUT_VERIFIED
cd "$result"
dpkg-query -W esorex cpl-plugin-muse > packages.txt
grep -E '^(pswpin|pswpout|oom_kill) ' /proc/vmstat > counters-before.txt
echo DSG_SCIPOST_BEGIN
esorex --time --suppress-prefix --output-dir="$result" muse_scipost \
    --skymethod=subtract-model --save=individual,stacked,cube,skymodel --format=sdpCube \
    "$seed/stage.sof" > execution.log 2>&1 &
pid=$!
while kill -0 "$pid" 2>/dev/null; do
    printf '%s ' "$(date +%s)"
    awk '/VmHWM:/ { print $2 }' "/proc/$pid/status" 2>/dev/null | tr '\n' ' ' || true
    awk '/SwapFree:/ { print $2 }' /proc/meminfo | tr '\n' ' '
    df -B1 --output=used,avail "$work" | tail -n 1
    sleep 5
done > resource-samples.txt
rc=0
wait "$pid" || rc=$?
grep -E '^(pswpin|pswpout|oom_kill) ' /proc/vmstat > counters-after.txt
printf '%s\n' "$rc" > exit-code.txt
tail -n 40 execution.log
test "$rc" -eq 0
for mandatory in DATACUBE_FINAL.fits IMAGE_FOV_0001.fits OBJECT_RESAMPLED.fits PIXTABLE_REDUCED_0001.fits; do
    test -s "$mandatory"
done
products=(*.fits)
sha256sum "${products[@]}" > products.sha256
report="$(tar --format=pax -cf - "${products[@]}" products.sha256 ingressi.json execution.log \
    packages.txt resource-samples.txt counters-before.txt counters-after.txt exit-code.txt \
    | python3 -I -S -B "$seed/scrivi-risultato-scipost.py" "$output" "$capacity")"
printf 'DSG_SCIPOST_RESULT %s\n' "$report"
swapoff "$swap"
echo DSG_SCIPOST_OK