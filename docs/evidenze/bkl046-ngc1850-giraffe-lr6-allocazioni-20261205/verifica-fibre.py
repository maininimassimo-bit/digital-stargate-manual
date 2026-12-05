import argparse
import csv
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser()
for name in ("directory", "runtime", "uncompress", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
from astropy.coordinates import SkyCoord
from astropy.io import fits
import numpy as np

reference = SkyCoord(77.168550912, -68.765462806, unit="deg", frame="fk5")
roster = args.directory / "LR6.csv"
with roster.open(encoding="utf-8-sig", newline="") as stream:
    exposures = list(csv.DictReader(stream))
assert len(exposures) == len({row["dp_id"] for row in exposures}) == 17
result = []
for row in exposures:
    archive_id = row["dp_id"]
    file = args.directory / "fits" / (archive_id.replace(":", "-") + ".fits")
    compressed = file.read_bytes()
    assert compressed[:2] == bytes((31, 157))
    raw = subprocess.run([str(args.uncompress), "-dc"], input=compressed, capture_output=True,
                         check=True, timeout=30).stdout
    with fits.open(BytesIO(raw), lazy_load_hdus=False) as hdus:
        h = hdus[0].header
        assert h["ARCFILE"].split(".fits")[0] == archive_id
        assert h["ESO OBS PROG ID"] == row["prog_id"]
        assert h["ESO INS GRAT WLEN"] == 682.2
        path = h["ESO INS PATH"].upper()
        science_type, radius = {"IFU": ("I", (2**2 + 3**2)**0.5 / 2),
                                "MEDUSA": ("M", 0.6)}[path]
        table = hdus["OzPoz_table"]
        rows = table.data
        assert table.columns["RA"].unit == table.columns["DEC"].unit == "degrees"
        types = np.char.strip(rows["TYPE"])
        usable = np.flatnonzero(types == science_type)
        assert usable.size
        coords = SkyCoord(rows["RA"][usable], rows["DEC"][usable], unit="deg", frame="fk5")
        distances = reference.separation(coords).arcsec
        idx = int(np.argmin(distances))
        record = rows[usable[idx]]
        result.append({"archiveId": archive_id, "program": row["prog_id"], "mode": path,
                       "fileSha256": hashlib.sha256(compressed).hexdigest(),
                       "allocationTypes": dict(Counter(types)), "nominalRadiusBoundArcsec": radius,
                       "nearest": {"label": str(record["OBJECT"]).strip(),
                                   "button": int(record["BUTTON"]), "distanceArcsec": float(distances[idx]),
                                   "inToleranceRaw": str(record["IN_TOL"]).strip()},
                       "nominalAllocationsIntersecting": int(np.count_nonzero(distances <= radius))})
report = {"schema": "BKL046_NGC1850_GIRAFFE_LR6_ALLOCATION_V1", "referenceId": "4661271076597871488",
          "referenceFK5Degrees": [77.168550912, -68.765462806], "exposures": result,
          "nominalIntersections": sum(r["nominalAllocationsIntersecting"] for r in result),
          "extractedSpectra": 0, "spectralFluxCalibrated": False}
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)