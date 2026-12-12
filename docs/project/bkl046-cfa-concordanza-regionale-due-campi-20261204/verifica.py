"""Measure cross-field agreement without pooling shared CFA samples."""
from hashlib import sha256
import json
from math import isfinite, log
from pathlib import Path
import sys

INPUTS = {
    "M8-M20": ("BKL046-CFA-M8-M20-risoluzione-regioni-20261203/riscontro.json",
               "de10538a72911ab8287628238dbb573f44faf1647d1f3d1ee968a572abfaf936"),
    "IC1805": ("BKL046-CFA-IC1805-risoluzione-trasferita-20261203/riscontro.json",
               "e538a58028adee50f3075e64a11c4ccd24e23b129978fe55b780f683f506e7c3"),
}


def key(row):
    return row["selection"], row["region"], row["parity"], row["calibration"]


def load(root, fname, pin):
    raw = (root/fname).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {fname}")
    data = json.loads(raw)
    if data["nativeExecutions"] != 0 or not data["originalReportExactlyReplayed"]:
        raise ValueError("Unexpected report scope")
    rows = {key(r): r for r in data["rows"]}
    if len(rows) != len(data["rows"]) or len(rows) != 72:
        raise ValueError("Unexpected regional row identities")
    return data["methods"], rows


def ratios(row, side, index):
    if row["state"] != "EVALUATED" or not row["radiusCriterionPassed"][index]:
        return None
    x = row["sides"][side]["bilinearToMatched"][index]
    if not isfinite(x) or x <= 0:
        raise ValueError("Invalid dispersion ratio")
    return x


def label(x, margin):
    if x > 1+margin:
        return "DEPOSIT_LOWER_DISPERSION"
    if x < 1/(1+margin):
        return "BILINEAR_LOWER_DISPERSION"
    return "WITHIN_MARGIN"


def summary(records, margin):
    valid = [r for r in records if all(v is not None for v in r["ratios"])]
    paired = [tuple(label(v, margin) for v in r["ratios"]) for r in valid]
    opposite = [q for q in paired if q[0] != q[1] and "WITHIN_MARGIN" not in q]
    same = [q for q in paired if q[0] == q[1] and "WITHIN_MARGIN" not in q]
    return dict(compared=len(valid), originalCount=len(records), opposite=len(opposite), agree=len(same),
        involvingMargin=len(paired)-len(opposite)-len(same),
        maxAbsCrossFieldLogRatioDifference=max((abs(log(a/b)) for a,b in (r["ratios"] for r in valid)),
                                             default=None))


def main(root, out):
    left, right = [load(root, path, sha) for path, sha in INPUTS.values()]
    if left[0] != right[0] or left[1].keys() != right[1].keys():
        raise ValueError("Field cohorts use different comparison keys")
    selections = {}
    records = []
    for side in ("3", "5"):
        for i, method in enumerate(("onePixelMatched", "pointSevenPixelMatched")):
            for scope in ("only","omit","all"):
                subset = []
                for key_ in sorted(k for k in left[1] if k[0]==scope):
                    a, b = [m[1][key_] for m in (left,right)]
                    row = dict(selection=scope, region=key_[1], parity=key_[2], calibrationOrdinal=key_[3],
                               side=int(side), method=method, ratios=[ratios(c, side, i) for c in (a,b)],
                               tracks=[c["tracks"] for c in (a,b)], windows=[c["windows"] for c in (a,b)])
                    subset.append(row)
                    records.append(row)
                selections[f"{side}/{method}/{scope}"] = {
                    str(m):summary(subset,m) for m in (0,0.01,0.02)}
    report = dict(schema="BKL046_CFA_REGIONAL_COMPARISON_ACROSS_TWO_FIELDS_V1",
                  fieldOrder=list(INPUTS), inputs=INPUTS, pooledAcrossFields=False,
                  samePhysicalCalibrationAttested=False, selections=selections,
                  rows=records, nativePixInsightRuns=0, scientificClosures=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
    print(json.dumps({k:v for k,v in selections.items() if k.endswith("/only")}))


if __name__ == "__main__":
    main(*(Path(q) for q in sys.argv[1:]))
