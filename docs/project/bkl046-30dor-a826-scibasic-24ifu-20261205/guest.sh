#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=1
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_SCIBASIC_ALL_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT
install -d /mnt/dsg-seed /mnt/dsg-scratch
seed="$(blkid -L cidata || blkid -L CIDATA)"
mount -o ro "$seed" /mnt/dsg-seed
source=/dev/disk/by-id/virtio-DSGA826SRC
scratch=/dev/disk/by-id/virtio-DSGA826SCRATCH
out=/dev/disk/by-id/virtio-DSGA826RESULT
input_bytes="$(cat /mnt/dsg-seed/input-bytes.txt)"
for dev in "$source" "$scratch" "$out"; do
    test "$(lsblk -dn -o TYPE "$dev")" = disk
done
test "$(blockdev --getro "$source")" -eq 1
test "$(blockdev --getsize64 "$source")" -eq "$input_bytes"
test "$(blockdev --getsize64 "$scratch")" -eq 34359738368
test "$(blockdev --getsize64 "$out")" -eq 19327352832
test -z "$(blkid -p "$scratch" || true)"
mkfs.ext4 -q -m 0 "$scratch"
mount "$scratch" /mnt/dsg-scratch
install -d /mnt/dsg-scratch/input /mnt/dsg-scratch/results
echo DSG_FULL_INPUT_EXTRACT
tar -xf "$source" -C /mnt/dsg-scratch/input
(cd /mnt/dsg-scratch/input; sha256sum -c /mnt/dsg-seed/SHA256SUMS)
dpkg-query -W esorex cpl-plugin-muse
echo DSG_FULL_INPUT_VERIFIED

run_ifu() (
    set -Eeuo pipefail
    trap 'rc=$?; printf "DSG_IFU_ABORT %s status=%s line=%s\n" "$ifu" "$rc" "$LINENO" > /dev/ttyS0; exit "$rc"' ERR
    ifu="$1"
    result_dir="/mnt/dsg-scratch/results/$ifu"
    mkdir "$result_dir"
    cd "$result_dir"
    printf 'DSG_IFU_BEGIN %s\n' "$ifu" > /dev/ttyS0
    esorex --time --suppress-prefix --output-dir="$result_dir" muse_scibasic \
        --nifu="$((10#$ifu))" /mnt/dsg-seed/stage.sof > execution.log 2>&1 &
    local_pid=$!
    while kill -0 "$local_pid" 2>/dev/null; do
        awk '/VmHWM:/ { print $2 }' "/proc/$local_pid/status" 2>/dev/null || true
        sleep 1
    done > rss-samples-kib.txt
    rc=0
    wait "$local_pid" || rc=$?
    printf '%s\n' "$rc" > exit-code.txt
    if (( rc != 0 )); then
        tail -n 25 execution.log > /dev/ttyS0
        test "$rc" -eq 0
    fi
    p="PIXTABLE_SKY_0001-$ifu.fits"
    image="SKY_RED_0001-$ifu.fits"
    test -s "$p"
    test -s "$image"
    sha256sum "$p" "$image" > products.sha256
    tar --format=ustar -cf result.tar "$p" "$image" products.sha256 \
        execution.log rss-samples-kib.txt exit-code.txt
    count="$(stat -c %s result.tar)"
    digest="$(sha256sum result.tar | cut -d ' ' -f 1)"
    rss="$(sort -n rss-samples-kib.txt | tail -n 1)"
    test "$count" -lt 805306368
    test -n "$rss"
    dd if=result.tar of="$out" bs=4M seek="$((192*(10#$ifu-1)))" conv=fsync,notrunc status=none
    unlink result.tar
    printf 'DSG_IFU_READY %s %s %s %s\n' "$ifu" "$count" "$digest" "$rss" > /dev/ttyS0
)
# Start the previous pilot first, alongside its immediate neighbour, so the earliest
# archived results compare the same IFU under complete inputs and a second channel.
run_ifu 24 &
first=$!
run_ifu 23 &
second=$!
first_status=0
second_status=0
wait "$first" || first_status=$?
wait "$second" || second_status=$?
if (( first_status != 0 || second_status != 0 )); then echo DSG_SCIBASIC_PAIR_FAILED; exit 1; fi
for ((i=1; i<=22; i+=2)); do
    printf -v first_ifu '%02d' "$i"
    printf -v second_ifu '%02d' "$((i+1))"
    run_ifu "$first_ifu" &
    first=$!
    run_ifu "$second_ifu" &
    second=$!
    first_status=0
    second_status=0
    wait "$first" || first_status=$?
    wait "$second" || second_status=$?
    if (( first_status != 0 || second_status != 0 )); then echo DSG_SCIBASIC_PAIR_FAILED; exit 1; fi
done
echo DSG_SCIBASIC_ALL_OK