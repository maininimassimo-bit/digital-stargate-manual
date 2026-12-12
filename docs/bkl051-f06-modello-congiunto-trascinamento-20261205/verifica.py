"""Evaluate shared nuisance assumptions without pooling F06 treatment effects."""
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).parent.parent
PRIOR = ROOT / "BKL051-F06-trascinamento-tra-blocchi-20261205/verifica.py"
PRIOR_PIN = "15424982131fb37780715b9bbeb5151da4888d094da2c0cd3c4e555005acc922"


def session_data(rows, session, model, prior):
    witness = prior["assess"](rows, session, model)
    frames = {(int(r["blockSequence"]), int(r["frame"])): r for r in rows
              if int(r["session"]) == session and int(r["blockSequence"]) <= 16}
    cells = []
    for block in range(1, 17):
        previous = frames[block, 0]["durationLabel"]
        target = frames[block, 1]
        cells.append((target["gapLabel"], "stay" if previous == target["durationLabel"] else "switch",
                      target["durationLabel"]))
    return model["matrix"](cells, interaction=False), witness["durationChangeBeforeBlocks"]


def expand(sessions, shape, carry_mode, drift_mode, first_term):
    rows = []
    for s, (matrix, transitions) in enumerate(sessions):
        for i, row in enumerate(matrix):
            paired = [value if index == s else 0 for index in range(2) for value in row]
            carry = int(i+1 in transitions)
            drift = shape[i]
            for value, mode in ((carry, carry_mode), (drift, drift_mode)):
                if mode == "shared":
                    paired.append(value)
                if mode == "separate":
                    paired.extend(value if index == s else 0 for index in range(2))
            if first_term:
                paired.append(int(i == 0))
            rows.append(paired)
    return rows


def contrasts(design, model):
    core = model["core"]
    columns = list(zip(*design, strict=True))
    dot, solve = core["dot"], core["solve"]
    gram = [[dot(a, b) for b in columns] for a in columns]
    result = {}
    for label, low, high in core["cells"]():
        effect = [0]*7+[int(high == cell) - int(low == cell) for cell in core["CELLS"][1:]]
        zeros = [0]*(len(columns)-28)
        average = [Fraction(x, 2) for x in effect]
        variance = {}
        for meaning, target in (("average", average + average + zeros),
                                ("betweenSessions", [-x for x in effect] + effect + zeros)):
            coeff = solve(gram, target)
            weights = [dot(row, coeff) for row in design]
            if [dot(col, weights) for col in columns] != target:
                raise ValueError("Invalid contrast")
            variance[meaning] = dot(weights, weights)
        result["/".join(label)] = variance
    return result


def main():
    if sha256(PRIOR.read_bytes()).hexdigest() != PRIOR_PIN:
        raise ValueError("Previous verifier changed")
    prior = runpy.run_path(str(PRIOR))
    model = runpy.run_path(str(prior["MODEL"]))
    rows = list(csv.DictReader(StringIO(prior["pinned"](prior["ROSTER"], prior["ROSTER_PIN"]).decode("utf-8"))))
    sessions = [session_data(rows, s, model, prior) for s in (1, 2)]
    base = contrasts(expand(sessions, model["shape"], None, None, False), model)
    output = {}
    for carry, drift, first in (("shared", "shared", False), ("shared", "shared", True),
                                ("shared", "separate", False), ("separate", "shared", False),
                                ("separate", "separate", False)):
        matrix = expand(sessions, model["shape"], carry, drift, first)
        variance = contrasts(matrix, model)
        max_ratio = {target: max(item[target] / base[key][target] for key, item in variance.items())
                     for target in ("average", "betweenSessions")}
        output[f"carry-{carry}_drift-{drift}_initial-{first}"] = {
            "residualDegreesOfFreedom": len(matrix)-len(matrix[0]),
            "worstVarianceRatioVsAdditive": {k:str(v) for k,v in max_ratio.items()},
            "varianceRatiosByContrast": {key:{k:str(v/base[key][k]) for k,v in item.items()}
                                         for key,item in variance.items()},
        }
    print(json.dumps({"schema":"BKL051_F06_JOINT_NUISANCE_SENSITIVITY_V1",
                      "rosterSha256":prior["ROSTER_PIN"], "models":output,
                      "treatmentEffectsSeparateBySession":True, "noiseMeasured":False,
                      "admissionRequested":False, "acquisitionStarted":False}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
