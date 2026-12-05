import argparse
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import permutations
import json
from pathlib import Path
import runpy

parser = argparse.ArgumentParser()
for name in ("root", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
project = args.root / "BKL051-F06-quartetto-con-riconnessione-preservata-20261205"
pins = {"candidata.csv": "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb",
        "seleziona.py": "5aa49147fcc9d3245fb1d8b923f3dca2ccfd4327090b841b449f777da76f5840"}
for name, digest in pins.items():
    assert sha256((project / name).read_bytes()).hexdigest() == digest
selection = runpy.run_path(str(project / "seleziona.py"))
prior_path = selection["PRIOR"]
assert sha256(prior_path.read_bytes()).hexdigest() == selection["PRIOR_PIN"]
prior = runpy.run_path(str(prior_path))
prior["pinned"](prior["MODEL"], prior["MODEL_PIN"])
model = runpy.run_path(str(prior["MODEL"]))
core = model["core"]
dot, solve = core["dot"], core["solve"]
rows = list(csv.DictReader(StringIO((project / "candidata.csv").read_text(encoding="utf-8"))))
assert len(rows) == 288

def profile(sequence, initial):
    design = selection["design"](sequence, core["CELLS"], initial)
    columns = list(zip(*design, strict=True))
    gram = [[dot(a, b) for b in columns] for a in columns]
    denominator = [1-dot(row, solve(gram, row)) for row in design]
    assert sum(denominator) == len(design)-len(columns)
    result = {}
    undefined = 0
    for label, low, high in core["cells"]():
        target = [0]*8 + [int(high == c)-int(low == c) for c in core["CELLS"][1:]]
        target += [0]*(len(columns)-len(target))
        beta = solve(gram, target)
        weights = [dot(row, beta) for row in design]
        assert [dot(col, weights) for col in columns] == target
        variance = dot(weights, weights)
        lost = [variance + w*w/d for w,d in zip(weights, denominator, strict=True) if d]
        undefined += sum(not d and bool(w) for w,d in zip(weights, denominator, strict=True))
        result[label] = (variance, max([variance, *lost]))
    return result, undefined

def session_result(number):
    connected = [r for r in rows if int(r["session"]) == number
                 and (r["slotOrigin"] == "supplement" or int(r["blockSequence"]) <= 16)]
    frames = [connected[i:i+6] for i in range(0, len(connected), 6)]
    assert len(frames) == 20
    current = []
    for block in frames:
        assert len({r["blockId"] for r in block}) == 1
        before, target = block[0], block[1]
        assert block[-1]["durationLabel"] == target["durationLabel"]
        current.append((target["gapLabel"], "stay" if before["durationLabel"] == target["durationLabel"] else "switch",
                        target["durationLabel"]))
    previous, current_extra = current[:16], tuple(current[16:])
    baseline = {initial: profile(current, initial)[0] for initial in (False, True)}

    def evaluate(extra):
        fractions = {}
        for initial in (False, True):
            current_profile, undefined = profile(previous+list(extra), initial)
            complete = max(v[0]/baseline[initial][key][0] for key,v in current_profile.items())
            excluded = max(v[1]/baseline[initial][key][0] for key,v in current_profile.items())
            fractions[initial] = (undefined, complete, excluded)
        return fractions

    def score(fractions):
        values = list(fractions.values())
        return (sum(v[0] for v in values), max(v[2] for v in values), max(v[1] for v in values))

    candidates = []
    for parity in (0, 1):
        half = tuple(c for index,c in enumerate(core["CELLS"]) if index.bit_count()%2 == parity)
        for extra in permutations(half):
            if selection["prior_duration"](extra[0]) != previous[-1][2] or extra[-1][2] != previous[-1][2]:
                continue
            candidates.append((extra, evaluate(extra)))
    assert len(candidates) == 12
    current_fraction, = [f for ext,f in candidates if ext == current_extra]
    best_ext,best_fraction = min(candidates, key=lambda entry: (score(entry[1]), entry[0]))
    def describe(extra, fractions):
        return {"supplementOrder": extra, "undefinedContrastsByModel": [fractions[t][0] for t in (False,True)],
                "fullVarianceWorstRatioByModel": [str(fractions[t][1]) for t in (False,True)],
                "singleExclusionWorstRatioByModel": [str(fractions[t][2]) for t in (False,True)]}
    return {"session": number, "boundaryPreservingOrders": len(candidates),
            "current": describe(current_extra, current_fraction), "minimax": describe(best_ext, best_fraction),
            "fullTradeoffFrontier": [describe(e,f) for e,f in candidates
                 if not any(all(a<=b for a,b in zip(score(g),score(f),strict=True)) and score(g)!=score(f)
                            for _,g in candidates)]}

report = {"schema": "BKL051_F06_ROBUST_SUPPLEMENT_ORDERS_V1", "inputPins": pins,
          "varianceDenominator": "same contrast, same model, current complete candidate",
          "historyMustBeKnownBeforeResponseExclusion": True,
          "candidateSelectedForReview": True, "productionPlanChanged": False,
          "noiseMeasured": False, "admissionRequested": False,
          "sessions": [session_result(n) for n in (1,2)]}
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)