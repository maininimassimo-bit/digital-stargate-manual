"""Check estimability and variance when adding synthetic time terms to F06."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ENGINE="5593da1b8aba130b0d3b5d521d2e73ab8b3eee11f5d9564075753cda615d3eb4"
PRIOR="0749da2c8b34823daa861be4ac3fbef9b0237ff9c395084a049350057f261d8e"
WEIGHTS="95d2a00d4e6d843ad9d2f87829c0d3a8a7304e79eb21a8b2bc8d6fa7fc382740"
NOMINAL="linearElapsedAtFirstResponse"
SQUARED="quadraticElapsedAtFirstResponse"
IN_FRAME="quadraticElapsedBeforeFirstMinusMedian"
PROFILES={
    "elapsedLinear":(NOMINAL,),
    "elapsedLinearAndQuadratic":(NOMINAL,SQUARED),
    "withinBlockQuadratic":(IN_FRAME,),
    "allElapsedTerms":(NOMINAL,SQUARED,IN_FRAME),
}


def checked(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest,path
    return path


def calculate(root,output):
    prior_folder=root/"BKL051-F06-proiezione-deriva-temporale-336-20261206"
    old=json.loads(checked(prior_folder/"riscontro.json",PRIOR).read_bytes())
    projection=runpy.run_path(str(checked(prior_folder/"proietta-deriva.py",ENGINE)))
    engine=runpy.run_path(str(checked(root/"BKL051-F06-pesi-contrasti-336-20261205"/"pesi.py",WEIGHTS)))
    roster,select,core=engine["load"](root)
    results=[]
    for session in (1,2):
        connected=engine["connected"](roster,session)
        labels=[label for label,_ in connected]
        by_block=projection["synthetic_times"](roster,session)
        innovation,_=projection["responses"](labels,by_block)
        for initial in (False,True):
            original=engine["weigh"](connected,initial,[],select,core)
            reference,=[d for d in old["profiles"] if (d["session"],d["firstBlockIndicator"])==(session,initial)]
            assert set(original["terms"])==set(reference["projections"][NOMINAL]["exactPerContrast"])
            for name in (NOMINAL,SQUARED,IN_FRAME):
                assert {
                    label:str(sum(F(t["weights"][b])*v for b,v in zip(labels,innovation[name],strict=True)))
                    for label,t in original["terms"].items()
                }==reference["projections"][name]["exactPerContrast"]
            fitted={}
            for name,effects in PROFILES.items():
                def terms(cells,reference,first):
                    rows=select["design"](cells,reference,first)
                    return [row+[innovation[e][i] for e in effects] for i,row in enumerate(rows)]
                combined=dict(select,design=terms)
                result=engine["weigh"](connected,initial,[],combined,core)
                estimates={}
                for contrast,target in result["terms"].items():
                    if not target["estimable"]:
                        estimates[contrast]={"estimable":False}
                        continue
                    assert original["terms"][contrast]["estimable"]
                    ratio=F(target["variancePerUnitNoise"])/F(original["terms"][contrast]["variancePerUnitNoise"])
                    assert ratio>=1
                    projection_actual={
                        r:str(sum(F(target["weights"][b])*v for b,v in zip(labels,innovation[r],strict=True)))
                        for r in (NOMINAL,SQUARED,IN_FRAME)
                    }
                    assert all(projection_actual[mode]=="0" for mode in effects)
                    estimates[contrast]=dict(estimable=True,ratioExact=str(ratio),ratio=float(ratio),
                                             remainingSyntheticProjection=projection_actual)
                feasible=[v for v in estimates.values() if v["estimable"]]
                fitted[name]=dict(additionalTerms=list(effects),rank=result["modelRank"],residualDf=result["residualDf"],
                                  estimable=len(feasible),maxVarianceFactor=max((r["ratio"] for r in feasible),default=None),
                                  contrasts=estimates)
            results.append(dict(session=session,firstBlockIndicator=initial,baselineRank=original["modelRank"],
                                baselineDf=original["residualDf"],variants=fitted))
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"schema":"BKL051_F06_CONTRAST_TIME_ADJUSTMENT_SENSITIVITY_336_V1",
                   "frozenRosterSha256":engine["ROSTER_PIN"],"priorProjectionSha256":PRIOR,
                   "physicalAcquisitionRead":False,"usesSyntheticClock":True,"productionQualified":False,
                   "modifiedFrozenAcquisitionDesign":False,"noResponseExclusions":True,"sessions":results},
                  f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    calculate(*map(Path,sys.argv[1:]))
