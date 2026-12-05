"""Quantify sensitivity to an inter-block duration change in the F06 review roster."""
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).parent.parent
ROSTER = ROOT / "BKL051-F06-roster-candidato-controbilanciato-20261205/sequenza-240-pose-candidata-per-revisione.csv"
MODEL = ROOT / "BKL051-F06-sessioni-complementari-ordine-20261205/verifica.py"
ROSTER_PIN = "ad171d0205e0845941adfa05ee8025762de5e27f69751519578d45ba8520791b"
MODEL_PIN = "8a3a0853de6be5036cb7fa9663af146c91212cb0925da481e53926c51289eafb"


def pinned(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs for {path.name}")
    return raw


def assess(rows, session, model):
    core = model["core"]
    dot, solve = core["dot"], core["solve"]
    frames = {(int(r["blockSequence"]), int(r["frame"])): r for r in rows
              if int(r["session"]) == session and int(r["blockSequence"]) <= 16}
    if set(frames) != {(b, f) for b in range(1, 17) for f in range(6)}:
        raise ValueError("Incomplete connected blocks")
    treatments, transitions = [], []
    for block in range(1, 17):
        prior = frames[block, 0]["durationLabel"]
        target = frames[block, 1]
        treatments.append((target["gapLabel"],
                           "stay" if prior == target["durationLabel"] else "switch",
                           target["durationLabel"]))
        transitions.append(int(block > 1 and frames[block - 1, 5]["durationLabel"] != prior))
    model["balance"](treatments)
    output = {}
    ordinary = model["weights"](treatments, interaction=False)
    for interaction in (False, True):
        base = model["matrix"](treatments, interaction=interaction)
        design = [(*row, carry) for row, carry in zip(base, transitions, strict=True)]
        columns = list(zip(*design, strict=True))
        gram = [[dot(a, b) for b in columns] for a in columns]
        tests = []
        for label, low, high in core["cells"]():
            target = [0]*7 + [int(high == cell) - int(low == cell) for cell in core["CELLS"][1:]]
            target += [0]*(len(columns) - len(target))
            try:
                coeff = solve(gram, target)
            except StopIteration:
                raise ValueError("Carryover model is rank deficient") from None
            weights = [dot(row, coeff) for row in design]
            if [dot(col, weights) for col in columns] != target:
                raise ValueError("Exact contrast constraint differs")
            tests.append({"contrast": label,
                          "baseResponseToCarryover": str(dot(ordinary[label], transitions)),
                          "varianceMultiplierVsAdditive": str(dot(weights, weights) /
                                                                dot(ordinary[label], ordinary[label]))})
        output["carryoverAndOrderInteraction" if interaction else "carryoverOnly"] = {
            "residualDegreesOfFreedom": len(design) - len(columns),
            "worstVarianceMultiplier": str(max(Fraction(r["varianceMultiplierVsAdditive"]) for r in tests)),
            "contrasts": tests,
        }
    return {"session": session, "durationChangeBeforeBlocks": [i for i, x in enumerate(transitions, 1) if x],
            "firstBlockHasNoMeasuredPredecessor": True, "models": output}


def main():
    pinned(MODEL, MODEL_PIN)
    model = runpy.run_path(str(MODEL))
    rows = list(csv.DictReader(StringIO(pinned(ROSTER, ROSTER_PIN).decode("utf-8"))))
    if len(rows) != 240:
        raise ValueError("Unexpected roster size")
    print(json.dumps({"schema": "BKL051_F06_INTERBLOCK_CARRYOVER_SENSITIVITY_V1",
                      "rosterSha256": ROSTER_PIN,
                      "sessions": [assess(rows, s, model) for s in (1, 2)],
                      "acquisitionStarted": False, "admissionRequested": False,
                      "physicalCarryoverMeasured": False}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
