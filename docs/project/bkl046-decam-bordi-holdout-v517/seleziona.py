import hashlib
import itertools
import json
import re
import sys
import warnings
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

here = Path(__file__).parent
root = here.parent
plan = (here / "protocollo.json").read_bytes()
height, width = 4094, 2046
y, x = np.indices((height // 16, width // 16)).reshape(2, -1) * 16 + 8


def distance(y, x):
    return np.minimum.reduce([y, height - y, x, width - x])


target_dist = distance(y, x)
groups = defaultdict(list)
counts = Counter()
inventory = []
for folder in sorted(root.glob("BKL046-DECam-*")):
    if (not folder.is_dir() or not re.search(r"FITS|input", folder.name)
            or folder.name == "BKL046-DECam-bordi-FITS-v512"):
        continue
    for path in sorted(folder.glob("*-sci.fits")):
        name = path.name.removesuffix("-sci.fits")
        dq = folder / f"{name}-dq.fits"
        counts["scienceHeadersConsidered"] += 1
        if not dq.is_file():
            counts["noDq"] += 1
            continue
        with fits.open(path, lazy_load_hdus=True) as hdus:
            primary = hdus[0].header
            if (not str(primary.get("FILTER", "")).startswith("r ")
                    and primary.get("FILTER") != "r"):
                counts["notR"] += 1
                continue
            if primary.get("PROCTYPE") != "InstCal":
                counts["notInstCal"] += 1
                continue
            if "S12" not in hdus:
                counts["noS12"] += 1
                continue
            h = hdus["S12"].header
            if (h.get("NAXIS2"), h.get("NAXIS1"), h.get("DETSEC")) != (
                    height, width, "[10245:12284,18437:22524]"):
                counts["detectorGeometryDiffers"] += 1
                continue
            proposal = str(primary.get("PROPID", "")).strip()
            date = str(primary.get("DATE-OBS", ""))[:10]
            exposure = primary.get("EXPTIME")
            if not proposal or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or not exposure:
                counts["identityIncomplete"] += 1
                continue
            if proposal == "2023A-248307":
                counts["discoveryProposalExcluded"] += 1
                continue
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=FITSFixedWarning)
                wcs = WCS(h, naxis=2)
            if not wcs.has_celestial or not any(k.startswith("PV1_") for k in h):
                counts["wcsIneligible"] += 1
                continue
        key = (folder.name, proposal, date, float(exposure))
        groups[key].append((name, wcs))
        inventory.append({"directory": folder.name, "proposal": proposal, "date": date,
                          "exposureSeconds": float(exposure), "visit": name})

ranked = []
for (folder, proposal, date, exposure), rows in sorted(groups.items()):
    for (reference, rw), (target, tw) in itertools.permutations(rows, 2):
        counts["orderedPairs"] += 1
        try:
            u, v = rw.world_to_pixel_values(*tw.pixel_to_world_values(x, y))
        except Exception as error:
            raise RuntimeError(f"WCS mapping failed for {reference}, {target}") from error
        overlap = np.isfinite(u) & np.isfinite(v) & (distance(v, u) >= 256)
        edge = int((overlap & (target_dist < 64)).sum())
        center = int((overlap & (target_dist >= 256)).sum())
        if edge >= 24 and center >= 500:
            ranked.append({"directory": folder, "proposal": proposal, "date": date,
                           "exposureSeconds": exposure, "reference": reference, "target": target,
                           "edgeBlocks": edge, "centerBlocks": center})
ranked.sort(key=lambda r: (-r["edgeBlocks"], -r["centerBlocks"], r["target"], r["reference"], r["directory"]))
selected = []
for row in ranked:
    if any(row["proposal"] == old["proposal"] or row["date"] == old["date"] for old in selected):
        continue
    selected.append(row)
    if len(selected) == 3:
        break
print(json.dumps({"schema": "BKL046_DECAM_S12_HOLDOUT_GEOMETRY_V1",
                  "protocolSha256": hashlib.sha256(plan).hexdigest(),
                  "counts": dict(counts), "eligibleExposures": inventory, "rankedPairs": ranked,
                  "selected": selected, "sciencePixelsRead": False, "scientificClosure": False},
                 indent=2, sort_keys=True))
