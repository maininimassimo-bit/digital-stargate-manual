"""Confirm the locked ZTF M20 exposure identities and footprints."""
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def read_footprint(root, item, expected, target):
    ref = item["ref"]
    name = f"ztf_{ref}_000282_zr_c11_o_q2_sciimg.fits"
    require(item["file"] == name, f"UNEXPECTED_FILENAME {ref}")
    raw = (root / name).read_bytes()
    require(digest(raw) == item["sha256"], f"FITS_HASH {ref}")
    decompressed = gzip.decompress(raw) if raw.startswith(bytes((31,139))) else raw
    with fits.open(BytesIO(decompressed), memmap=False) as image:
        header = image[0].header
        shape = image[0].data.shape
        require((header["FIELDID"], header["CCDID"], header["QID"], header["FILTERID"]) ==
                (282, 11, 2, 2), f"FITS_DETECTOR {ref}")
        require(abs(header["OBSJD"] - float(expected["obsjd"])) < 1e-6 and
                header["EXPTIME"] == 30, f"FITS_OBSERVATION {ref}")
        y_size, x_size = shape
        x, y = map(float, WCS(header).celestial.world_to_pixel(target))
        require(np.isfinite([x, y]).all(), f"FITS_WCS {ref}")
        require(-.5 <= x < x_size - .5 and -.5 <= y < y_size - .5, f"M20_OUTSIDE {ref}")
    return dict(ref=ref, sha256=item["sha256"], targetPixel=[x, y], dimensions=[x_size,y_size])


def main(root, output):
    plan_raw = (root / "piano.json").read_bytes()
    plan_hash = digest(plan_raw)
    require(plan_hash == "8cc07cef9ed8a4844d37f47549f3ca17523c31e792b939ad69dbf0c7f8dd3ce6",
            "UNEXPECTED_SELECTION")
    plan = json.loads(plan_raw)
    raw = (root / "metadati.csv").read_bytes()
    require(digest(raw) == plan["pins"]["metadataSha256"], "METADATA_HASH")
    expected = {r["filefracday"]:r for r in csv.DictReader(StringIO(raw.decode("utf-8-sig")))
                if (r["field"],r["ccdid"],r["qid"]) == ("282","11","2")}
    pairs = [(r["bright"]["ref"],r["dark"]["ref"]) for r in plan["strict"]]
    selected = {ref for pair in pairs for ref in pair}
    original = json.loads((root / "acquisizione-wcs.json").read_bytes())
    index = {r["ref"]:r for r in original}
    require(len(index) == len(original) == len(selected) and set(index) == selected, "INITIAL_SCOPE")
    for name in ("recupero-wcs.json", "recupero-wcs-2.json"):
        recovered = json.loads((root / name).read_bytes())
        require(len(recovered) == len({r["ref"] for r in recovered}), "RECOVERY_DUPLICATE")
        for item in recovered:
            require(index[item["ref"]].get("unavailable"), "RECOVERY_SCOPE")
            index[item["ref"]] = item

    target = SkyCoord(*plan["pins"]["targetIcrsDegrees"], unit="deg", frame="icrs")
    good = {ref: read_footprint(root, item, expected[ref], target)
            for ref,item in sorted(index.items()) if not item.get("unavailable")}
    logs = json.loads((root / "riscontro-log-riletto.json").read_bytes())
    require(logs["planSha256"] == plan_hash, "LOG_SCOPE")
    rows = logs["report"]["strict"]["pairs"]
    require([(r["bright"],r["dark"]) for r in rows] == pairs, "LOG_PAIR_SCOPE")
    combined = [r for r in rows if r["bright"] in good and r["dark"] in good
                and r["differenceDn"] is not None]
    diffs = [r["differenceDn"] for r in combined]
    report = dict(schema="BKL046_ZTF_M20_CATALOGUE_CONTROL_V1",
                  planSha256=plan_hash, candidatePairs=len(pairs), verifiedFootprints=list(good.values()),
                  missingFootprints=sorted(selected - good.keys()),
                  missingLogs=sorted({r[side] for r in rows for side in ("bright","dark")
                                      if r[f"{side}Dn"] is None}),
                  completePairs=combined, medianDifferenceDn=median(diffs) if diffs else None,
                  positiveDifferences=sum(d > 0 for d in diffs), scientificClosures=0,
                  nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))