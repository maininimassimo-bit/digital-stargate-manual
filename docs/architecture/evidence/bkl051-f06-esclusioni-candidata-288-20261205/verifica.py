import argparse
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import combinations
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

def assess(session, initial):
    connected = [r for r in rows if int(r["session"]) == session
                 and (r["slotOrigin"] == "supplement" or int(r["blockSequence"]) <= 16)]
    frames = [connected[i:i+6] for i in range(0, len(connected), 6)]
    assert len(frames) == 20
    cells, names = [], []
    for block in frames:
        assert len({r["blockId"] for r in block}) == 1
        assert [int(r["frame"]) for r in block] == list(range(6))
        before, target = block[0], block[1]
        assert block[-1]["durationLabel"] == target["durationLabel"]
        cells.append((target["gapLabel"], "stay" if before["durationLabel"] == target["durationLabel"] else "switch",
                      target["durationLabel"]))
        names.append(before["blockId"])
    design = selection["design"](cells, core["CELLS"], initial)
    cols = list(zip(*design, strict=True))
    gram = [[dot(a, b) for b in cols] for a in cols]
    coefficients = [solve(gram, row) for row in design]
    hat = [[dot(row, theta) for theta in coefficients] for row in design]
    residual = [[int(i == j)-value for j, value in enumerate(row)] for i, row in enumerate(hat)]
    assert all(residual[i][i] >= 0 for i in range(20))
    assert sum(residual[i][i] for i in range(20)) == len(design)-len(cols)
    terms = {}
    targets = {}
    for label, low, high in core["cells"]():
        target = [0]*8 + [int(high == c)-int(low == c) for c in core["CELLS"][1:]]
        target += [0]*(len(cols)-len(target))
        targets[label] = target
        beta = solve(gram, target)
        weights = [dot(row, beta) for row in design]
        assert [dot(col, weights) for col in cols] == target
        terms[label] = (weights, dot(weights, weights))
    details = []
    for i, name in enumerate(names):
        den = residual[i][i]
        impossible = [key for key, (weights, _) in terms.items() if not den and weights[i]]
        if den:
            ratios = {key: 1 + weights[i]**2/(den*variance) for key,(weights,variance) in terms.items()}
            key, ratio = max(ratios.items(), key=lambda item: (item[1], item[0]))
            details.append({"block": name, "rankPreserved": True,
                            "largestVarianceRatio": str(ratio), "contrast": key})
        else:
            details.append({"block": name, "rankPreserved": False, "lostContrasts": impossible})
    direct = max((i for i in range(20) if details[i]["rankPreserved"]),
                 key=lambda i: Fraction(details[i]["largestVarianceRatio"]))
    chosen = details[direct]
    kept = [row for i, row in enumerate(design) if i != direct]
    kept_cols = list(zip(*kept, strict=True))
    reduced_gram = [[dot(a, b) for b in kept_cols] for a in kept_cols]
    target = targets[chosen["contrast"]]
    beta = solve(reduced_gram, target)
    reduced_weights = [dot(row, beta) for row in kept]
    assert dot(reduced_weights, reduced_weights)/terms[chosen["contrast"]][1] == Fraction(chosen["largestVarianceRatio"])
    pairs = [[names[i], names[j]] for i,j in combinations(range(20), 2)
             if residual[i][i]*residual[j][j] == residual[i][j]**2]
    return {"session": session, "firstBlockIndicator": initial, "fullResidualDf": len(design)-len(cols),
            "lostRankUnderSingleExclusion": sum(not r["rankPreserved"] for r in details),
            "worstEstimableSingleExclusion": chosen, "singleExclusions": details,
            "twoExclusionCases": 190, "twoExclusionsLosingRank": len(pairs),
            "twoExclusionsResidualDfWhenRankPreserved": len(design)-len(cols)-2}

report = {"schema": "BKL051_F06_EXCLUSIONS_288_DESIGN_V1", "inputPins": pins,
          "postHocResponseExclusionsWithVerifiedExecutionHistory": True,
          "approvedAcquisitionPlan": False, "noiseMeasured": False, "admissionRequested": False,
          "results": [assess(session, initial) for session in (1,2) for initial in (False,True)]}
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)