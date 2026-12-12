"""Join the frozen M42 residual sample to the Gaia DR4 flags, retaining every holdout."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).parent.parent
BASE=ROOT/"BKL046-M42-GaiaDR4-Canon40D-20261205/verifica.py"
BASE_PIN="086a6d856519b11ca6ccd15943bbf53505da812abb8c60f3dd464d4f4cb2ddf7"
FLAGS_PIN="773a2cd4adaddbba6177ae15997adaae59aefa3914fd4fc4c1cb09c4bd995439"
EXPECTED_P90=.2830710320460952


def main():
    directory,runtime,output=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    if sha256(BASE.read_bytes()).hexdigest()!=BASE_PIN:
        raise ValueError("Pinned residual method differs")
    methods=runpy.run_path(str(ROOT/"BKL046-M42-GaiaDR4-Canon40D-Square-20261205/verifica.py"))
    predicted,_,eligible=methods["reference"](np)
    tool=runpy.run_path(str(BASE))
    read=tool["pinned"]
    cohort=json.loads(read(ROOT/"BKL046-CFA-M42-originali-controllo-20261204/dettaglio-fotometria-gaia.json","held"))
    cross=list(csv.DictReader(StringIO(read(ROOT/"BKL046-M42-GaiaDR4-ponte-fotometria-20261205/dr4-crossmatch.csv","cross").decode())))
    to_dr4={r["dr3_source_id"]:r["source_id"] for r in cross if r["probable_match"]=="true"}
    raw=(directory/"dr4-flags.csv").read_bytes()
    if sha256(raw).hexdigest()!=FLAGS_PIN:
        raise ValueError("Flags table differs")
    flags={r["source_id"]:r for r in csv.DictReader(StringIO(raw.decode("utf-8-sig")))}
    if len(flags)!=44 or set(flags)!=set(to_dr4.values()):
        raise ValueError("Catalogue scope differs")
    counts=np.median(np.asarray(cohort["fluxNativeADU"],dtype=float)[:,:,1,1,:].mean(axis=-1),axis=1)
    train=np.asarray(cohort["trainingMask"],dtype=bool)
    test=np.flatnonzero(eligible&~train)
    delta=2.5*np.log10(predicted/counts)
    residual=delta[test]-np.median(delta[eligible&train])
    abs_residual=np.abs(residual)
    p90=float(np.quantile(abs_residual,.9))
    if len(test)!=21 or not np.isclose(p90,EXPECTED_P90,rtol=0,atol=1e-12):
        raise ValueError("Prior residual metric was not reproduced")
    details=[]
    for index,value in zip(test,residual,strict=True):
        dr3=cohort["sourceIds"][index]
        dr4=to_dr4[dr3]
        entry=flags[dr4]
        details.append({"dr3":dr3,"dr4":dr4,"residualMagnitude":float(value),
                        "variability":entry["phot_variable_flag"],"nss":int(entry["non_single_star"] or 0),
                        "environment":int(entry["sea_env_flag"]) if entry["sea_env_flag"] else None})
    worst=sorted(details,key=lambda r:abs(r["residualMagnitude"]),reverse=True)
    by_flags=[("publishedVariable",lambda r:r["variability"]=="VARIABLE"),
              ("possibleOrVariable",lambda r:r["variability"] in ("POSSIBLE","VARIABLE")),
              ("nssFlagSet",lambda r:r["nss"]!=0),
              ("environmentFlagSet",lambda r:r["environment"] not in (0,None))]
    rollup={k:{"allHeld":sum(predicate(r) for r in details),"worstThree":sum(predicate(r) for r in worst[:3])}
            for k,predicate in by_flags}
    withheld=[float(np.quantile(np.delete(abs_residual,i),.9)) for i in range(len(test))]
    result={"cohortPreserved":len(test),"baselineP90Mag":p90,
            "sensitivityOnlyOneHeldStarOmissionP90RangeMag":[min(withheld),max(withheld)],
            "flags":rollup,"worstThree":worst[:3],"flagsSha256":FLAGS_PIN,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=out)


if __name__=="__main__":
    main()