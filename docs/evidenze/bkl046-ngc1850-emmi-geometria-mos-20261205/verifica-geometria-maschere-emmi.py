import argparse
import csv
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re

parser = argparse.ArgumentParser()
for name in ("directory", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
pattern = re.compile(r"^([A-Z][A-Z0-9 _-]*)\s*=\s*(?:'([^'\r\n]*)'|([^/\r\n]+))", re.M)
prefix = "HIERARCH ESO INS OPTI-3 "
grism = "HIERARCH ESO INS OPTI-9 "
direct_images = ["ONTT.1993-01-03T02:31:18.000", "ONTT.1993-01-04T02:36:54.000",
                 "ONTT.1993-01-04T02:39:15.000", "ONTT.1996-01-24T06:16:57.000"]

def header(archive_id):
    leaf = archive_id.replace(":", "-") + ".html"
    raw = (args.directory / "emmi-headers" / leaf).read_bytes()
    h = {key.strip(): (string or value).strip() for key, string, value in pattern.findall(unescape(raw.decode("utf-8")))}
    assert h["ARCFILE"].split(".fits")[0] == archive_id
    return h, sha256(raw).hexdigest()

def detector(h):
    det = "HIERARCH ESO DET FRAM "
    return {"size": [int(h["NAXIS1"]), int(h["NAXIS2"])],
            "origin": [float(h[det + "CRVAL1"]), float(h[det + "CRVAL2"])],
            "binning": [float(h[det + "CDELT1"]), float(h[det + "CDELT2"])]}

def slitlets(h):
    grid = {key.removeprefix(prefix): float(value) for key, value in h.items()
            if key.startswith(prefix) and re.fullmatch(r"[XY]\d+", key.removeprefix(prefix))}
    count = len(grid)//2
    assert len(grid) == count*2 > 0
    return [[grid[f"X{i}"], grid[f"Y{i}"]] for i in range(1, count+1)]

groups = {2: [], 3: []}
with (args.directory / "emmi-mos-sequenza-mjd.csv").open(newline="", encoding="utf-8-sig") as file:
    rows = list(csv.DictReader(file))
for row in rows:
    matched = re.search(r"MOS([23]) (?:ILLUM|GR5|GR#5 HE)$", row["object"])
    if not matched:
        continue
    index = int(matched[1])
    h, digest = header(row["dp_id"])
    assert int(h[prefix + "NO"]) == index and h[prefix + "NAME"] == "MOS"
    groups[index].append({"archiveId": row["dp_id"], "object": row["object"], "class": row["dp_cat"],
                          "sha256": digest, "disperser": h[grism + "TYPE"], "detector": detector(h),
                          "punchSizeMetres": [float(h[prefix + k]) for k in ("DIMX", "DIMY")],
                          "slitlets": slitlets(h)})
masks = {}
for index, items in groups.items():
    science = [r for r in items if r["class"] == "SCIENCE"]
    direct_masks = [r for r in items if r["class"] == "CALIB" and r["disperser"] == "FREE"]
    assert science and direct_masks
    baseline = science[0]
    for r in items:
        assert r["slitlets"] == baseline["slitlets"] and r["punchSizeMetres"] == baseline["punchSizeMetres"]
        assert r["detector"] == baseline["detector"]
    masks[index] = {"listedSlitlets": len(baseline["slitlets"]), "scienceFiles": len(science),
                    "undispersedMaskFiles": len(direct_masks), "detector": baseline["detector"],
                    "punchSizeMetres": baseline["punchSizeMetres"], "slitletCentersPixel": baseline["slitlets"],
                    "members": [{k: v for k, v in r.items() if k not in ("slitlets", "detector", "punchSizeMetres")} for r in items]}
controls = []
for archive_id in direct_images:
    h, digest = header(archive_id)
    assert h[prefix + "TYPE"] == h[grism + "TYPE"] == "FREE"
    controls.append({"archiveId": archive_id, "sha256": digest, "object": h["OBJECT"],
                     "detector": detector(h), "telescopePointingDegrees": [float(h["RA"]), float(h["DEC"])]})
report = {"schema": "BKL046_NGC1850_EMMI_MASK_HEADER_GEOMETRY_V1", "masks": masks, "directImageControls": controls,
          "confirmedPixelDesignOnly": True, "slitletSkyWcsEstablished": False,
          "source617CoverageVerified": False, "extractedSpectra": 0}
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)