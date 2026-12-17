#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
seed=/mnt/ngc288
work=/var/tmp/ngc288-drizzle
mkdir -p "$work/result"
mountpoint -q "$seed"
cd "$work"
export MAMBA_ROOT_PREFIX="$work/mamba"
exec > >(tee -a "$work/result/run.log" /dev/ttyS0) 2>&1
finish() {
    code=$?
    trap - EXIT
    sleep 1
    printf '%s\n' "$code" > "$work/result/exit.txt"
    if [ -b /dev/disk/by-id/virtio-DRIZRESULT ]; then
        tar --format=ustar -C "$work" -cf - result | dd of=/dev/disk/by-id/virtio-DRIZRESULT bs=4M conv=fsync status=none
    fi
    sync
    systemctl poweroff
}
trap finish EXIT
printf 'DRIZ_GUEST_START\n'
uname -a
sha256sum -c "$seed/sha256sums" --quiet
printf 'DRIZ_SEED_VERIFIED\n'
install -D -m 0755 "$seed/micromamba" "$work/bin/micromamba"
tmp="$work/python"
timeout 600 "$work/bin/micromamba" --no-rc create -y -p "$tmp" --offline --file "$seed/explicit.txt"
"$tmp/bin/python" --version
"$tmp/bin/python" -I -m pip --isolated --disable-pip-version-check install --no-index --find-links "$seed/wheelhouse" --require-hashes -r "$seed/config/requirements-linux.txt"
"$tmp/bin/python" -I -m pip --isolated check
"$tmp/bin/python" -I -B -c 'from drizzlepac import astrodrizzle; import drizzlepac; print("DRIZ_IMPORT_OK", drizzlepac.__version__)'
"$tmp/bin/python" -I -m pip --isolated list --format json > "$work/result/runtime.json"
for visit in j9l929010; do
    sample="$work/result/$visit"
    mkdir -p "$sample"
    printf 'DRIZ_RUN_START %s\n' "$visit"
    set +e
    timeout 3600 "$tmp/bin/python" -I -B "$seed/config/replay.py" "$seed/config" "$seed/inputs" "$work" "$visit" > "$sample/replay.log" 2>&1
    code=$?
    set -e
    printf '%s\n' "$code" > "$sample/replay-exit.txt"
    if [ -f "$work/$visit/esito-replay.json" ]; then
        cp "$work/$visit/esito-replay.json" "$sample/"
    fi
    if [ "$code" -eq 0 ]; then
        find "$work/$visit" -maxdepth 1 -type f -name '*_crmask.fits' -exec cp '{}' "$sample/" ';'
    else
        tail -20 "$sample/replay.log"
    fi
    printf 'DRIZ_RUN_END %s %s\n' "$visit" "$code"
done
exit "$code"
