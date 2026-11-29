from collections import defaultdict
from hashlib import sha256
from itertools import combinations, product
import json
from math import asin, cos, degrees, radians, sin, sqrt
from pathlib import Path
import sys

BANDS = ("F438W", "F606W", "F814W")
EXPECTED = ("NORMAL", "N", "COMPLETE", "COMPLETE")

def distance(a, b):
    ra0, dec0 = map(radians, (a["RA_APER"], a["DEC_APER"]))
    ra1, dec1 = map(radians, (b["RA_APER"], b["DEC_APER"]))
    hav = sin((dec1-dec0)/2)**2 + cos(dec0)*cos(dec1)*sin((ra1-ra0)/2)**2
    return degrees(2*asin(sqrt(min(1, hav))))*3600

def summarize(rows, rule):
    by_group = defaultdict(lambda: defaultdict(list))
    for row in rows:
        if row["FILTER"] not in BANDS:
            continue
        if tuple(row[k] for k in ("EXPFLAG", "SCAN_TYP", "PCTECORR", "FLUXCORR")) != EXPECTED:
            continue
        by_group[row["PROPOSID"], row["TARGNAME"]][row["FILTER"]].append(row)
    out = []
    for (program, target), bands in sorted(by_group.items()):
        geometric = []
        qualified = []
        time_only = 0
        for entries in product(*(bands[band] for band in BANDS)):
            epochs = [r["EXPSTART"] for r in entries]
            span = max(epochs)-min(epochs)
            sep = max(distance(a,b) for a,b in combinations(entries,2))
            time_ok = span <= rule["maxTimeSpanDays"]
            time_only += int(time_ok)
            if sep > rule["maxAngularSeparationArcsec"]:
                continue
            record = dict(spanDays=span, maxSeparationArcsec=sep,
                          observations=[r["observation"] for r in entries])
            geometric.append(record)
            if time_ok:
                qualified.append(record)
        rank = lambda item: (item["spanDays"],item["maxSeparationArcsec"],item["observations"])
        out.append(dict(program=program,target=target,counts={b:len(bands[b]) for b in BANDS},
                        samePointing=len(geometric), timeOnly=time_only,
                        closestInTime=min(geometric,key=rank) if geometric else None,
                        qualified=sorted(qualified,key=rank)))
    return out

def main():
    root, output = map(Path,sys.argv[1:])
    raw = (root/"intestazioni.json").read_bytes()
    spec = (root/"protocollo.json").read_bytes()
    rule = json.loads(spec)
    rows = json.loads(raw)["rows"]
    result = dict(headerInventorySha256=sha256(raw).hexdigest(), protocolSha256=sha256(spec).hexdigest(),
                  originalPublicFLC=len(rows), groups=summarize(rows,rule), scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(result,handle,sort_keys=True,indent=2,allow_nan=False)
        handle.write("\n")

if __name__ == "__main__":
    main()

