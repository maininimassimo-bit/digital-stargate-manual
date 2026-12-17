"""Screen the published CTIO long slits against the frozen ACS apertures."""
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np


ROOT = Path(__file__).resolve().parent
CDS_PIN = "a826243da9dfe2e8e5e2c885e6b0538a293d44d447d50d132df0667ae14e0482"
NOIRLAB_RESPONSES = {
    "noirlab.json": ("64f56eea47a18fd273b3df56fe5d4936a20bf8d6f18a5567950003431367280e", 0),
    "noirlab-control.json": ("23d24bde7c55f47144417d8ca755876e0bc582115c004c19d2e85c37cd23300e", 5),
}
SLITS = [
    (3204, "EW", "2000-01-23", [600]),
    (3224, "EW", "2000-01-23", [600]),
    (3168, "EW", "2000-01-23", [600, 600]),
    (3058, "NS", "2000-01-22", [300, 300]),
    (3053, "NS", "2000-01-22", [300, 300]),
    (3157, "NS", "2000-01-22", [300, 300, 10]),
    (3223, "EW", "2000-01-23", [600]),
    (3120, "NS", "2000-01-22", [300, 300]),
    (3120, "EW", "2000-01-23", [600]),
]


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen source differs: {path.name}")
    return raw


def distance(positions, center, orientation, width):
    east, north = center.spherical_offsets_to(positions)
    if orientation == "EW":
        along, across = east, north
    elif orientation == "NS":
        along, across = north, east
    else:
        raise ValueError("Unexpected slit orientation")
    along = np.abs(along.arcsec)
    across = np.abs(across.arcsec)
    return along, across, np.hypot(np.maximum(along - 100, 0), np.maximum(across - width/2, 0))


def main(output):
    catalog = pinned(ROOT / "simbad.csv", CDS_PIN)
    stars = {int(row["catalog_id"].split()[1]): row
             for row in csv.DictReader(io.StringIO(catalog.decode("utf-8")))}
    if set(stars) != {spec[0] for spec in SLITS}:
        raise ValueError("Unexpected stellar identifiers")
    parent = ROOT.parent / "BKL046-N11B-Ricerca-Visite-F660N-20261209/verifica.py"
    pinned(parent, "5439ef96734d1346d793d891fe874dd1ef1a96e8f120b7fe202f822e4758d8ff")
    hla = runpy.run_path(str(parent))
    grid = hla["positions"]()
    if len(grid) != 87:
        raise ValueError("Unexpected independent aperture roster")
    positions = SkyCoord(*map(list, zip(hla["CENTER"], *grid)), unit="deg")
    visits = []
    for star, orientation, date, exposures in SLITS:
        source = stars[star]
        center = SkyCoord(float(source["ra"]), float(source["dec"]), unit="deg")
        along, across, offsets = distance(positions, center, orientation, 1.65)
        grid_indices = np.flatnonzero(offsets[1:] <= 0.6012)
        visits.append({
            "centralStar": f"PGMW {star}", "slitOrientation": orientation, "datePublished": date,
            "exposureSeconds": exposures, "starDegrees": [center.ra.deg, center.dec.deg],
            "scienceCenterAlongSlitArcsec": float(along[0]), "scienceCenterAcrossSlitArcsec": float(across[0]),
            "scienceCenterDistanceToNominalSlitArcsec": float(offsets[0]),
            "nominallyIntersectsScienceRadius5": bool(offsets[0] <= 5),
            "nominallyIntersectsScienceRadius0p6012": bool(offsets[0] <= 0.6012),
            "nominalRadius0p6012GridIntersections": grid_indices.tolist(),
            "minimumGridDistanceToNominalSlitArcsec": float(offsets[1:].min()),
            "actualPointingUnknown": True, "publicationReportsMultipleCenters": star == 3168,
        })
    # Check the distance-to-rectangle rule for interior, cross-slit and endpoint cases.
    center = SkyCoord(0, 0, unit="deg")
    shifted = center.spherical_offsets_by([0, 0, 103]*u.arcsec, [0, 3.825, 4.825]*u.arcsec)
    np.testing.assert_allclose(distance(shifted, center, "EW", 1.65)[2], [0, 3, math.hypot(3, 4)],
                               rtol=0, atol=1e-8)
    queries = {}
    for leaf, (digest, expected_count) in NOIRLAB_RESPONSES.items():
        metadata, *matches = json.loads(pinned(ROOT / leaf, digest))
        if not {"META", "PARAMETERS", "HEADER"} <= metadata.keys() or len(matches) != expected_count:
            raise ValueError(f"Unexpected archive response: {leaf}")
        queries[leaf] = {"sha256": digest, "returnedRows": len(matches)}
    report = {"protocol": "BKL046_N11B_CTIO_ECHELLE_NOMINAL_SLIT_COVERAGE_V1",
              "catalogSha256": CDS_PIN, "slitHalfLengthArcsec": 100, "slitWidthArcsec": 1.65,
              "gridApertures": 87, "scienceCenterDegrees": list(hla["CENTER"]),
              "journalEntries": visits, "recordedPointingOrMasksRead": False,
              "publicArchiveResponses": queries,
              "spectraAcquired": 0, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
