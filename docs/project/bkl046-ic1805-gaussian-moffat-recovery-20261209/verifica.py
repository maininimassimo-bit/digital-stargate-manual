"""Independently verify the exported flux metrics using only the archived samples."""
import json
from pathlib import Path
from statistics import median, quantiles
import sys


def main(root):
    report=json.loads((root/"riscontro.json").read_bytes())
    raw=json.loads((root/"campioni.json").read_bytes())
    models=[tuple(model) for model in report["models"]]
    cells=set()
    worst=0
    for row in report["rows"]:
        key="-".join(str(row[name]) for name in ("channel","radius","calibration","correction"))
        i=models.index((row["profile"],row["matchedGaussianSigma"]))
        cell=(key,i)
        assert cell not in cells
        cells.add(cell)
        stars=raw[key]
        assert len(stars)==row["cohort"]==len(report["cohort"][row["channel"]])
        scores=[]
        for mode, name in enumerate(("directP90","debayerP90")):
            signed=[100*(half[i]-1) for star in stars for half in star[mode]]
            risk=quantiles([abs(x) for x in signed],n=10,method="inclusive")[-1]
            worst=max(worst,abs(risk-row[name]),abs(median(signed)-row["medianSignedErrorsPct"][mode]))
            scores.append(risk)
        assert abs((scores[1]-scores[0])-row["recoveryDeltaPp"])<1e-12
        agrees=(row["realRepeatabilityDeltaPp"]*row["recoveryDeltaPp"])>0
        assert agrees==row["repeatabilityAndRecoveryAgree"]
    assert len(cells)==216 and len(raw)==54 and worst<1e-12
    print(json.dumps({"cellsVerified":len(cells),"configurationsVerified":len(raw),
                      "pythonStatisticsVerified":True,"withinTolerance":True},sort_keys=True))


if __name__=="__main__":
    main(Path(sys.argv[1]))
