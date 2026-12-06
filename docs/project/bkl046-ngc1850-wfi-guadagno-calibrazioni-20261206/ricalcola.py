"""Reevaluate the photon-noise injection bounds with contemporaneous WFI gains."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

import numpy as np

BASE = "BKL046-NGC1850-WFI-rumore-fotonico-iniezioni-20261206"
VERIFIER = "c5fddf83de72481710bc4e789f3b20194e9e24b0d1d79be2b31b4a68ce794ea5"
PREVIOUS = "33da7697f2a7873fa008105d54902cc7294863498749fd8ce33787745ab83133"
POSE_CHIPS = (("night25",4),("night25",1),("night26",1),("night26",1))


def span(report,key):
    records = [row for row in report["results"]
               if (row["night"],row["chip"])==key and row["usableTiles"]]
    if len(records) < 2:
        raise ValueError(f"{key}: fewer than two usable flat pairs")
    quartiles = [r["gainQuartilesElectronPerADU"] for r in records]
    return (min(q[0] for q in quartiles), float(np.median([q[1] for q in quartiles])),
            max(q[2] for q in quartiles))


def summarize(result):
    report = {}
    for value in (2048,4096,8192,16384,32768):
        subset = [row for case in result["cases"] for row in case["levels"]
                  if row["injectedADU"]==value]
        assert len(subset)==54
        b = [v["targetProbabilityLowerBound"] for v in subset]
        report[str(value)] = dict(scenarios=len(subset), lowerBoundRange=[min(b),max(b)],
                                  scenariosMeeting95=sum(p>=.95 for p in b))
    return report


def main(root,input_gain,output):
    raw=input_gain.read_bytes()
    gain=json.loads(raw)
    path=root/BASE/"verifica.py"
    assert sha256(path.read_bytes()).hexdigest()==VERIFIER
    old_raw=(root/BASE/"riscontro.json").read_bytes()
    assert sha256(old_raw).hexdigest()==PREVIOUS
    old=json.loads(old_raw)
    trace=json.loads((root/"BKL046-NGC1850-WFI-Garrido-20261205/riscontro-traccia-locale.json").read_bytes())
    assert tuple(("night"+p["id"][12:14],int(p["chip"].split(".")[1].removeprefix("CHIP"))) for p in trace["poses"]) == POSE_CHIPS
    measured=tuple(span(gain,key) for key in POSE_CHIPS)
    alternatives=tuple(tuple(s[q] for s in measured) for q in range(3))
    prior=runpy.run_path(str(path))
    old_main=prior["main"]
    old_main.__globals__["GAINS"]=alternatives
    with tempfile.TemporaryDirectory(prefix="wfi-gain-noise-") as tmp:
        result_path=Path(tmp)/"conditional.json"
        old_main(root,result_path)
        actual=json.loads(result_path.read_bytes())
    result=dict(schema="BKL046_WFI_CALIBRATED_GAIN_ADDED_PHOTON_SENSITIVITY_V1",
                calibrationReportSha256=sha256(raw).hexdigest(), previousSensitivitySha256=PREVIOUS,
                poseGainQuartileScenariosElectronPerADU=alternatives,
                boundsWithMeasuredGain=summarize(actual), previousBounds=summarize(old),
                geometryAndControlsUnchanged=True, conditionalOnAddedPhotonNoise=True,
                excludesCalibrationOfAbsoluteFlux=True,
                independentSpectrumQualified=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        f.write(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
