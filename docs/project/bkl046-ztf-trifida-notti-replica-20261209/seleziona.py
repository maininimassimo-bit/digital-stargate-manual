"""Freeze archive selection before looking at pixels or photometric results."""
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys


META = "d4033c40d659ef50deaac6d20c2109832a09d998acafc2662fe9403074b09d55"
PREVIOUS = ("20250509","20250606")
ANCHORS = (date(2025,5,9),date(2025,6,6))


def main(source):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != META:
        raise ValueError("Archived IRSA catalogue differs")
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    if len(rows) != 62:
        raise ValueError("Unexpected archived IRSA row count")
    candidates = []
    for row in rows:
        identity = tuple(row[name] for name in ("field","ccdid","qid","filtercode","infobits"))
        stamp = row["filefracday"]
        if identity != ("282","11","2","zr","0") or stamp[:8] in PREVIOUS:
            continue
        instant = date.fromisoformat(row["obsdate"][:10])
        if stamp[:8] != instant.strftime("%Y%m%d"):
            raise ValueError("Day differs across metadata columns")
        candidates.append((instant,stamp))
    used = set()
    pairs = []
    for _ in range(3):
        options = [(abs((a-ANCHORS[0]).days)+abs((b-ANCHORS[1]).days),
                    abs((b-a).days-28),left,right,a,b)
                   for a,left in candidates for b,right in candidates
                   if a not in used and b not in used and 14 <= (b-a).days <= 42]
        if not options:
            raise ValueError("Insufficient independent nights for the frozen selection")
        _,_,left,right,a,b = min(options)
        used.update((a,b))
        pairs.append([left,right])
    return dict(schema="BKL046_ZTF_TRIFID_INDEPENDENT_NIGHT_SELECTION_V1",
                archiveMetadataSha256=META, centreDegrees=[270.675,-22.9716666667],
                field=282,ccd=11,quadrant=2,filter="zr",infobits=0, exposureSeconds=30,
                pairDayLimits=[14,42], nominatedPairs=pairs, excludedPreviousNights=list(PREVIOUS),
                rule="Minimum total distance to prior calendar-day anchors, then duration distance to 28 days, then file IDs. Three disjoint pairs, use first with all four products verified before measurement.",
                cutoutWidthsArcsec=[1100,1200,1000], nativeExecutions=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
