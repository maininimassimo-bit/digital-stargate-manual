#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=1
seed=/mnt/acs10775
work=/var/tmp/acs10775-flt
mkdir -p "$work/result"
mountpoint -q "$seed"
export jref="$seed/references/" MAMBA_ROOT_PREFIX="$work/mamba"
exec > >(tee -a "$work/result/run.log" /dev/ttyS0) 2>&1
finish() {
    code=$?
    trap - EXIT
    sleep 1
    printf '%s\n' "$code" > "$work/result/exit.txt"
    if [ -b /dev/disk/by-id/virtio-ACS10775FLT ]; then
        tar --format=ustar -C "$work" -cf - result | dd of=/dev/disk/by-id/virtio-ACS10775FLT bs=4M conv=fsync status=none
    fi
    sync
    systemctl poweroff
}
trap finish EXIT
printf 'FLT_GUEST_START\n'
sha256sum -c "$seed/sha256sums" --quiet
printf 'FLT_SEED_VERIFIED\n'
install -D -m 0755 "$seed/micromamba" "$work/bin/micromamba"
timeout 600 "$work/bin/micromamba" --no-rc create -y -p "$work/hstcal" --offline --file "$seed/explicit.txt"
echo '36266596214be9e215d85dee3b9cdbe4abf3d5c83234378df3d29bbeeceabde3  '"$work/hstcal/bin/calacs.e" | sha256sum -c -
"$work/hstcal/bin/calacs.e" --version
for root in j9l931qzq j9l9acn7q j9l920wtq j9l9a9j8q j9l961bkq j9l9a7frq; do
    attempt="$work/result/$root"
    mkdir "$attempt"
    cd "$attempt"
    cp "$seed/inputs/$(printf '%s_raw.fits' "$root")" .
    printf 'FLT_RUN_START %s\n' "$root"
    set +e
    timeout 900 "$work/hstcal/bin/calacs.e" --nthreads 1 "$root"_raw.fits > calacs.log 2>&1
    code=$?
    set -e
    printf '%s\n' "$code" > calacs-exit.txt
    rm "$root"_raw.fits
    if [ "$code" -ne 0 ]; then
        tail -25 calacs.log
    fi
    printf 'FLT_RUN_END %s %s\n' "$root" "$code"
done