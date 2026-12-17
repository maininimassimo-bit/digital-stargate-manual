#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=1
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_SCIENCE_BASE_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT
install -d /mnt/dsg-seed /mnt/dsg-science
seed="$(blkid -L cidata || blkid -L CIDATA)"
mount -o ro "$seed" /mnt/dsg-seed
source=/dev/disk/by-id/virtio-DSGA826SCISRC
scratch=/dev/disk/by-id/virtio-DSGA826SCIWORK
out=/dev/disk/by-id/virtio-DSGA826SCIRESULT
read -r input_bytes < /mnt/dsg-seed/input-bytes.txt
read -r workers < /mnt/dsg-seed/worker-count.txt
for dev in "$source" "$scratch" "$out"; do
    test "$(lsblk -dn -o TYPE "$dev")" = disk
done
test "$(blockdev --getro "$source")" -eq 1
test "$(blockdev --getsize64 "$source")" -eq "$input_bytes"
test "$(blockdev --getsize64 "$scratch")" -eq 21474836480
test "$(blockdev --getsize64 "$out")" -eq 77309411328
test -z "$(blkid -p "$scratch" || true)"
test "$workers" -eq 1 || test "$workers" -eq 2
mkfs.ext4 -q -m 0 "$scratch"
mount "$scratch" /mnt/dsg-science
install -d /mnt/dsg-science/input /mnt/dsg-science/results
echo DSG_SCIENCE_INPUT_EXTRACT
tar -xf "$source" -C /mnt/dsg-science/input
(cd /mnt/dsg-science/input; sha256sum -c /mnt/dsg-seed/SHA256SUMS)
test "$(sha256sum /usr/lib/x86_64-linux-gnu/cpl/plugins/muse-2.8.7/muse_scibasic.so | cut -d ' ' -f 1)" = \
    fc12bd90fc69ba1a1018c23faec9d01767125e921a2d61133e3136867244afe8
dpkg-query -W esorex cpl-plugin-muse
printf 'DSG_SCIENCE_INPUT_VERIFIED workers=%s\n' "$workers"

run_ifu() (
    set -Eeuo pipefail
    trap 'rc=$?; printf "DSG_SCIENCE_IFU_ABORT %s %s status=%s line=%s\n" "$exposure" "$ifu" "$rc" "$LINENO" > /dev/ttyS0; exit "$rc"' ERR
    exposure="$1"
    ifu="$2"
    result_dir="/mnt/dsg-science/results/$exposure-$ifu"
    mkdir "$result_dir"
    cd "$result_dir"
    printf 'DSG_SCIENCE_IFU_BEGIN %s %s\n' "$exposure" "$ifu" > /dev/ttyS0
    esorex --time --suppress-prefix --output-dir="$result_dir" muse_scibasic \
        --nifu="$((10#$ifu))" "/mnt/dsg-seed/exposure-$exposure.sof" > execution.log 2>&1 &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
        awk '/VmHWM:/ { print $2 }' "/proc/$pid/status" 2>/dev/null || true
        sleep 1
    done > rss-samples-kib.txt
    rc=0
    wait "$pid" || rc=$?
    printf '%s\n' "$rc" > exit-code.txt
    if (( rc != 0 )); then
        tail -n 25 execution.log > /dev/ttyS0
        test "$rc" -eq 0
    fi
    p="PIXTABLE_OBJECT_0001-$ifu.fits"
    image="OBJECT_RED_0001-$ifu.fits"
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
    slot="$((24*(10#$exposure-1)+10#$ifu-1))"
    dd if=result.tar of="$out" bs=4M seek="$((192*slot))" conv=fsync,notrunc status=none
    printf 'DSG_SCIENCE_IFU_READY %s %s %s %s %s\n' "$exposure" "$ifu" "$count" "$digest" "$rss" > /dev/ttyS0
    unlink result.tar
    unlink "$p"
    unlink "$image"
)

for exposure in 01 02 03 04; do
    sof="/mnt/dsg-seed/exposure-$exposure.sof"
    test "$(wc -l < "$sof")" -eq 14
    test "$(grep -c ' OBJECT$' "$sof")" -eq 1
    if grep -qE ' (SKY_LINES|SKY_CONTINUUM)$' "$sof"; then
        exit 1
    fi
    batch=()
    for i in $(seq -w 1 24); do
        run_ifu "$exposure" "$i" &
        batch+=("$!")
        if (( 10#$i == 24 || 10#$i % workers == 0 )); then
            failed=0
            for job in "${batch[@]}"; do
                wait "$job" || failed=1
            done
            test "$failed" -eq 0
            batch=()
        fi
    done
    printf 'DSG_SCIENCE_EXPOSURE_COMPLETE %s\n' "$exposure"
done
echo DSG_SCIENCE_BASE_OK