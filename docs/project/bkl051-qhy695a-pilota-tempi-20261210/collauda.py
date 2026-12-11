"""Verify pilot interpolation and failure modes with known synthetic responses."""

import json
from pathlib import Path

from pilota import recommend


ROOT = Path(__file__).resolve().parent
PLAN = ROOT.parent / "BKL051-QHY695A-Piano-Acquisizione-Gain-20261209/piano.json"
TARGETS = json.loads(PLAN.read_bytes())["targetFractionsOfMeasuredNetSaturation"]
TIMES = (0.01,0.02,0.04,0.15,0.35,0.55,0.75,0.90,1.10,1.30)


def fixture(slope=60000):
    return [{"exposureSeconds":time,"signalAdu":min(slope*time,slope),
             "endpointSeen":time>1} for time in TIMES]


def refuses(rows, step, expected):
    try:
        recommend(rows,TARGETS,step)
    except ValueError as error:
        if str(error)==expected:
            return expected
        raise
    raise AssertionError(f"Expected refusal {expected}")


first = recommend(fixture(),TARGETS,0.001)
second = recommend(fixture(55000),TARGETS,0.001)
assert len(first["exposures"])==len(second["exposures"])==12
error=max(abs(row["interpolatedFraction"]-row["targetFraction"]) for row in first["exposures"])
assert error < 1e-10
assert first["observedPlateauAdu"]==60000 and second["observedPlateauAdu"]==55000

no_plateau=fixture()
no_plateau[-1]["signalAdu"]=63000
nonlinear=fixture()
nonlinear[4]["signalAdu"]*=0.90
bad_anchor=fixture()
bad_anchor[0]["signalAdu"]*=0.85
early_clipping=fixture()
early_clipping[6]["endpointSeen"]=True
negatives=[
    refuses(no_plateau,0.001,"PILOT_NO_SATURATION_PLATEAU"),
    refuses(nonlinear,0.001,"PILOT_TARGETS_OUTSIDE_LINEAR_BRACKET"),
    refuses(bad_anchor,0.001,"PILOT_LINEAR_ANCHORS"),
    refuses(early_clipping,0.001,"PILOT_TARGETS_OUTSIDE_LINEAR_BRACKET"),
    refuses(fixture(),0.05,"PILOT_EXPOSURE_RESOLUTION"),
]
print(json.dumps({"syntheticCases":2,"levelsPerCase":12,"maxAbsoluteFractionError":error,
                  "refusals":negatives,"cameraConnected":False,"actualEagleFITS":False,
                  "scientificClosure":False,"nativeExecutions":0},sort_keys=True))
