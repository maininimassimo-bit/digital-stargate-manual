#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
seed=/mnt/uvis-f814w
work=/var/tmp/uvis-f814w
mkdir -p "$work/result" "$work/scratch"
mountpoint -q "$seed"
cd "$work"
exec > >(tee -a "$work/result/run.log" /dev/ttyS0) 2>&1
finish() {
    code=$?
    trap - EXIT
    printf '%s\n' "$code" > "$work/result/exit.txt"
    if [ -b /dev/disk/by-id/virtio-DRIZRESULT ]; then
        tar --format=ustar -C "$work" -cf - result | dd of=/dev/disk/by-id/virtio-DRIZRESULT bs=4M conv=fsync status=none
    fi
    sync
    systemctl poweroff
}
trap finish EXIT
printf 'UVIS_MASK_GUEST_START\n'
sha256sum -c "$seed/sha256sums" --quiet
printf 'UVIS_MASK_SEED_VERIFIED\n'
python=/var/tmp/ngc288-drizzle/python/bin/python
"$python" -I -m pip --isolated check
"$python" -I -m pip --isolated list --format json > "$work/result/runtime.json"
cmp "$work/result/runtime.json" "$seed/runtime.json"
for group in control candidate; do
    mkdir "$work/scratch/$group"
    printf 'UVIS_MASK_GROUP_START %s\n' "$group"
    "$python" -I -B "$seed/replay.py" "$seed" "$work/scratch/$group" "$work/result" "$group"
    printf 'UVIS_MASK_GROUP_END %s\n' "$group"
done
printf 'UVIS_MASK_REPLAY_END\n'
