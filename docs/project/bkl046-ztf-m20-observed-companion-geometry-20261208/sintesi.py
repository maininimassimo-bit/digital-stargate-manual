"""Summarize held-pixel model comparisons without treating repeated visits as new stars."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def summarize(records):
    pairs = defaultdict(list)
    for row in records:
        pairs[row["faint"]].append(row)
    fold_matches = sum(
        a["width"] == b["width"] and a["offset"] == b["offset"]
        for a,b in (row["folds"] for row in records)
    )
    folds = [f for row in records for f in row["folds"]]
    return dict(observedPairs=len(pairs), usableVisits=len(records), folds=len(folds),
                bothFoldsPreferSelected=sum(all(f["heldMse"] < f["nominalHeldMse"] for f in row["folds"])
                                            for row in records),
                exactInterfoldParameterMatches=fold_matches,
                selectedOffsetBoundary=sum(f["offsetBoundary"] for f in folds),
                selectedWidthBoundary=sum(f["widthBoundary"] for f in folds),
                medianPairAbsoluteOffset=median(median(abs(f["offset"]) for row in rows for f in row["folds"])
                                               for rows in pairs.values()),
                medianPairWidthFactor=median(median(f["width"] for row in rows for f in row["folds"])
                                             for rows in pairs.values()),
                medianPairHeldMseRelativeChange=median(median(f["heldMse"]/f["nominalHeldMse"]-1
                                                   for row in rows for f in row["folds"])
                                                   for rows in pairs.values()))


def main(source, output):
    raw = source.read_bytes()
    report = json.loads(raw)
    assert report["baselineStatuses"] == {"OK": 287, "MASKED_PIXEL": 3}
    records = report["records"]
    groups = {"all": records, "strict": [row for row in records if row["strictIsolated"]]}
    for label, lo, hi in (("2to3",2,3),("3to4p5",3,4.5),("4p5to6",4.5,6.001)):
        groups[label] = [row for row in records if lo <= row["separation"] < hi]
    result = dict(reportSha256=sha256(raw).hexdigest(),
                  sameSourceRepeatedAcrossVisits=True, pixelFoldIndependenceEstablished=False,
                  cohorts={label:summarize(rows) for label,rows in groups.items()})
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result,file,sort_keys=True,indent=2,allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
