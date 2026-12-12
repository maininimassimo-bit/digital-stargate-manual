import argparse
import csv
from datetime import datetime
import hashlib
from html import unescape
from io import BytesIO
import json
from pathlib import Path
import re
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

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def content(archive_id):
    return args.directory / "headers" / (archive_id.replace(":", "-") + ".html")

def table(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))

def html_header(archive_id):
    raw = content(archive_id).read_bytes()
    text = unescape(raw.decode("utf-8"))
    header = dict((name.strip(), value.strip().strip("'").strip())
                  for name, value in re.findall(r"^([A-Z][A-Z0-9 _-]*)\s*=\s*([^/\r\n]+)", text, re.M))
    assert header["ARCFILE"].split(".fits")[0] == archive_id
    matched = re.search(r"^EXTNAME\s*=\s*'OzPoz_table'.*?(?=^END\s*$|\Z)", text, re.M | re.S)
    assert matched
    allocation = dict((name, int(value)) for name, value in re.findall(r"^(ALLOCGUI|ALLOCOBJ|ALLOCSKY)\s*=\s*(\d+)", matched[0], re.M))
    assert len(allocation) == 3
    return header, allocation, sha(raw)

def allocation_result(archive_id):
    file = args.directory / "fits" / (archive_id.replace(":", "-") + ".fits")
    compressed = file.read_bytes()
    assert compressed[:2] == bytes((31, 157))
    raw = subprocess.run([str(args.uncompress), "-dc"], input=compressed, capture_output=True,
                         check=True, timeout=30).stdout
    with fits.open(BytesIO(raw), lazy_load_hdus=False) as hdus:
        assert hdus[0].header["ARCFILE"].split(".fits")[0] == archive_id
        tab = hdus["OzPoz_table"]
        assert tab.columns["RA"].unit == tab.columns["DEC"].unit == "degrees"
        types = np.char.strip(tab.data["TYPE"])
        selected = tab.data[types == "U"]
        assert 0 < len(selected) <= 8
        target = SkyCoord(77.168550912, -68.765462806, unit="deg", frame="fk5")
        coords = SkyCoord(selected["RA"], selected["DEC"], unit="deg", frame="fk5")
        distances = target.separation(coords).arcsec
        return {"sourceGiraffeSha256": sha(compressed), "uvesAllocationRows": len(selected),
                "nominalFibreRadiusArcsec": 0.5, "nearestArcsec": float(min(distances)),
                "nominalIntersections": int(np.count_nonzero(distances <= 0.5))}

uves = table(args.directory / "UVES580.csv")
companions = table(args.directory / "UVES580-pose-compagne-GIRAFFE.csv")
archived = {row["dp_id"] for row in table(args.directory / "LR6.csv") if row["prog_id"] == "093.D-0438(A)"}
assert len(uves) == len(companions) == 21
companion_data = {r["dp_id"]: (r, *html_header(r["dp_id"])) for r in companions}
pairs = []
paired = set()
for row in uves:
    archive_id = row["dp_id"]
    uh, allocation, digest = html_header(archive_id)
    assert float(uh["HIERARCH ESO INS GRAT2 WLEN"]) == 580
    started = datetime.fromisoformat(uh["DATE-OBS"])
    near = [(abs((started - datetime.fromisoformat(gh["DATE-OBS"])).total_seconds()), key, gh, ga, gs)
            for key, (r, gh, ga, gs) in companion_data.items()
            if r["ob_id"] == row["ob_id"] and gh["HIERARCH ESO TPL START"] == uh["HIERARCH ESO TPL START"]]
    near.sort(key=lambda hit: hit[0])
    assert near and near[0][0] < 30 and (len(near) < 2 or near[1][0] > 30)
    separation, key, gh, ga, gs = near[0]
    assert key not in paired and ga == allocation and row["prog_id"] == "093.D-0438(A)"
    paired.add(key)
    pairs.append({"uvesArchiveId": archive_id, "giraffeArchiveId": key, "obId": int(row["ob_id"]),
                  "startSeparationSeconds": separation, "uvesHeaderSha256": digest, "giraffeHeaderSha256": gs,
                  "companionAllocation": allocation_result(key) if key in archived else None})
assert len(paired) == 21
results = {"schema": "BKL046_NGC1850_UVES580_GIRAFFE_COMPANIONS_V1", "referenceId": "4661271076597871488",
           "nominalUvesMosaicNm": [476, 684], "pairedHeaderRecords": len(pairs),
           "directUvesScienceFibreTablesRead": 0,
           "giraffeCompanionTablesRead": sum(row["companionAllocation"] is not None for row in pairs),
           "noDirectUvesCoverageConclusion": True, "spectraExtracted": 0, "pairs": pairs}
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(results, indent=2, sort_keys=True, allow_nan=False), file=out)