"""Summarize local variance diagnostics with groups and block phases retained."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def interval(values):
    return [min(values),median(values),max(values)]


def main(src,dst):
    raw = src.read_bytes()
    doc = json.loads(raw)
    cases = [r for f in doc["filters"] for g in f["groups"] for r in g["cases"]]
    if len(cases) != 28:
        raise ValueError("Frozen pair count differs")
    result = {"sourceSha256":sha256(raw).hexdigest(),"pairCount":len(cases),
              "allLagExcessRange":{k:interval([r["lag"][k]["excess"] for r in cases]) for k in cases[0]["lag"]},
              "allBlockVarianceFactorRange":{k:interval([
                  r["blocks"][k]["normalizedVarianceFactor"] for r in cases]) for k in cases[0]["blocks"]},
              "phaseAbsoluteDeltaRange":{str(side):interval([abs(
                  r["blocks"][f"{side},0"]["normalizedVarianceFactor"]
                  -r["blocks"][f"{side},{side//2}"]["normalizedVarianceFactor"]) for r in cases])
                  for side in (2,4,8,16)},
              "conditionGroups":[{"filter":f["filter"],"date":g["date"],"pairs":len(g["cases"]),
                  "lagExcessRange":g["lagExcessRange"],"normalizedBlockVarianceRange":g["normalizedBlockVarianceRange"]}
                  for f in doc["filters"] for g in f["groups"]],
              "controlledCalibration":False,"physicalGainQualified":False}
    with dst.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))