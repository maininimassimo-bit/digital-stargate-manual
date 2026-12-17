from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, sys.argv.pop(1))

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def image_hdu(hdus):
    image, = (hdu for hdu in hdus if hdu.header.get("NAXIS") == 2 and hdu.is_image)
    return image


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def checked_json(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Input changed: {path}")
    return json.loads(raw)


def freeze(path, result):
    data = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def main():
    base, geometry_file, gaia_file, capture = map(Path, sys.argv[1:])
    geometry_hash = "c927342ac9b9a1755034adb45cd060a4345861bd3683ed6d1ab14f2fd9bfe61a"
    gaia_hash = "e205be51911ba9d4ea5a8132c0ec2dc2133f5049049e02da0f0531be75912071"
    geometry = checked_json(geometry_file, geometry_hash)
    gaia = checked_json(gaia_file, gaia_hash)
    if not gaia["associationPassed"] or digest(capture) != geometry["captureZip"]:
        raise ValueError("IC 1805 certificate or capture changed")
    with ZipFile(capture) as archive, archive.open(gaia["field"]["fitsMember"]) as stream:
        header = fits.Header.fromfile(stream)
    header_hash = sha256(header.tostring().encode("ascii")).hexdigest()
    if header_hash != gaia["inputs"]["header"]:
        raise ValueError("FITS astrometric header changed")

    grid = np.array([(x, y) for y in range(12) for x in range(16)])
    cell = geometry["cell"]
    if geometry["shape"] != [16 * cell, 12 * cell]:
        raise ValueError("Grid dimensions changed")
    binned = grid * cell + (cell - 1) / 2 + geometry["origin"]
    shape = np.array(gaia["field"]["shape"])
    affine = np.array(gaia["associations"]["affine"])
    signs = np.array(gaia["associations"]["reflection"])
    if abs(np.linalg.det(affine[1:])) < 1:
        raise ValueError("Degenerate astrometric transform")
    image_wcs = WCS(header, naxis=2)

    def sky_for(points):
        projected = ((points - affine[0]) @ np.linalg.inv(affine[1:])) * 1024 + shape / 4
        mirror_center = (shape / 2 - 1) / 2
        projected = (projected - mirror_center) * signs + mirror_center
        native = 2 * projected + 0.5
        return image_wcs.pixel_to_world(*native.T).galactic

    fractions = np.linspace(-0.5, 0.5, 9)
    offsets = np.array([(x, y) for y in fractions for x in fractions])
    sample_sky = sky_for((binned[:, None, :] + offsets * cell).reshape(-1, 2))
    index = base / "igaps-images.fits.gz"
    index_hash = "dd3dbb16d8950b2d9ef445870e05e5d2823c27e456b489a3c04aeb050a514342"
    if digest(index) != index_hash:
        raise ValueError("IGAPS image index changed")
    ra, dec = sample_sky.icrs.ra.deg, sample_sky.icrs.dec.deg
    with fits.open(index, memmap=False) as hdus:
        table = hdus[1].data
        criterion = (table["ra_min"] <= ra.max()) & (table["ra_max"] >= ra.min())
        criterion &= (table["dec_min"] <= dec.max()) & (table["dec_max"] >= dec.min())
        rows = table[criterion].copy()
    use = []
    for row in rows:
        band = row["band"].strip()
        if band not in ("halpha", "r_i", "i") or not row["uni_cal"] or row["qcgrade"].strip() == "D":
            continue
        inside = (ra >= row["ra_min"]) & (ra <= row["ra_max"]) & (
            dec >= row["dec_min"]) & (dec <= row["dec_max"])
        if inside.any():
            bbox = [float(row[k]) for k in ("ra_min", "ra_max", "dec_min", "dec_max")]
            use.append(dict(run=int(row["run"]), ccd=int(row["ccd"]), band=band,
                            field=row["fieldid"].strip(), utc=row["utstart"].strip(),
                            grade=row["qcgrade"].strip(), confmap=row["confmap"].strip(),
                            photzp=float(row["photzp"]), bbox=bbox))
    report = dict(schema="BKL046_IC1805_IGAPS_DISCOVERY_V1", source="http://www.star.ucl.ac.uk/IGAPS/data/images/igaps-images.fits.gz",
                  indexSha256=index_hash, geometrySha256=geometry_hash, gaiaSha256=gaia_hash,
                  sourceHeaderSha256=header_hash, boxMatches=len(rows), rows=use)
    freeze(base / "candidati.json", report)
    print(len(rows),len(use),[(band,sum(row["band"]==band for row in use)) for band in ("halpha","r_i","i")],
          len({row["confmap"] for row in use}))


if __name__ == "__main__":
    main()

