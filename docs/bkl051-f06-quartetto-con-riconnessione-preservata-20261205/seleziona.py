"""Find a balanced extra F06 quartet that supports a within-session residual estimate."""
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import permutations
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).parent.parent
PRIOR = ROOT / "BKL051-F06-trascinamento-tra-blocchi-20261205/verifica.py"
PRIOR_PIN = "15424982131fb37780715b9bbeb5151da4888d094da2c0cd3c4e555005acc922"


def prior_duration(cell):
    _, change, duration = cell
    if change == "stay":
        return duration
    return "D2" if duration == "D1" else "D1"


def design(cells, reference, initial):
    rows = []
    for i, cell in enumerate(cells):
        quartet, position = divmod(i, 4)
        order = [1, *[int(quartet == j) for j in (1, 2, 3, 4)],
                 *[int(position == j) for j in (1, 2, 3)]]
        treatment = [int(cell == c) for c in reference[1:]]
        interaction = (2*quartet-3)*(2*position-3)
        carry = int(i > 0 and cells[i-1][2] != prior_duration(cell))
        rows.append([*order, *treatment, interaction, carry, *([int(i == 0)] if initial else [])])
    return rows


def worst_ratio(sequence, baseline, model, initial):
    core = model["core"]
    dot, solve = core["dot"], core["solve"]
    matrix = design(sequence, core["CELLS"], initial)
    columns = list(zip(*matrix, strict=True))
    gram = [[dot(a, b) for b in columns] for a in columns]
    maximum = Fraction(0)
    for label, low, high in core["cells"]():
        target = [0]*8 + [int(high == c)-int(low == c) for c in core["CELLS"][1:]]
        target += [0]*(len(columns)-len(target))
        try:
            coefficients = solve(gram, target)
        except StopIteration:
            return None
        weights = [dot(row, coefficients) for row in matrix]
        if [dot(col, weights) for col in columns] != target:
            raise ValueError("Invalid exact contrast")
        maximum = max(maximum, dot(weights, weights) / dot(baseline[label], baseline[label]))
    return maximum


def session_candidates(rows, session, model):
    core = model["core"]
    slots = {(int(r["blockSequence"]), int(r["frame"])): r for r in rows
             if int(r["session"]) == session and int(r["blockSequence"]) <= 16}
    cells = []
    for b in range(1, 17):
        target = slots[b, 1]
        previous = slots[b, 0]["durationLabel"]
        cells.append((target["gapLabel"], "stay" if target["durationLabel"] == previous else "switch",
                      target["durationLabel"]))
        if slots[b, 5]["durationLabel"] != target["durationLabel"]:
            raise ValueError("Final target duration differs")
    model["balance"](cells)
    baseline = model["weights"](cells, interaction=False)
    reference = core["CELLS"]
    reconnect, = [r for r in rows if int(r["session"]) == session
                  and r["blockSequence"] == "17" and r["frame"] == "0"]
    if reconnect["connectionArm"] not in ("reconnect", "remain_connected") or reconnect["role"] != "prior":
        raise ValueError("Unexpected reconnect boundary")
    tested = 0
    boundaries_preserved = 0
    qualified = []
    for parity in (0, 1):
        half = tuple(cell for idx, cell in enumerate(reference) if idx.bit_count() % 2 == parity)
        if any(len({cell[i] for cell in half}) != 2 for i in range(3)):
            raise ValueError("Imbalanced extra quartet")
        for extra in permutations(half):
            tested += 1
            if extra[-1][2] != cells[-1][2] or prior_duration(extra[0]) != cells[-1][2]:
                continue
            boundaries_preserved += 1
            base = worst_ratio(cells+list(extra), baseline, model, False)
            initial = worst_ratio(cells+list(extra), baseline, model, True)
            if base is not None and initial is not None:
                qualified.append(((max(base, initial), base, initial), extra))
    if tested != 48 or not qualified:
        raise ValueError("Incomplete quartet search")
    (worst, base, initial), extra = min(qualified)
    return {"session": session, "evaluatedExtraQuartets": tested,
            "boundaryQualifiedQuartets": boundaries_preserved, "fullRankUnderBothModels": len(qualified), "additionalTreatments": extra,
            "residualDf": 3, "residualDfWithInitialBlockIndicator": 2,
            "worstVarianceRatio": str(worst), "withoutInitialBlockIndicator": str(base),
            "withInitialBlockIndicator": str(initial),
            "transitionBeforeExtraQuartet": cells[-1][2] != prior_duration(extra[0]),
            "firstControlArm": reconnect["connectionArm"],
            "originalTransitionToReconnectChangesDuration": cells[-1][2] != reconnect["durationLabel"],
            "candidateTransitionToReconnectChangesDuration": extra[-1][2] != reconnect["durationLabel"]}


def main():
    if sha256(PRIOR.read_bytes()).hexdigest() != PRIOR_PIN:
        raise ValueError("Previous verifier changed")
    prior = runpy.run_path(str(PRIOR))
    prior["pinned"](prior["MODEL"], prior["MODEL_PIN"])
    model = runpy.run_path(str(prior["MODEL"]))
    rows = list(csv.DictReader(StringIO(prior["pinned"](prior["ROSTER"], prior["ROSTER_PIN"]).decode("utf-8"))))
    report = {"schema": "BKL051_F06_EXTRA_QUARTET_PRESERVED_RECONNECT_V1", "rosterSha256": prior["ROSTER_PIN"],
              "sessions": [session_candidates(rows, session, model) for session in (1, 2)],
              "extraConnectedBlocks": 8, "extraExposures": 48, "approvedAcquisitionPlan": False,
              "noiseMeasured": False, "admissionRequested": False, "acquisitionStarted": False}
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
