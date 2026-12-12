"""Compare additive covariance from September matched dark pairs with flat differences."""
from decimal import Decimal
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
from statistics import median
import sys

INPUTS = {
    "localReport": "bff66f9f559fab8fcafa5ecba4b827e41758785bb0a17989d722dc716ef4e4eb",
    "localHelper": "badc321101de5c8ca2b4de1b3660dc9f34bcb09bcf42a1ed5eb4b19ff61d1d60",
    "axisReport": "80d218df02c905bb1bcdea41118c1d153b251f913cdca9d8d163746f43f1b2e0",
    "darkHelper": "00307d090fbab4e3e1c5a78fcf3df1281b5a1ee93aaffbfb8da04d775a234206",
    "darkReport": "7797116fa5195d6543194c58433363f62028dbb15d299f15f6b3c5bc52d63ab5",
}
KEYS = ("0,1", "0,2", "0,4", "1,0", "1,1")


def checked(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != INPUTS[key]:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def measurements(np, x, y, keys):
    z = x.astype(np.float64) - y
    z -= float(z.mean())
    h,w = z.shape
    z -= z.mean(axis=1)[:,None] + z.mean(axis=0)
    var = float(np.mean(z**2))
    covariance = {}
    for key in keys:
        dy,dx = map(int,key.split(","))
        prediction = (-1/(h-1) if dy else 1)*(-1/(w-1) if dx else 1)
        covariance[key] = float(np.mean(z[:h-dy,:w-dx]*z[dy:,dx:])) - prediction*var
    return dict(pixelVarianceADU2=var, lagExcessCovarianceADU2=covariance)


def comparison(flat, q, dark, key):
    pop = flat["interactionVariance"]*(flat["shape"][0]*flat["shape"][1]-1)/(flat["shape"][0]*flat["shape"][1])
    flatcov = flat["lag"][key]["excess"]*pop
    # Two independently acquired darks differ with q=1. Reweight their
    # pooled additive covariance to match the flat statistic x - q*y.
    additive = (1+q*q)*dark["lagExcessCovarianceADU2"][key]/2
    return dict(flatCovarianceADU2=flatcov, projectedDarkCovarianceADU2=additive,
                darkFractionOfFlat=additive/flatcov if flatcov else None)


def aggregate(a,b):
    return {"pixelVarianceADU2": (a["pixelVarianceADU2"]+b["pixelVarianceADU2"])/2,
            "lagExcessCovarianceADU2":{key:(a["lagExcessCovarianceADU2"][key]+b["lagExcessCovarianceADU2"][key])/2
                                      for key in KEYS}}


def main(root, runtime, dst):
    folder = root/"BKL051-F06-rumore-correlazioni-locali-20261206"
    flat = json.loads(checked(folder/"riscontro.json", "localReport"))
    checked(folder/"verifica.py","localHelper")
    axes = json.loads(checked(root/"BKL051-F06-rumore-componenti-assi-20261206"/"riscontro.json","axisReport"))
    dark_folder = root/"BKL051-F06-dark-abbinati-settembre-M51-20261204"
    helper = dark_folder/"verifica.py"
    checked(helper,"darkHelper")
    d = runpy.run_path(str(helper))
    historical = json.loads(checked(dark_folder/"riscontro.json","darkReport"))
    sys.path.insert(0,str(runtime))
    import numpy as np
    raw = d["pinned"](d["INVENTORY"],"inventory")
    rows = [json.loads(row) for row in raw.splitlines() if row.strip()]
    candidates = [r for r in rows if all(r["keywords"].get(k)==[v] for k,v in d["CAMERA"].items())]
    if len(candidates) != 20:
        raise ValueError("Archived matched camera state differs")
    pairs = list(combinations(range(5),2))
    assignments = [(a,b) for a,b in combinations(pairs,2) if len(set(a+b))==4]
    if len(assignments) != 15:
        raise ValueError("Disjoint pairing definition differs")
    seen=set()
    out=[]
    for group in historical["byFilter"]:
        band=group["filter"]
        selected=sorted((r for r in candidates if r["keywords"]["EXPTIME"]==[group["exposureSeconds"]]),
                        key=lambda r:r["keywords"]["DATE-OBS"][0])
        if len(selected)!=5 or any(r["keywords"]["DATE-OBS"][0][:10]!="2026-09-16" for r in selected):
            raise ValueError("Dark exposure or date differs")
        imgs=[]
        for row, frozen in zip(selected,group["sourceFrames"],strict=True):
            image, pin = d["decode"](row,np)
            if pin != frozen["sha256"] or pin in seen:
                raise ValueError("Dark source fingerprint or disjointness differs")
            seen.add(pin)
            imgs.append(image)
        measured = {case:measurements(np, imgs[case[0]], imgs[case[1]], KEYS) for case in pairs}
        combos = {ab:aggregate(measured[ab[0]],measured[ab[1]]) for ab in assignments}
        nominal = combos[((0,1),(2,3))]
        f, = [g for g in flat["filters"] if g["filter"]==band]
        a, = [g for g in axes["filterStatistics"] if g["filter"]==band]
        day, = [g for g in f["groups"] if g["date"]=="2026-09-16"]
        ratios, = [g for g in a["byDate"] if g["date"]=="2026-09-16"]
        if Decimal(group["exposureSeconds"]) != Decimal(str(day["exposureSeconds"])):
            raise ValueError("Dark and flat durations differ")
        comparisons=[]
        for px, earlier in zip(day["cases"],ratios["pairs"],strict=True):
            if px["inputRefs"]!=earlier["inputRefs"]:
                raise ValueError("Frozen flat order differs")
            values={}
            for key in KEYS:
                projected = [comparison(px,earlier["q"],alternative,key)["projectedDarkCovarianceADU2"]
                             for alternative in combos.values()]
                values[key] = comparison(px,earlier["q"],nominal,key) | {"projectedDarkMinMaxADU2":[min(projected),max(projected)]}
            comparisons.append({"flatInputRefs":px["inputRefs"],"q":earlier["q"],"byLag":values})
        out.append({"filter":band,"exposureSeconds":group["exposureSeconds"],
                    "maxNearestFlatToDarkSeconds":group["maxNearestFlatToDarkSeconds"],
                    "darkFiles":[r["sha256"] for r in group["sourceFrames"]],
                    "byDarkPair":{f"D{i+1},D{j+1}":value for (i,j),value in measured.items()},
                    "nominal":nominal,"flatComparisons":comparisons})
    if len(seen)!=20:
        raise ValueError("Dark identity coverage differs")
    result={"schema":"BKL051_F06_DARK_FLAT_LOCAL_COVARIANCE_V1","inputs":INPUTS,
            "verifiedDarkFrames":len(seen),"septemberFlatPairs":8,"assignmentsPerFilter":15,
            "adjustment":"Reweight only under independent equal-covariance additive-noise model",
            "instrumentSerialAttested":False,"controlledIlluminationUsed":False,
            "physicalGainQualified":False,"scientificClosure":False,"filters":out}
    with dst.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))