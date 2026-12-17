"""Screen archival ACS visit overlaps for an independent detector-position comparison."""
from datetime import datetime
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np


ROOT = Path(__file__).resolve().parent
QUERIES = {
    "Orion": ("83.82208,-5.39111", "ee2e06c773953b9fd4fe8e8a335cc8b8ca123e974665e4695ad4e79bd6836d89"),
    "M82": ("148.96846,69.6797", "0d3809cd07c746a29d8660b9d7c1acba368dcfd5ab7e7059a178d2e5d945c86a"),
    "M31": ("10.6847,41.26875", "6a94fbd6ed9f8e119173d56e6135a0ced0c968776a61c203110a72fb4d1f0228"),
    "Kepler": ("262.66375,-21.49", "0dc3d262017ee10116a6af2add9bce82de7284cdf5047ac276df3bc790d1cd43"),
}
BASE = "https://hla.stsci.edu/cgi-bin/hlaSIAP.cgi?POS={}&SIZE=0.25&inst=acs"
STEP = 2.


def visit_rows(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen HLA response differs: {path.name}")
    document = ET.fromstring(raw)
    if any(node.get("name") == "QUERY_STATUS" and node.get("value") != "OK"
           for node in document.findall(".//{*}INFO")):
        raise ValueError("Invalid or truncated HLA result")
    names = [field.attrib["name"] for field in document.findall(".//{*}FIELD")]
    rows = [dict(zip(names, (col.text for col in row), strict=True)) for row in document.findall(".//{*}TR")]
    candidates = {}
    for row in rows:
        if (row["Detector"], row["Level"]) != ("ACS/WFC", "2") or row["Spectral_Elt"] not in ("F658N", "F660N"):
            continue
        key = row["PropID"], row["VisitNum"], row["Spectral_Elt"]
        if key in candidates:
            raise ValueError(f"Duplicate HLA visit key: {path.name}")
        candidates[key] = row
    return len(rows), candidates


def polygon(row, center):
    text = row["regionSTCS"].strip()
    components = re.split(r"\bPolygon\s+J2000\s+", text, flags=re.IGNORECASE)
    if components[0] or len(components) < 2:
        raise ValueError("Unsupported nominal footprint representation")
    result = []
    for columns in components[1:]:
        corners = np.array(columns.split(), dtype=float).reshape(-1, 2)
        coords = SkyCoord(corners[:, 0], corners[:, 1], unit="deg")
        x, y = center.spherical_offsets_to(coords)
        result.append(np.column_stack((x.arcsec, y.arcsec)))
    return result


def is_inside(x, y, corners):
    inside = np.zeros(x.shape, dtype=bool)
    for (x0, y0), (x1, y1) in zip(corners, np.roll(corners, 1, axis=0), strict=True):
        if y1 != y0:
            vertical = (y0 > y) != (y1 > y)
            inside ^= vertical & (x < x0 + (y-y0)*(x1-x0)/(y1-y0))
    return inside


def common_grid(corners):
    vertices = [np.concatenate(visit) for visit in corners]
    lo = np.max([part.min(axis=0) for part in vertices], axis=0)
    hi = np.min([part.max(axis=0) for part in vertices], axis=0)
    if np.any(hi <= lo):
        return np.empty((0, 2))
    x, y = np.meshgrid(*(np.arange(np.ceil(a/STEP)*STEP, b, STEP) for a, b in zip(lo, hi, strict=True)))
    within = np.logical_and.reduce([np.logical_or.reduce([is_inside(x, y, piece) for piece in visit])
                                    for visit in corners])
    return np.column_stack((x[within], y[within]))


def overlap(corners):
    lattice = common_grid(corners)
    if not len(lattice):
        return 0, None
    return len(lattice), np.mean(lattice, axis=0).tolist()


def scan_region(name, reference, digest):
    count, frames = visit_rows(ROOT / f"{name}.xml", digest)
    center = SkyCoord(*map(float, reference.split(",")), unit="deg")
    polygons = {key: polygon(row, center) for key, row in frames.items()}
    red = {key: row for key, row in frames.items() if key[-1] == "F660N"}
    visits = [{"program": key[0], "visit": key[1], "dataset": row["Dataset"], "target": row["Target"],
               "utc": row["StartTime"], "exposures": int(row["NExposures"]),
               "hasMatchedVisitF658N": (*key[:2], "F658N") in frames}
              for key, row in sorted(red.items())]
    paired = []
    for key1, key2 in combinations(sorted(red), 2):
        n_red, _ = overlap([polygons[key1], polygons[key2]])
        if n_red == 0:
            continue
        blue1, blue2 = ((*key[:2], "F658N") for key in (key1, key2))
        n_both, at = (overlap([polygons[key1], polygons[key2], polygons[blue1], polygons[blue2]])
                      if blue1 in frames and blue2 in frames else (None, None))
        rows = [red[key] for key in (key1, key2)]
        times = [datetime.fromisoformat(row["StartTime"]) for row in rows]
        center_candidates = SkyCoord([float(row["RA"]) for row in rows], [float(row["DEC"]) for row in rows], unit="deg")
        center_distance = float(center_candidates[0].separation(center_candidates[1]).arcsec)
        candidate = None
        if at is not None:
            location = center.spherical_offsets_by(at[0]*u.arcsec, at[1]*u.arcsec)
            candidate = [float(location.ra.deg), float(location.dec.deg)]
        paired.append({"datasets": [row["Dataset"] for row in rows],
                       "matchedF658n": [frames[key]["Dataset"] for key in (blue1, blue2)] if n_both is not None else [],
                       "daysBetweenStarts": abs((times[0] - times[1]).total_seconds())/86400,
                       "catalogCenterSeparationArcsec": center_distance,
                       "f660nOverlapSamples": n_red, "bothFiltersOverlapSamples": n_both,
                       "commonGridCentroidDegrees": candidate})
    return {"query": BASE.format(reference), "responseSha256": digest, "returnedRows": count,
            "f660nVisits": visits, "pairs": paired}


def main(output):
    square = np.array([[-2., -2.], [2., -2.], [2., 2.], [-2., 2.]])
    shared, center = overlap([[square], [square + [2, 0]]])
    if shared != 2 or center != [0., -1.]:
        raise ValueError("Overlap control differs")
    report = {"protocol": "BKL046_ACS_F660N_CALIBRATION_CANDIDATE_COVERAGE_V1",
              "gridSpacingArcsec": STEP, "targets": {name: scan_region(name, *query) for name, query in QUERIES.items()},
              "pixelDetectorGeometryVerified": False, "measuredFluxChanges": False,
              "localPassbandCalibrated": False, "scientificClosure": False, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
