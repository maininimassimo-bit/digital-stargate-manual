from argparse import ArgumentParser
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import runpy


PRIOR = "BKL051-F06-quartetto-con-riconnessione-preservata-20261205"
CURRENT = "BKL051-F06-ordine-minimax-esclusioni-20261205"
PINS = {
    f"{PRIOR}/seleziona.py": "5aa49147fcc9d3245fb1d8b923f3dca2ccfd4327090b841b449f777da76f5840",
    f"{PRIOR}/candidata.csv": "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb",
    f"{CURRENT}/candidata-a.csv": "a3bec284926083db7d0b52701453a8d70dec2a51132e95ef7ec8afb39d61ba7e",
}


def variance_add(a, b, d, x, y):
    determinant = a*d - b*b
    assert a >= 0 and d >= 0 and determinant >= 0
    if determinant:
        return (d*x*x - 2*b*x*y + a*y*y) / determinant
    if a:
        return x*x/a if a*y == b*x else None
    if d:
        return y*y/d if x == 0 else None
    return Fraction() if x == y == 0 else None


def design_input(rows, session):
    connected = [row for row in rows if int(row["session"]) == session
                 and (row["slotOrigin"] == "supplement" or int(row["blockSequence"]) <= 16)]
    assert len(connected) == 120
    cells, names = [], []
    for index in range(0, 120, 6):
        group = connected[index:index+6]
        assert [int(row["frame"]) for row in group] == list(range(6))
        assert len({row["blockId"] for row in group}) == 1
        before, target = group[:2]
        assert group[-1]["durationLabel"] == target["durationLabel"]
        cells.append((target["gapLabel"], "stay" if before["durationLabel"] == target["durationLabel"] else "switch",
                      target["durationLabel"]))
        names.append(before["blockId"])
    assert len(set(names)) == len(names)
    return cells, names


def audit(rows, session, initial, selections, core):
    cells, names = design_input(rows, session)
    dot, solve = core["dot"], core["solve"]
    matrix = selections["design"](cells, core["CELLS"], initial)
    columns = list(zip(*matrix, strict=True))
    gram = [[dot(a, b) for b in columns] for a in columns]
    coefficients = [solve(gram, row) for row in matrix]
    residual = [[int(i == j)-dot(row, theta) for j, theta in enumerate(coefficients)]
                for i, row in enumerate(matrix)]
    assert sum(residual[i][i] for i in range(len(matrix))) == len(matrix)-len(columns)
    terms = {}
    for label, low, high in core["cells"]():
        target = [0]*8 + [int(high == c)-int(low == c) for c in core["CELLS"][1:]]
        target += [0]*(len(columns)-len(target))
        beta = solve(gram, target)
        weights = [dot(row, beta) for row in matrix]
        assert [dot(col, weights) for col in columns] == target
        terms[label] = (target, weights, dot(weights, weights))
    pairs = []
    worst = direct = None
    for i, j in combinations(range(len(matrix)), 2):
        a, b, d = residual[i][i], residual[i][j], residual[j][j]
        assert b == residual[j][i]
        determinant = a*d - b*b
        lost = []
        ratios = {}
        for label, (_, weights, variance) in terms.items():
            increase = variance_add(a, b, d, weights[i], weights[j])
            if increase is None:
                lost.append(label)
            else:
                ratios[label] = (variance+increase)/variance
        largest = max(((ratio, key, i, j) for key, ratio in ratios.items()), default=None)
        if largest is not None and (worst is None or largest > worst):
            worst = largest
        if determinant and largest is not None and (direct is None or largest > direct):
            direct = largest
        pairs.append({"blocks": [names[i], names[j]], "lostRank": not bool(determinant),
                      "lostContrasts": lost,
                      "largestFiniteVarianceRatio": None if largest is None else str(largest[0]),
                      "contrastWithLargestFiniteRatio": None if largest is None else largest[1]})
    assert direct is not None and worst is not None
    ratio, label, i, j = direct
    kept = [row for k, row in enumerate(matrix) if k not in (i, j)]
    kept_cols = list(zip(*kept, strict=True))
    reduced = [[dot(a, b) for b in kept_cols] for a in kept_cols]
    target, _, before = terms[label]
    beta = solve(reduced, target)
    weights = [dot(row, beta) for row in kept]
    assert dot(weights, weights)/before == ratio
    return {"session": session, "firstBlockIndicator": initial, "pairs": len(pairs),
            "pairsLosingRank": sum(row["lostRank"] for row in pairs),
            "pairsWithUnidentifiableContrast": sum(bool(row["lostContrasts"]) for row in pairs),
            "unidentifiablePairContrastCases": sum(len(row["lostContrasts"]) for row in pairs),
            "worstFiniteRatio": str(worst[0]), "worstFullRankRatio": str(direct[0]),
            "worstFullRankCheck": {"blocks": [names[i], names[j]], "contrast": label},
            "fullRankWorstVerifiedByDirectRefit": True,
            "details": pairs}


def main():
    parser = ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for name, pin in PINS.items():
        assert sha256((args.root / name).read_bytes()).hexdigest() == pin
    selection = runpy.run_path(str(args.root / PRIOR / "seleziona.py"))
    prior_path = selection["PRIOR"]
    assert sha256(prior_path.read_bytes()).hexdigest() == selection["PRIOR_PIN"]
    prior = runpy.run_path(str(prior_path))
    prior["pinned"](prior["MODEL"], prior["MODEL_PIN"])
    core = runpy.run_path(str(prior["MODEL"]))["core"]
    variants = {"precedente": args.root / PRIOR / "candidata.csv",
                "minimax": args.root / CURRENT / "candidata-a.csv"}
    results = {}
    for variant, path in variants.items():
        rows = list(csv.DictReader(StringIO(path.read_text(encoding="utf-8"))))
        assert len(rows) == 288
        results[variant] = [audit(rows, session, initial, selection, core)
                            for session in (1, 2) for initial in (False, True)]
    report = {"inputPins": PINS, "varianceDenominator": "same contrast and variant with all responses",
              "executedHistoryRequired": True, "noiseMeasured": False,
              "productionPlanChanged": False, "admissionRequested": False, "variants": results}
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
