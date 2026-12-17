"""Normalize each member of the NGC 1850 pair against fixed comparison stars."""
from hashlib import sha256
from itertools import combinations
import json
from math import expm1, isclose, isfinite, log
from pathlib import Path
from statistics import median
import sys

TARGET, SECOND = "4661271076597871488", "4661271072268077952"
PINS = {
    "BKL046-NGC1850-MUSE-finestre-coppia-20261203/riscontro.json":
        "c64bf4b4442a850891bb90120e2be21f6b98364c11c252738ebcdbc5b6159ccc",
    "BKL046-NGC1850-MUSE-cinque-controlli-20261204/riscontro.json":
        "8e48e0f154fd0d9af31a5904bbc266283216fb23d586fcd0fc74854c93bd23f6",
    "BKL046-NGC1850-MUSE-cinque-controlli-20261204/riscontro-ranghi.json":
        "041fb9da8fda01ac1b2d9239bd36483e567d07e5ce5706b52e8aa3be27285aff",
    "BKL046-NGC1850-MUSE-controlli-campo-esteso-20261204/riscontro-spettri.json":
        "ec229acd56844bd61cad9c40eca6f8a1d119b8bdfefece2af5266c061f9a07bc",
}

def read(root, rel):
    data = (root / rel).read_bytes()
    if sha256(data).hexdigest() != PINS[rel]:
        raise ValueError(f"Pin differs: {rel}")
    return json.loads(data)

def color(red, middle):
    if not all(isfinite(x) and x > 0 for x in (red, middle)):
        raise ValueError("Nonpositive or nonfinite counts")
    return log(red / middle)

def describe(values):
    return [min(values), median(values), max(values)]

def calculate(root):
    pair, controls, ranks, strict = (read(root, rel) for rel in PINS)
    visits = {row["product"]:row["midUtc"] for row in pair["visits"]}
    reference = controls["reference"]
    visits[reference] = "2021-02-06T03:48:35.670"
    fixed = ranks["commonEligibleControls"]
    tight = strict["controls"]
    if len(visits) != 4 or len(fixed) != 4 or len(tight) != 2 or not set(tight) <= set(fixed):
        raise ValueError("Expected fixed panels, epochs and reference")
    earlier = {(row["product"], row["model"]):row for row in controls["rows"]}
    ids = sorted(visits, key=visits.get)
    models = sorted(model for pid, model in earlier if pid == ids[0])
    if len(models) != 5 or set(earlier) != {(p,m) for p in set(ids)-{reference} for m in models}:
        raise ValueError("Expected five pinned models at every epoch")
    values = {}
    for pid in ids:
        values[pid] = {}
        for model in models:
            trial = values[pid][model] = {}
            for sid in fixed:
                item = controls["extracted"][pid][sid][model]
                if not item["eligible"]:
                    raise ValueError("Fixed control unavailable")
                bands = item["filters"]
                trial[sid] = color(bands["F673N"]["counts"], bands["F656N"]["counts"])
            for sid in (TARGET, SECOND):
                bands = pair["counts"][pid][sid][model]
                trial[sid] = color(bands["F673N"]["full"], bands["F656N"]["full"])
    panels = {"tight":tight, "fixed":fixed}
    panels.update({f"omit-{sid}":[s for s in fixed if s != sid] for sid in fixed})
    comparisons = []
    for newer, older in combinations(ids, 2):
        rows = []
        for model in models:
            changes = {sid:values[newer][model][sid]-values[older][model][sid]
                       for sid in values[newer][model]}
            paired = changes[TARGET] - changes[SECOND]
            if older == reference:
                original = earlier[newer, model]
                if not isclose(paired, original["targetPairLog"], rel_tol=0, abs_tol=4e-15):
                    raise ValueError("Canonical pair ratio mismatch")
                if any(not isclose(changes[sid], original["controlLogChanges"][sid],
                                    rel_tol=0, abs_tol=4e-15) for sid in fixed):
                    raise ValueError("Canonical controls mismatch")
            centered = {}
            for name, members in panels.items():
                anchor = median(changes[sid] for sid in members)
                first, second = changes[TARGET]-anchor, changes[SECOND]-anchor
                if not isclose(first-second, paired, rel_tol=0, abs_tol=4e-15):
                    raise ValueError("Centered pair ratio changed")
                centered[name] = dict(anchorLog=anchor, targetPct=100*expm1(first),
                                      companionPct=100*expm1(second),
                                      largerShift=("617" if abs(first)>abs(second) else "61"
                                                   if abs(second)>abs(first) else "tie"))
            rows.append(dict(model=model, pairPct=100*expm1(paired), pairLog=paired,
                             rawLogChanges=changes, centered=centered))
        totals = {name:dict(targetPct=describe([r["centered"][name]["targetPct"] for r in rows]),
                            companionPct=describe([r["centered"][name]["companionPct"] for r in rows]),
                            larger617=sum(r["centered"][name]["largerShift"]=="617" for r in rows))
                  for name in panels}
        comparisons.append(dict(first=visits[newer],second=visits[older],pairPct=describe([r["pairPct"] for r in rows]),
                                panels=totals,models=rows))
    return dict(schema="BKL046_NGC1850_FIXED_CONTROL_CENTERING_V1", inputs=PINS, panels=panels,
                comparisonDirection="first/second", comparisons=comparisons,
                referenceWithIndependentInstrument=False, scientificClosures=0, nativeRuns=0)

if __name__=="__main__":
    print(json.dumps(calculate(Path(sys.argv[1])), indent=2, allow_nan=False, sort_keys=True))
