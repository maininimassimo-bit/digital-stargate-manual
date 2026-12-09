"""Screen the Orion overlap for a matched same-CCD displacement."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io.fits import Header
from astropy import units as u
from astropy.wcs import WCS
import numpy as np

from verifica import common_grid, polygon, QUERIES, visit_rows


ROOT = Path(__file__).resolve().parent
MARGIN = 50


def detector_points(receipt, coords):
    chip = np.zeros(len(coords), dtype=int)
    projected_x = np.full(len(coords), np.nan)
    for label in ("SCI1", "SCI2"):
        field = receipt["headers"][label]
        raw = (ROOT / field["file"]).read_bytes()
        if sha256(raw).hexdigest() != field["sha256"]:
            raise ValueError("Archived extension differs")
        header = Header.fromstring(raw.decode("ascii"))
        for key in list(header):
            if key.startswith(("CPDIS", "DP1", "DP2", "D2IM", "DET2IM")):
                del header[key]
        x, y = WCS(header).celestial.world_to_pixel(coords)
        keep = ((x >= MARGIN) & (y >= MARGIN) & (x < header["NAXIS1"] - MARGIN)
                & (y < header["NAXIS2"] - MARGIN))
        if np.any(keep & (chip != 0)):
            raise ValueError("Ambiguous detector chip")
        chip[keep] = header["CCDCHIP"]
        projected_x[keep] = x[keep]
    return chip, projected_x


def main(output):
    region, digest = QUERIES["Orion"]
    _, frames = visit_rows(ROOT / "Orion.xml", digest)
    center = SkyCoord(*map(float, region.split(",")), unit="deg")
    receipts = json.loads((ROOT / "riscontro-header.json").read_bytes())["exposureReceipts"]
    comparisons = []
    for v1, v2 in (("02", "04"), ("02", "06"), ("04", "06")):
        rows = [frames["13419", visit, band] for visit in (v1, v2) for band in ("F658N", "F660N")]
        lattice = common_grid([polygon(row, center) for row in rows])
        points = center.spherical_offsets_by(lattice[:, 0]*u.arcsec, lattice[:, 1]*u.arcsec)
        paired = [[detector_points(row, points) for row in receipts if row["visit"] == visit] for visit in (v1, v2)]
        if any(len(node) != 4 for node in paired):
            raise ValueError("Incomplete visit-control cohort")
        chips = np.array([[item[0] for item in visit] for visit in paired])
        xs = np.array([[item[1] for item in visit] for visit in paired])
        common = np.all(chips != 0, axis=(0, 1)) & np.all(chips == chips[:, :1], axis=(0, 1))
        same = common & (chips[0, 0] == chips[1, 0])
        dx = np.abs(xs[1].mean(axis=0) - xs[0].mean(axis=0))
        entry = {"visits": [v1, v2], "nominalBothFiltersGrid": len(lattice),
                 "validAllExposuresWithMargin": int(common.sum()), "sameCcdAllExposures": int(same.sum()),
                 "sameCcdDisplacementsAtLeast2000Px": int((same & (dx >= 2000)).sum()),
                 "sameCcdMaximumDisplacementPx": float(dx[same].max()) if same.any() else None}
        if same.any():
            idx = np.flatnonzero(same)[np.argmax(dx[same])]
            entry["largestSameCcdShiftControl"] = {
                "icrsDegrees": [float(points[idx].ra.deg), float(points[idx].dec.deg)],
                "chip": int(chips[0, 0, idx]), "xPixelsAllExposures": xs[:, :, idx].tolist()}
        comparisons.append(entry)
    result = {"program": 13419, "pixelMargin": MARGIN, "approximateSipWcsWithoutLookupTables": True,
              "visitPairs": comparisons, "photometryMeasured": False,
              "localPassbandCalibrated": False, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
