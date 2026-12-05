#!/bin/bash
set -Eeuo pipefail
export LC_ALL=C
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_A826_COMBINE_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT

seed=/mnt/dsg-combine-seed
work=/mnt/dsg-a826-combine
source=/dev/disk/by-id/virtio-DSGA826CMBSRC
scratch=/dev/disk/by-id/virtio-DSGA826CMBWORK
output=/dev/disk/by-id/virtio-DSGA826CMBOUT

install -d "$seed" "$work"
mount -o ro "$(blkid -L cidata || blkid -L CIDATA)" "$seed"
cd "$seed"
sha256sum --strict -c SHA256SUMS
receipt_sha="$(sha256sum consegna-combinazione.json)"
receipt_sha=${receipt_sha%% *}
test "$(lsblk -dn -o TYPE "$source")" = disk
test "$(blockdev --getro "$source")" -eq 1
declare -A devices=()
devices["$(readlink -f "$source")"]=1
for dev in "$scratch" "$output"; do
    test "$(lsblk -dn -o TYPE "$dev")" = disk
    test "$(blockdev --getro "$dev")" -eq 0
    resolved="$(readlink -f "$dev")"
    test -z "${devices[$resolved]:-}"
    devices["$resolved"]=1
    if blkid -p "$dev" >/dev/null; then
        exit 1
    else
        test "$?" -eq 2
    fi
done
test "$(blockdev --getsize64 "$scratch")" -eq 12884901888
test "$(blockdev --getsize64 "$output")" -eq 8589934592
mkfs.ext4 -q -m 0 "$scratch"
mount "$scratch" "$work"

python3 -I -S -B "$seed/esegui-combinazioni-guest.py" "$seed/consegna-combinazione.json" "$receipt_sha" "$source"
result="$work/results"
cp -- "$work/inputs/ricezione-combinazione.json" "$result/ricezione-combinazione.json"
leaves=(ricezione-combinazione.json riscontro-combinazione.json)
for case in all without1 without2 without3 without4; do
    for name in execution.log riscontro-ricetta.json DATACUBE_FINAL.fits IMAGE_FOV_0001.fits PIXTABLE_COMBINED.fits; do
        leaves+=("$case/$name")
    done
done
test "${#leaves[@]}" -eq 27
report="$(tar --format=pax -cf - -C "$result" "${leaves[@]}" \
    | python3 -I -S -B "$seed/scrivi-risultato-scipost.py" "$output" 8589934592)"
printf 'DSG_A826_COMBINE_RESULT %s\n' "$report"
echo DSG_A826_COMBINE_OK
