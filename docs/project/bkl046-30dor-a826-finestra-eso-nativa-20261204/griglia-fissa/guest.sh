#!/bin/bash
set -Eeuo pipefail
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_WINDOW_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
trap 'sync; /sbin/poweroff' EXIT
export OMP_NUM_THREADS=1
echo DSG_WINDOW_BEGIN
install -d /var/tmp/dsg-window /mnt/dsg-window
seed="$(blkid -L cidata || blkid -L CIDATA)"
mount -o ro "$seed" /mnt/dsg-window
cd /var/tmp/dsg-window
(cd /mnt/dsg-window; sha256sum -c SHA256SUMS)
for trial in reference kernel complete unpadded; do
  mkdir "$trial"
  printf '/mnt/dsg-window/%s.fits PIXTABLE_OBJECT\n/mnt/dsg-window/wcs.fits OUTPUT_WCS\n' "$trial" > "$trial.sof"
  esorex --output-dir="/var/tmp/dsg-window/$trial" muse_scipost_make_cube \
    --resample=drizzle --pixfrac=0.6 --crtype=median --crsigma=10 --ld=1 "$trial.sof"
  cube="$trial/DATACUBE_FINAL.fits"
  test -s "$cube"
  sha256sum "$cube"
  echo "DSG_CUBE_BEGIN $trial" > /dev/ttyS0
  gzip -c -1 "$cube" | base64 -w 72 > /dev/ttyS0
  echo "DSG_CUBE_END $trial" > /dev/ttyS0
done
echo DSG_WINDOW_OK
