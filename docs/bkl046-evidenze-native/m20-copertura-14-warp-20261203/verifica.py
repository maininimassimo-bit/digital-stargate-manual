from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import sys


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return data


def main():
    runtime, directory, points, cutouts = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    points_sha = "967469e937d20fd8fdd87f7cfcfcbaeffed590119f8136ca008ec091db33c5bd"
    cutouts_sha = "a16982d410b230b159b8920234564ce416b1265671306fc7d42dafca3faa6dca"
    fields = json.loads(pinned(points, points_sha))["fields"]
    lookup = json.loads(pinned(cutouts / "copertura-rimanente.json", cutouts_sha))
    epochs = [epoch for epoch, patches in lookup["geometricCommonAfterDECam"].items()
              if max(patches.values()) < 8]
    if epochs != ["56068.50457", "56175.25006", "56175.25986", "56532.28205", "56532.29196"]:
        raise ValueError("Unexpected group from archived four-exposure screen")

    patches = {"center": None, "outer01": (0, 1), "outer11": (1, 1)}
    coverage = {}
    for label, patch in patches.items():
        field = fields["center" if patch is None else "outer"]
        x, y = np.asarray(field["x"]), np.asarray(field["y"])
        region = np.ones(x.shape, dtype=bool) if patch is None else ((x // 21 == patch[0]) & (y // 21 == patch[1]))
        gx, gy = x[region], y[region]
        if len(gx) != 441:
            raise ValueError(f"Unexpected grid {label}")
        center = 10 if patch is None else 31
        wcs = WCS(naxis=2)
        wcs.wcs.crval = (270.53042606668174, -22.98215669016691) if patch is None else (270.2856210503295, -23.206966123595173)
        wcs.wcs.crpix = [1, 1]
        wcs.wcs.cdelt = [1, 1]
        wcs.wcs.ctype = ["RA---TAN", "DEC--TAN"]
        sky = wcs.pixel_to_world((gx-center)*(.6/257), (gy-center)*(.6/257)).icrs
        for epoch in epochs:
            info = lookup["results"][epoch][label]["asset"]
            with fits.open(BytesIO(pinned(cutouts / info["file"], info["sha256"]))) as image:
                hdu = image[0]
                if str(hdu.header.get("FPA.FILTER", "")).split(".")[0] != "r" or hdu.shape != (800, 800):
                    raise ValueError(f"Unexpected FITS {info['file']}")
                px, py = WCS(hdu.header).celestial.world_to_pixel(sky)
                valid = np.flatnonzero(np.isfinite(px) & np.isfinite(py) & (px >= 0) & (py >= 0) & (px < 799) & (py < 799))
                ix, iy = np.floor(px[valid]).astype(int), np.floor(py[valid]).astype(int)
                finite = np.logical_and.reduce([np.isfinite(hdu.data[iy+dy, ix+dx]) for dx, dy in product(range(2), repeat=2)])
                geometric = np.zeros(gx.shape, dtype=bool)
                geometric[valid[finite]] = True
            for day, obs in field["nights"].items():
                decam = np.logical_and.reduce([np.isfinite(np.asarray(row[index], dtype=float)[region])
                                               for row in obs["epochs"].values() for index in (1, 2)])
                keep = geometric & decam
                coverage[day, epoch, label] = {(a, b) for a, b in product(range(4), repeat=2)
                   if np.count_nonzero(keep & ((gx % 21) // 5 == a) & ((gy % 21) // 5 == b)) >= 8}
    cases = []
    for day, epoch, label in sorted(coverage):
        if label == "center":
            continue
        overlap = sorted(coverage[day, epoch, "center"] & coverage[day, epoch, label])
        cases.append(dict(day=day, epoch=epoch, region=label, subtiles=overlap,
                          upperBound=len(overlap), requiresFullMask=len(overlap) >= 8))
        print(day, epoch, label, len(overlap))
    result = dict(schema="BKL046_M20_PS1_WARP_NIGHT_UPPER_BOUND_V1", pointsSha256=points_sha,
                  cutoutIndexSha256=cutouts_sha, minimumMatchedSubtiles=8, minimumSamplesPerSubtile=8,
                  additionalQualityFiltersApplied=False, cases=cases, scientificClosures=0, pixInsightStarted=False)
    with (directory / "copertura-per-notte.json").open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
