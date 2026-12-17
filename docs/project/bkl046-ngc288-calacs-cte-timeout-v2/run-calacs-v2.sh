#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C
work=/var/tmp/ngc288
mkdir -p "$work/result"
seed=/mnt/ngc288
mountpoint -q "$seed"
cd "$work"
export PATH="$work/bin:$PATH" MAMBA_ROOT_PREFIX="$work/mamba"
export jref="$seed/references/" OMP_NUM_THREADS=2
exec > >(tee -a "$work/result/run.log" /dev/ttyS0) 2>&1
finish() {
    code=$?
    trap - EXIT
    sleep 1
    printf '%s\n' "$code" > "$work/result/exit.txt"
    if [ -b /dev/disk/by-id/virtio-CALACSRESULT ]; then
        tar --format=ustar -C "$work" -cf - result | dd of=/dev/disk/by-id/virtio-CALACSRESULT bs=4M conv=fsync status=none
    fi
    sync
    systemctl poweroff
}
trap finish EXIT
printf 'CALACS_LAB_START\n'
uname -a
sha256sum -c "$seed/sha256sums" --quiet
install -D -m 0755 "$seed/micromamba" "$work/bin/micromamba"
timeout 600 micromamba --no-rc create -y -p "$work/hstcal" --override-channels -c https://conda.anaconda.org/conda-forge 'hstcal=3.2.0=h37ee53d_2'
sha256sum "$work/hstcal/bin/calacs.e" | tee "$work/result/calacs-binary.sha256"
micromamba --no-rc list -p "$work/hstcal" --explicit > "$work/result/conda-explicit.txt"
"$work/hstcal/bin/calacs.e" --version | tee "$work/result/calacs-version.txt"
for root in j9l9abyoq j9l9ada9q; do
    for variant in archive-switches driz-omit; do
        attempt="$work/result/$root/$variant"
        mkdir -p "$attempt"
        cd "$attempt"
        cp "$seed/inputs/$root/$variant/$(printf '%s_raw.fits' "$root")" .
        printf 'CALACS_RUN_START %s %s\n' "$root" "$variant"
        set +e
        timeout 1200 "$work/hstcal/bin/calacs.e" "$root"_raw.fits > calacs.log 2>&1
        code=$?
        set -e
        printf '%s\n' "$code" > calacs-exit.txt
        rm "$root"_raw.fits
        printf 'CALACS_RUN_END %s %s %s\n' "$root" "$variant" "$code"
    done
done