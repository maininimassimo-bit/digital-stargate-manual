"""Screen the two-visit ACS FLT detector footprints using their stored WCS."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

base = Path(__file__).resolve().parent
grid_samples = 17
margin = 36


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def geometry(root, record):
    path = base / "flt" / f"{root}_flt.fits"
    with path.open("rb") as stream:
        require(path.stat().st_size == record["bytes"] and
                file_digest(stream, "sha256").hexdigest() == record["sha256"], root)
    with fits.open(path, memmap=False) as hdus:
        planes = {}
        for science in (h for h in hdus if h.name == "SCI"):
            hdr = science.header
            chip = hdr["CCDCHIP"]
            width, height = hdr["NAXIS1"], hdr["NAXIS2"]
            wcs = WCS(hdr, fobj=hdus)
            require((width, height) == (4096, 2048) and chip not in planes and
                    wcs.has_celestial and wcs.has_distortion, (root, chip))
            planes[chip] = (wcs, width, height)
    require(set(planes) == {1, 2}, root)
    return planes


def sample(source, target):
    result = {}
    for chip, (wcs, width, height) in sorted(source.items()):
        x = np.linspace(margin, width-1-margin, grid_samples)
        y = np.linspace(margin, height-1-margin, grid_samples)
        origin = np.stack(np.meshgrid(x, y), axis=-1).reshape((-1, 2))
        world = wcs.all_pix2world(origin, 0)
        inverse = wcs.all_world2pix(world, 0, tolerance=1e-6, maxiter=40, quiet=True)
        delta = np.linalg.norm(inverse-origin, axis=1)
        require(np.isfinite(delta).all() and delta.max() < 1e-3, "Source WCS round trip")
        masked = {}
        for dest, (other, w, h) in sorted(target.items()):
            projected = other.all_world2pix(world, 0, tolerance=1e-6, maxiter=40, quiet=True)
            finite = np.isfinite(projected).all(axis=1)
            inside = finite & (projected[:, 0] >= margin) & (projected[:, 0] <= w-1-margin)
            inside &= (projected[:, 1] >= margin) & (projected[:, 1] <= h-1-margin)
            restored = other.all_pix2world(projected[inside], 0)
            error = restored - world[inside]
            error[:, 0] = (error[:, 0] + 180) % 360 - 180
            require(np.isfinite(error).all() and np.all(np.abs(error) < 1e-7),
                    (chip, dest, "Target WCS round trip"))
            masked[dest] = inside
        require(not np.any(masked[1] & masked[2]), "Ambiguous chip mapping")
        result[str(chip)] = dict(originPoints=len(origin),
                                 targetChipCounts={str(c): int(v.sum()) for c, v in masked.items()},
                                 outside=int((~(masked[1] | masked[2])).sum()),
                                 sourceRoundtripMaxPix=float(delta.max()))
    return result


def main():
    acquisition = json.loads((base / "manifest-acquisizione.json").read_bytes())
    fields = {}
    for oid, row in acquisition["exposures"].items():
        fields.setdefault(row["target"], []).append(oid)
    require(len(fields) == 3 and all(len(roots) == 2 for roots in fields.values()), fields)
    report = {}
    for field, (first, second) in sorted(fields.items()):
        a, b = (geometry(root, acquisition["files"][f"{root}_flt.fits"]) for root in (first, second))
        report[field] = {f"{first}_to_{second}": sample(a, b),
                         f"{second}_to_{first}": sample(b, a)}
    result = dict(scope="Stored ACS/WFC FLT detector WCS footprint screen",
                  gridSamplesPerAxis=grid_samples, marginPx=margin, fields=report,
                  astrometricMatchesMeasured=False, photometryQualified=False)
    out = base / "riscontro-geometria-flt.json"
    data = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if sys.argv[1:] == ["--verify"]:
        require(out.read_bytes() == data, "Reproduction differs")
    else:
        require(not sys.argv[1:], "Unknown arguments")
        with out.open("xb") as stream:
            stream.write(data)
    print(json.dumps({f: {k: sum(x["originPoints"]-x["outside"] for x in v.values())
                          for k, v in directions.items()} for f, directions in report.items()}))


if __name__ == "__main__":
    main()
