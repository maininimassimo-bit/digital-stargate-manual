"""Decompose historical flat-pair variance into orthogonal readout-axis components."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import runpy
from statistics import median
import sys

HELPER = "15899b4e72417c2b2a4fd192328e99d8e9aa9b55fbbe61bbc1a447974f603754"
BASELINE = "d49c4f49e0c47a096454b4cfd936780ef4e7404922f71349916e949bdfe38cbd"
COMPONENTS = ("total", "rowMean", "columnMean", "interaction")


def pinned(path, expected):
    contents = path.read_bytes()
    if sha256(contents).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return contents


def decompose(np, left, right, q):
    diff = left.astype(np.float64) - q*right
    diff -= float(np.mean(diff))
    height,width = diff.shape
    row = diff.mean(axis=1)
    column = diff.mean(axis=0)
    ans = (
        float(np.dot(diff.ravel(), diff.ravel())),
        float(width*np.dot(row, row)),
        float(height*np.dot(column, column)),
        float(np.square(diff-row[:,None]-column).sum()),
    )
    if not np.isclose(ans[0], sum(ans[1:]), rtol=2e-12, atol=1e-10):
        raise ValueError("Orthogonal components do not reconstruct total energy")
    return {name:energy/(diff.size-1) for name,energy in zip(COMPONENTS,ans,strict=True)}


def describe(values):
    return {"minimum":min(values), "median":median(values), "maximum":max(values)}


def main(root, output):
    old = json.loads(pinned(root/"BKL051-F06-rumore-trasferimento-date-20261206/riscontro.json", BASELINE))
    reader = root/"BKL051-F06-deriva-flat-M51-20261204/verifica.py"
    pinned(reader, HELPER)
    u = runpy.run_path(str(reader))
    material = json.loads(u["pinned"](u["MATERIAL"]/"material.json",u["MATERIAL_SHA"]))
    contract = u["bound_json"](material["calibrationContract"])
    design = u["bound_json"](material["calibrationPairDesign"])
    groups = {g["groupRef"][-2:]:g for g in design["groups"]}
    refs = {r["inputRef"]:r for r in contract["snapshot"]["rows"]}
    sys.path.insert(0,str(u["RUNTIME"]))
    import numpy as np
    prefixes = PureWindowsPath("K:/DigitalStarGate/BKL051/work")
    files = {}

    def image(ref):
        info = refs[ref]
        if (info["sha256"] != old["inputFileSha256"][ref] or ref in files
                or tuple(info[k] for k in ("camera","gainSetting","offsetSetting","setTemperatureC")) != ("695A-M",15,132,-10)):
            raise ValueError("Flat identity or detector state differs")
        relative = PureWindowsPath(info["path"]).relative_to(prefixes)
        if ".." in relative.parts:
            raise ValueError("Flat path escapes the archived work root")
        files[ref] = info["sha256"]
        return u["pixels"](np,info,dict(info,path=root.joinpath(*relative.parts)))

    details = []
    for band in old["filters"]:
        by_date = []
        for prior in band["dates"]:
            group = groups[prior["group"]]
            rows = []
            if [r["inputRefs"] for r in group["pairs"]] != [r["inputRefs"] for r in prior["pairs"]]:
                raise ValueError("Frozen disjoint pairing differs")
            for pair in prior["pairs"]:
                a,b = pair["inputRefs"]
                left,right = image(a),image(b)
                q = float(left.sum(dtype=np.uint64)/right.sum(dtype=np.uint64))
                denom = float(left.mean()+q*q*right.mean())
                if not np.isclose(q,pair["globalMeanNormalization"],rtol=1e-13,atol=0):
                    raise ValueError("Historical scale differs")
                variance = decompose(np,left,right,q)
                ratios = {key:value/denom for key,value in variance.items()}
                if not np.isclose(ratios["total"],pair["varianceToRawSignalADU"]["fullFrameAdu"],rtol=1e-9,atol=1e-13):
                    raise ValueError("Historical total variance does not reproduce")
                rows.append({"inputRefs":[a,b],"q":q,"varianceADU2":variance,
                             "varianceOverRawSignalADU":ratios,"additiveAxisFraction":
                             (variance["rowMean"]+variance["columnMean"])/variance["total"]})
            by_date.append({"group":prior["group"],"date":prior["date"],"exposureSeconds":prior["exposure"],
                            "pairs":rows,"additiveAxisFraction":describe([r["additiveAxisFraction"] for r in rows]),
                            "componentRatioADU":{key:describe([r["varianceOverRawSignalADU"][key] for r in rows])
                                               for key in COMPONENTS}})
        a,b = by_date
        comparison = {key: b["componentRatioADU"][key]["median"]/a["componentRatioADU"][key]["median"]-1
                      for key in COMPONENTS}
        details.append({"filter":band["filter"],"byDate":by_date,"septemberVsMarch":comparison})
    if len(files) != 56 or files != old["inputFileSha256"] or len(set(files.values())) != 56:
        raise ValueError("Archived measurement set differs")
    result = {"schema":"BKL051_F06_FLAT_VARIANCE_AXES_V1","referenceReportSha256":BASELINE,
              "headerReaderSha256":HELPER,"flatFileSha256":files,"pairCount":28,
              "basis":"Orthogonal projections of centered scaled flat difference",
              "filterStatistics":details,"historicalOnly":True,"controlledIlluminationUsed":False,
              "periodMatchedDarksUsed":False,"physicalGainQualified":False,"canonicalAdmission":False}
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))