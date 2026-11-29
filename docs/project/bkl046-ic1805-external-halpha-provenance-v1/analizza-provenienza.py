from collections import Counter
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

    sky = sky_for(binned)
    spacing = {axis: float(np.median(sky.separation(sky_for(binned + shift)).arcmin))
               for axis, shift in (("x", [cell, 0]), ("y", [0, cell]))}
    protocol = dict(schema="BKL046_IC1805_EXTERNAL_HALPHA_PROVENANCE_V1",
                    axes=["DIFFUSE_BACKGROUND/1", "DIFFUSE_BACKGROUND/3"],
                    geometrySha256=geometry_hash, gaiaSha256=gaia_hash,
                    sourceHeaderSha256=header_hash, nominalResolutionArcmin=6,
                    minimumPerPartition=12,
                    scope="Provenance bits at fixed cell centers. Count VTSS support in four edge and two parity splits. The evaluated image intensities are not sampled.")
    freeze(base / "protocollo-provenienza.json", protocol)

    x, y = grid.T
    parity = (x + y) % 2
    held_out = {"parity0": parity == 1, "parity1": parity == 0, "left": x < 2,
                "right": x >= 14, "top": y < 2, "bottom": y >= 10}
    path = base / "lambda_mollweide_halpha_mask_fwhm06_0512.fits"
    with fits.open(path) as hdus:
        wcs = WCS(image_hdu(hdus).header).celestial
        projected = np.column_stack(wcs.world_to_pixel(sky))
        pixels = np.floor(projected + 0.5).astype(int)
        if not np.isfinite(projected).all() or not (
                (pixels >= 0).all() and (pixels < np.array(image_hdu(hdus).data.shape[::-1])).all()):
            raise ValueError("Cell outside provenance grid")
        mask = image_hdu(hdus).data[pixels[:, 1], pixels[:, 0]]
    result = dict(schema="BKL046_IC1805_EXTERNAL_HALPHA_PROVENANCE_V1",
                  maskSha256=digest(path), geometrySha256=geometry_hash, gaiaSha256=gaia_hash,
                  medianCenterSpacingArcmin=spacing, totalCells=len(grid),
                  distinctProjectedPixels=len(set(map(tuple, pixels.tolist()))),
                  galacticCenterDeg=[float(np.median(sky.l.deg)), float(np.median(sky.b.deg))],
                  rawProvenanceMaskValues=dict(Counter(str(int(v)) for v in mask)),
                  surveyBitCounts=dict(WHAM=int(np.count_nonzero(mask & 1)),
                                       VTSS=int(np.count_nonzero(mask & 2)),
                                       SHASSA=int(np.count_nonzero(mask & 4))),
                  nativeExecutions=0, scienceClosures=0)
    vtss = (mask & 2) != 0
    support = {name: dict(trainingCells=int(np.count_nonzero(vtss & ~held)),
                          validationCells=int(np.count_nonzero(vtss & held)))
               for name, held in held_out.items()}
    result["vtssFolds"] = support
    result["vtssPassesSpatialMinimum"] = all(
        min(fold.values()) >= protocol["minimumPerPartition"] for fold in support.values())
    freeze(base / "provenienza-geometria.json", result)
    print(json.dumps(result))

if __name__ == '__main__':
    main()
