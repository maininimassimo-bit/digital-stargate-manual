from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).parent
DERIVA_SHA = "80afcdbc7398431e5777d934882fcade1747b35f8ca4862658c209f5a283ff3a"


def centered(x,y):
    n = x.size
    xx = n*int((x*x).sum())-int(x.sum())**2
    yy = n*int((y*y).sum())-int(y.sum())**2
    xy = n*int((x*y).sum())-int(x.sum())*int(y.sum())
    if not xx or not yy:
        raise ValueError("Constant input")
    return xy / ((xx*yy)**0.5)


def main():
    report = Path(sys.argv[1])
    helpers = runpy.run_path(str(HERE/"verifica.py"))
    digest = helpers["pinned"]
    base = json.loads(digest(HERE/"riscontro.json",DERIVA_SHA))
    mat = json.loads(digest(helpers["MATERIAL"]/"material.json",helpers["MATERIAL_SHA"]))
    info = helpers["bound_json"](mat["snapshot"])
    custody = helpers["bound_json"](mat["f06Storage"]["custody"])
    refs = {row["inputRef"]:row for row in info["rows"]}
    files = {row["inputRef"]:row for row in custody["copies"]}
    pairs = [row for row in base["rows"] if row["inFrozenDesign"]]
    plan = {"upstreamSha256":DERIVA_SHA,"pairs":[row["pair"] for row in pairs],
            "spatialLagsPixels":[1,2,16,32],"temporalControlHorizontalShiftPixels":32,
            "fullFrameLinearDecomposition":["rowMeans","columnMeans","residual"],
            "controlType":"DESCRIPTIVE_SHIFT_CONTRAST",
            "differenceMapsUseRawAdus":True}
    plan_pin=helpers["stable_write"](HERE/"protocollo-spaziale.json",plan)
    sys.path.insert(0,str(helpers["RUNTIME"]))
    import numpy as np
    images = {}
    diagnostics = []
    for row in pairs:
        left,right = row["pair"]
        x = helpers["pixels"](np,refs[left],files[left]).astype(np.int64)
        y = helpers["pixels"](np,refs[right],files[right]).astype(np.int64)
        delta = y-x
        height,width = delta.shape
        n = delta.size
        total = int(delta.sum())
        sq = int((delta*delta).sum())
        global_term = Fraction(total*total,n)
        energy = sq-global_term
        row_sum = delta.sum(axis=1)
        col_sum = delta.sum(axis=0)
        row_energy = Fraction(int((row_sum*row_sum).sum()),width)-global_term
        col_energy = Fraction(int((col_sum*col_sum).sum()),height)-global_term
        residual = energy-row_energy-col_energy
        if residual < 0 or float(energy/(n-1)) != row["fullFrame"]["unscaledDifferenceSampleVarianceAdu2"]:
            raise ValueError("INDEPENDENT_VARIANCE_REPLAY")
        correlations = {}
        for lag in plan["spatialLagsPixels"]:
            correlations[str(lag)] = {"horizontal":centered(delta[:,:-lag],delta[:,lag:]),
                                      "vertical":centered(delta[:-lag,:],delta[lag:,:])}
        diagnostics.append({"pair":row["pair"],"rowMeanEnergyFraction":float(row_energy/energy),
                            "columnMeanEnergyFraction":float(col_energy/energy),
                            "residualEnergyFraction":float(residual/energy),
                            "spatialCorrelations":correlations})
        images[tuple(row["pair"])] = delta
    temporal=[]
    shift=plan["temporalControlHorizontalShiftPixels"]
    for a,b in combinations(images,2):
        x,y = images[a],images[b]
        temporal.append({"pairs":[a,b],"sameCoordinates":centered(x[:,:-shift],y[:,:-shift]),
                         "shiftedCoordinates":centered(x[:,:-shift],y[:,shift:])})
    value={"planSha256":plan_pin,"varianceReplays":len(diagnostics),"fineStructure":diagnostics,
           "temporal":temporal,"qualifiedControl":False,"scientificClosures":0}
    print(helpers["stable_write"](report,value))


if __name__ == "__main__":
    main()