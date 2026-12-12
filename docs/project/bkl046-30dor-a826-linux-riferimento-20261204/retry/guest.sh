#!/bin/bash
set -Eeuo pipefail
exec > >(tee -a /dev/ttyS0) 2>&1
trap 'rc=$?; echo "DSG_REFERENCE_ABORT status=$rc line=$LINENO"; exit "$rc"' ERR
export DEBIAN_FRONTEND=noninteractive OMP_NUM_THREADS=1
trap 'sync; /sbin/poweroff' EXIT
echo DSG_REFERENCE_BEGIN
install -d /var/tmp/dsg-reference/inputs /var/tmp/dsg-reference/output /mnt/dsg-seed
seed="$(blkid -L cidata || blkid -L CIDATA)"
mount -o ro "$seed" /mnt/dsg-seed
cd /var/tmp/dsg-reference
cp /mnt/dsg-seed/reference.fits inputs/reference.fits
echo 'a7f9a7946e6ada3f610913c88398d86a105dc15cc5d71990f8ed0c355585a137  inputs/reference.fits' | sha256sum -c -
sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list /etc/apt/sources.list.d/*.sources 2>/dev/null || true
dpkg-query -W esorex cpl-plugin-muse
printf 'PACKAGE_VERSIONS\n'
dpkg-query -W esorex cpl-plugin-muse
esorex --recipes | grep -E 'muse_(exp_combine|scipost_make_cube)'
printf 'inputs/reference.fits PIXTABLE_OBJECT\n' > reference.sof
esorex --output-dir=/var/tmp/dsg-reference/output muse_scipost_make_cube --resample=drizzle --pixfrac=0.6 reference.sof
find output -maxdepth 1 -name '*.fits' -type f -print -exec sha256sum '{}' \;
find output -name 'DATACUBE*.fits' -type f | grep -q .
cube="$(find output -maxdepth 1 -name 'DATACUBE*.fits' -type f -print -quit)"
test -n "$cube"
test "$(stat -c %s "$cube")" -le 5000000
echo DSG_FITS_BASE64_BEGIN > /dev/ttyS0
base64 -w 72 "$cube" > /dev/ttyS0
echo DSG_FITS_BASE64_END > /dev/ttyS0
echo DSG_REFERENCE_OK
