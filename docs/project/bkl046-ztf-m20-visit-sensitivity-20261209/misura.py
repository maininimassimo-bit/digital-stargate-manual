"""Measure sensitivity to dropping one visit or one pair from frozen M20 fits."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

INPUT_SHA = "d39b00de56d736b84cffb494089991d4db557bca5b39e77f534b9c90773bf9c6"
BANDS = ((2, 3), (3, 4.5), (4.5, 6))


def calculate(rows, role, field):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["faint"]].append(row)
    result = []
    for group in grouped.values():
        nominal = median(abs(r["models"]["nominal"][field]) for r in group)
        adjusted = median(abs(r["models"][role][field]) for r in group)
        result.append(adjusted - nominal)
    return dict(pairs=len(result), medianMag=median(result),
                improved=sum(x < -1e-10 for x in result),
                worsened=sum(x > 1e-10 for x in result))


def main(source, output):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != INPUT_SHA:
        raise ValueError("Frozen M20 receipt hash differs")
    rows = json.loads(raw)["observations"]
    visits = sorted({r["visit"] for r in rows})
    keys = {(r["faint"], r["visit"]) for r in rows}
    pairs = {r["faint"] for r in rows}
    if (len(rows), len(keys), len(visits), len(pairs)) != (287, 287, 10, 29):
        raise ValueError("Frozen cohort differs")
    strata = []
    for low, high in ((2, 6), *BANDS):
        cohort = [r for r in rows if low <= r["separationArcsec"] < high
                  or high == 6 and r["separationArcsec"] == high]
        cohort_pairs = sorted({r["faint"] for r in cohort})
        arms = {}
        for role in ("global", "local"):
            for field in ("commonZeroTotal", "recalibratedTotal", "recalibratedFaint"):
                full = calculate(cohort, role, field)
                drop_visit = {v: calculate([r for r in cohort if r["visit"] != v], role, field)
                              for v in visits}
                drop_pair = {p: calculate([r for r in cohort if r["faint"] != p], role, field)
                             for p in cohort_pairs}
                by_visit = {v: calculate([r for r in cohort if r["visit"] == v], role, field)
                            for v in visits}
                arms[role + "/" + field] = dict(full=full, dropVisit=drop_visit,
                                                dropPair=drop_pair, onlyVisit=by_visit)
        strata.append(dict(bounds=[low, high], arms=arms))
    report = dict(schema="BKL046_ZTF_M20_COMPANIONS_SUBSET_SENSITIVITY_V1",
                  sourceSha256=INPUT_SHA, stamps=len(rows), visits=visits, strata=strata,
                  refitted=False, absoluteFluxQualified=False, nativeExecutions=0,
                  scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(report, writer, indent=2, sort_keys=True, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
