"""Reproduce the N11B ERR control and measure weighted photometry with gaps."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


ROOT=Path(__file__).resolve().parent
PROTOCOL_SHA="04a62c2d2d2c4e46ae6fb9c2d19652e14b7439cc938bab1987e10e86e7689a19"
WEIGHT_SOURCE="BKL046-N11B-Drizzle-Pesi-ERR-20261207"
GAP_SOURCE="BKL046-N11B-Drizzle-Lacune-Controllate-20261207"
OLD_SHA="dba633e9d6b6438975d5051fafbe60b7f800dfeaceb3d7943deff3d2568d08de"
DRIVER_SHA="5425ef222d8c5ecbdab94f1ac2cb9a0ff7319c0998e61798e956a41bea0bbd48"
GAP_SHA="79156a0a17bb0ef8553250adfbd46e1692e452df69da64aa70e12d4a987f50f6"
POLICIES={"oneOrMorePerVisit":1,"bothPerVisit":3}
WEIGHTS=("equalOnErrSupport","inverseVariance")
KEYS=("source","filter","scaleArcsec","pixfrac","alignment","outputPhase","policy")


def fixed(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Fixed data differ: {path.name}")
    return raw


def weighted_products(selected,starts,estimate,coadd,scale,pixfrac,alignment,phase,normalization):
    products=[]
    removed=[]
    for frames in selected.values():
        projected=[]
        count=0
        for frame,start in zip(frames,starts,strict=True):
            sigma=frame["rateSigma"]
            original=(frame["weights"]>0)&np.isfinite(sigma)&(sigma>0)
            valid=original.copy()
            valid[:,start:start+2]=False
            count+=int(original.sum()-valid.sum())
            weights=np.zeros_like(sigma,dtype="float32")
            weights[valid]=1 if estimate==WEIGHTS[0] else (normalization/sigma[valid])**2
            if not np.all(np.isfinite(weights[valid])&(weights[valid]>0)):
                raise ValueError("Invalid perturbed weight")
            projected.append(dict(frame,weights=weights))
        removed.append(count)
        products.append(coadd(projected,scale,pixfrac,alignment,phase))
    return products,removed


def differences(base,rows):
    prior={tuple(row[key] for key in KEYS):row for row in base}
    groups={}
    for layout in ("coincident","separated"):
        for policy in POLICIES:
            subset=[row for row in rows if row["layout"]==layout and row["policy"]==policy]
            accepted=[row for row in subset if all(row["modes"][name]["deltaPercentagePoints"] is not None
                                                  for name in WEIGHTS)]
            paired=[(row,prior[tuple(row[key] for key in KEYS)]) for row in accepted]
            paired=[(row,before) for row,before in paired if all(
                before["modes"][name]["deltaPercentagePoints"] is not None for name in WEIGHTS)]
            weight_changes=[row["modes"][WEIGHTS[1]]["deltaPercentagePoints"]-
                            row["modes"][WEIGHTS[0]]["deltaPercentagePoints"] for row in accepted]
            excursions={}
            for name in WEIGHTS:
                values=[(row["modes"][name]["deltaPercentagePoints"],
                         before["modes"][name]["deltaPercentagePoints"]) for row,before in paired]
                moves=[now-then for now,then in values]
                excursions[name]={"pairedToOriginal":len(values),
                    "gapMinusOriginalRangePp":[min(moves),max(moves)] if moves else None,
                    "visitSignChanges":sum((now>0)!=(then>0) for now,then in values)}
            excluded=Counter(reason for row in subset for mode in row["modes"].values()
                             for reason in mode["exclusions"] if reason is not None)
            groups[f"{layout}/{policy}"]={"cases":len(subset),"bothWeightsMeasurable":len(accepted),
                "medianCoreSupport":float(np.median([row["commonCoreFraction"] for row in subset])),
                "weightOnlyChangeRangePp":[min(weight_changes),max(weight_changes)] if weight_changes else None,
                "weightOnlySignChanges":sum((row["modes"][WEIGHTS[0]]["deltaPercentagePoints"]>0)!=
                    (row["modes"][WEIGHTS[1]]["deltaPercentagePoints"]>0) for row in accepted),
                "exclusionReasonsAcrossVisitsAndWeights":dict(excluded),"versusOriginalDQ":excursions}
    return groups


def evaluate(base,runtime,engine,archive):
    fixed(ROOT/"PROTOCOLLO.md",PROTOCOL_SHA)
    weights=base/WEIGHT_SOURCE
    driver=fixed(weights/"verifica.py",DRIVER_SHA).decode("utf-8")
    previous=json.loads(fixed(weights/"riscontro.json",OLD_SHA))
    gaps=json.loads(fixed(base/GAP_SOURCE/"protocollo.json",GAP_SHA))
    placements={"coincident":(gaps["firstFrameStartColumn"],gaps["secondFrameCoincidentStartColumn"]),
                "separated":(gaps["firstFrameStartColumn"],gaps["secondFrameSeparatedStartColumn"])}
    records=[]

    def audit_gaps(source,band,selected,scale,pixfrac,alignment,phase,coadd,profile,center,normalization):
        for layout,starts in placements.items():
            modes={}
            removed={}
            for name in WEIGHTS:
                modes[name],removed[name]=weighted_products(selected,starts,name,coadd,scale,pixfrac,alignment,
                                                            phase,normalization)
            if removed[WEIGHTS[0]]!=removed[WEIGHTS[1]]:
                raise ValueError("Controlled gaps removed different inputs")
            for policy,threshold in POLICIES.items():
                common=np.logical_and.reduce([(ctx>=threshold)&(weight>0)&np.isfinite(image)
                                               for mode in modes.values() for image,weight,ctx in mode])
                decisions={}
                for name,products in modes.items():
                    measured=[profile(image,np.where(common,weight,0),scale,phase) for image,weight,_ in products]
                    reasons=[reason for _,reason in measured]
                    delta=None
                    if all(reason is None for reason in reasons):
                        delta=float(100*(measured[1][0][1]-measured[0][0][1]))
                    decisions[name]={"deltaPercentagePoints":delta,"exclusions":reasons}
                records.append(dict(source=source,filter=band,scaleArcsec=scale,pixfrac=pixfrac,alignment=alignment,
                    outputPhase=phase,policy=policy,layout=layout,modes=decisions,removedByVisit=removed[WEIGHTS[0]],
                    commonCoreFraction=float(np.count_nonzero(center&common)/center.sum())))

    edge='        for policy in ("oneOrMorePerVisit","bothPerVisit"):'
    if driver.count(edge)!=1:
        raise ValueError("Unexpected frozen driver boundary")
    call=("        audit_gaps(source,band,selected,scale,pixfrac,alignment,phase,"
          "coadd,profile,center,normalization)\n")
    namespace={"__name__":"weighted_drizzle_driver","audit_gaps":audit_gaps}
    exec(compile(driver.replace(edge,call+edge),"pinned-weighted-driver","exec"),namespace)
    baseline=namespace["main"](base,runtime,engine,archive,weights/"protocollo.json")
    if json.loads(json.dumps(baseline))!=previous or len(records)!=384:
        raise ValueError("Frozen weights baseline or factorial roster differs")
    return {"schema":"BKL046_N11B_DRIZZLE_REAL_PHOTOMETRY_GAPS_V1","protocolSha256":PROTOCOL_SHA,
            "frozenWeightReportSha256":OLD_SHA,"measuredCases":len(records),"summary":differences(previous["results"],records),
            "cases":records,"controlledGaps":True,"observedSources":3,"scientificClosure":False,"nativeExecutions":0}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("base","runtime","engine","archive","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    report=evaluate(args.base,args.runtime,args.engine,args.archive)
    encoded=json.dumps(report,indent=2,sort_keys=True,allow_nan=False)
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(encoded+"\n")


if __name__=="__main__":
    main()
