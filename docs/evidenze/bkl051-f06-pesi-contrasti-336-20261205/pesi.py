from argparse import ArgumentParser
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy


ROSTER = "BKL051-F06-estensione-controbilanciata-336-20261205/lista-a.csv"
ROSTER_PIN = "263ec43ff4c0ad7c6f3fc05097550a0823715240b1943913396b8b19305da807"
DESIGN = "BKL051-F06-quartetto-con-riconnessione-preservata-20261205/seleziona.py"
DESIGN_PIN = "5aa49147fcc9d3245fb1d8b923f3dca2ccfd4327090b841b449f777da76f5840"


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Different pin for {path.name}")
    return raw


def load(root):
    roster = list(csv.DictReader(StringIO(checked(root / ROSTER, ROSTER_PIN).decode())))
    module = root / DESIGN
    checked(module, DESIGN_PIN)
    selection = runpy.run_path(str(module))
    previous = selection["PRIOR"]
    checked(previous, selection["PRIOR_PIN"])
    prior = runpy.run_path(str(previous))
    prior["pinned"](prior["MODEL"], prior["MODEL_PIN"])
    model = runpy.run_path(str(prior["MODEL"]))
    return roster, selection, model["core"]


def connected(roster, session):
    rows = [row for row in roster if row["session"] == str(session)]
    if len(rows) != 168 or [int(row["reviewOrder"]) for row in rows] != list(range(1,169)):
        raise ValueError("Session slot count or order differs")
    if any(row["slotOrigin"] != "existing" or int(row["blockSequence"]) < 17 for row in rows[144:]):
        raise ValueError("Reconnection scope differs")
    blocks = []
    for position in range(0, 144, 6):
        group = rows[position:position+6]
        prior, target = group[:2]
        if (len({row["blockId"] for row in group}) != 1
            or [int(row["frame"]) for row in group] != list(range(6))
            or [row["role"] for row in group] != ["prior"]+["target"]*5
            or any(row["durationLabel"] != target["durationLabel"] for row in group[1:])):
            raise ValueError("Block identity differs")
        cell = (target["gapLabel"], "stay" if prior["durationLabel"] == target["durationLabel"] else "switch",
                target["durationLabel"])
        blocks.append((prior["blockId"], cell))
    return blocks


def pivot_columns(matrix):
    basis = [list(map(Fraction, row)) for row in matrix]
    row = 0
    pivots = []
    for column in range(len(basis[0])):
        selected = next((index for index in range(row, len(basis)) if basis[index][column]), None)
        if selected is None:
            continue
        basis[row], basis[selected] = basis[selected], basis[row]
        pivot = basis[row][column]
        basis[row] = [value/pivot for value in basis[row]]
        for index in range(row+1, len(basis)):
            multiplier = basis[index][column]
            if multiplier:
                basis[index] = [a-multiplier*b for a,b in zip(basis[index],basis[row],strict=True)]
        pivots.append(column)
        row += 1
        if row == len(basis):
            break
    return pivots


def weigh(blocks, initial, excluded, selection, core):
    labels, cells = map(list, zip(*blocks, strict=True))
    if len(excluded) != len(set(excluded)) or not set(excluded) <= set(labels) or len(excluded) > 2:
        raise ValueError("Response exclusion scope differs")
    model = selection["design"](cells, core["CELLS"], initial)
    model = [row+[int(index >= 20)] for index,row in enumerate(model)]
    retained = [(name, row) for name, row in zip(labels, model, strict=True) if name not in excluded]
    names, rows = map(list, zip(*retained, strict=True))
    columns = list(zip(*rows, strict=True))
    basis = pivot_columns(rows)
    independent = [columns[index] for index in basis]
    dot, solve = core["dot"], core["solve"]
    gram = [[dot(a,b) for b in independent] for a in independent]
    terms = {}
    for raw_label, low, high in core["cells"]():
        label = "/".join(map(str, raw_label))
        target = [0]*8 + [int(high == cell)-int(low == cell) for cell in core["CELLS"][1:]]
        target += [0]*(len(columns)-len(target))
        beta = solve(gram, [target[index] for index in basis])
        weights = [dot(row, beta) for row in zip(*independent, strict=True)]
        if [dot(col, weights) for col in columns] == target:
            terms[label] = {"estimable": True, "variancePerUnitNoise": str(dot(weights, weights)),
                            "weights": dict(zip(names, map(str, weights), strict=True))}
        else:
            terms[label] = {"estimable": False}
    return {"blocksRetained": len(rows), "modelRank": len(basis),
            "residualDf": len(rows)-len(basis), "terms": terms}


def main():
    parser = ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--session", required=True, choices=(1, 2), type=int)
    parser.add_argument("--first-block-indicator", action="store_true")
    parser.add_argument("--excluded-response-block", action="append", default=[])
    args = parser.parse_args()
    roster, selection, core = load(args.root)
    result = weigh(connected(roster,args.session), args.first_block_indicator,
                   args.excluded_response_block, selection, core)
    result.update(rosterSha256=ROSTER_PIN, session=args.session,
                  firstBlockIndicator=args.first_block_indicator,
                  excluded=args.excluded_response_block, physicalDataRead=False,
                  scientificClosure=False)
    serialized = json.dumps(result, indent=2, sort_keys=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        print(serialized, file=out)


if __name__ == "__main__":
    main()
