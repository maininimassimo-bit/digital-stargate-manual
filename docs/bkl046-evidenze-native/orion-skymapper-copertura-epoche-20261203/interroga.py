from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from math import atan2, cos, degrees, hypot, radians, sin
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


ENDPOINT = "https://api.skymapper.nci.org.au/public/siap/dr4/query"
CENTER = (83.94765024759708, -5.192042308305871)
OUTER = (83.72164378886836, -5.416999259161917)
STEP = 0.6 / 257


def tangent_position(anchor, dx, dy):
    ra, dec = map(radians, anchor)
    x, y = map(radians, (dx, dy))
    q = cos(dec) - y * sin(dec)
    return degrees(ra + atan2(x, q)) % 360, degrees(atan2(sin(dec) + y * cos(dec), hypot(q, x)))


def query(item):
    label, ra, dec = item
    args = dict(POS=f"{ra:.10f},{dec:.10f}", SIZE="0.05,0.05",
                BAND="r", FORMAT="image/fits", INTERSECT="COVERS",
                RESPONSEFORMAT="CSV", VERB=3)
    url = ENDPOINT + "?" + urlencode(args)
    with urlopen(url, timeout=16) as reply:
        raw = reply.read(2*1024*1024+1)
    if len(raw) > 2*1024*1024:
        raise ValueError(f"Oversize response for {label}")
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    columns = {"band", "exptime", "image_type", "unique_image_id", "mjd_obs", "get_fits", "get_mask"}
    if not columns <= set(reader.fieldnames or ()):
        raise ValueError(f"Unexpected response for {label}: {raw[:140]!r}")
    rows = []
    for row in reader:
        if row["band"] != "r" or not re.fullmatch(r"[0-9]{14}-[0-9]{1,2}", row["unique_image_id"]):
            raise ValueError(f"Unexpected row in {label}")
        row = {k: row[k] for k in sorted(columns)}
        row["exptime"] = float(row["exptime"])
        row["mjd_obs"] = float(row["mjd_obs"])
        rows.append(row)
    return dict(label=label, icrs=[ra, dec], url=url, sha256=sha256(raw).hexdigest(),
                bytes=len(raw), rows=rows), raw


def assess(center, outer):
    in_center = defaultdict(list)
    for row in center:
        in_center[row["unique_image_id"].split("-")[0]].append(row)
    common = []
    for row in outer:
        epoch = row["unique_image_id"].split("-")[0]
        for c in in_center[epoch]:
            common.append(dict(epoch=epoch, center=c["unique_image_id"], outer=row["unique_image_id"],
                               exposureSeconds=[c["exptime"], row["exptime"]],
                               types=[c["image_type"], row["image_type"]]))
    return common


def main():
    out = Path(sys.argv[1])
    targets = [("center", *CENTER)]
    for x, y in product(range(3), repeat=2):
        ra, dec = tangent_position(OUTER, (21*x-21)*STEP, (21*y-21)*STEP)
        targets.append((f"outer-{x}{y}", ra, dec))
    with ThreadPoolExecutor(max_workers=4) as executor:
        observations = list(executor.map(query, targets))
    reports = []
    for report, raw in observations:
        file = report["label"] + ".csv"
        with (out / file).open("xb") as destination:
            destination.write(raw)
        reports.append(dict(file=file, **report))
    shared = {
        row["label"]: assess(reports[0]["rows"], row["rows"])
        for row in reports[1:]
    }
    result = dict(schema="BKL046_ORION_SKYMAPPER_PATCH_COVERAGE_V1", cutoutSizeDeg=0.05,
                  frame="ICRS", mode="COVERS", queries=reports, matchedEpochs=shared,
                  priorEligiblePatches=["outer-10", "outer-12", "outer-20"],
                  scientificClosures=0, pixInsightStarted=False)
    with (out / "riscontro.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    for patch, matches in shared.items():
        print(patch, [(m["epoch"], m["exposureSeconds"]) for m in matches])


if __name__ == "__main__":
    main()

