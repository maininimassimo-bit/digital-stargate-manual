from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np


PARENT="504dd736d9693205106af8099b2aab52dab09463df6a648071575d12f4dd3c73"
PARENT_PLAN="afe01b76162cca86c1c61ff5a29e19b0f8d543172ee1ace8ed5add94a8ffd3fd"
FIELD_WIDTH=1014
SCALES=(0,1,2,3)


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def test(cells, prior, plan):
    ids=np.asarray([r["pixel"] for r in cells])
    assert len(set(ids))==len(cells)
    xy=np.column_stack((ids%FIELD_WIDTH,ids//FIELD_WIDTH))
    design=np.asarray([[1,r["east"],r["north"],r["red"],r["shassa"]] for r in cells])
    observed=np.asarray([r["ha"] for r in cells])
    results={str(r):[] for r in SCALES}
    for ref in prior:
        chip=np.fromiter((c["pair"]==ref["ccdPair"] for c in cells),bool)
        held=chip&np.fromiter((c["quadrant"]==ref["quadrant"] for c in cells),bool)
        train=chip&~held
        assert (train.sum(),held.sum())==(ref["train"],ref["test"])
        near=np.full(len(cells),np.inf)
        if held.any():
            near=np.abs(xy[:,None,:]-xy[held][None,:,:]).max(axis=2).min(axis=1)
        for radius in SCALES:
            selected=train&(near>radius)
            item=dict(ccdPair=ref["ccdPair"],quadrant=ref["quadrant"],train=int(selected.sum()),test=int(held.sum()),
                      removedByBuffer=int(train.sum()-selected.sum()))
            if selected.sum()<plan["minimumTrainingCells"] or held.sum()<plan["minimumHeldoutCells"]:
                item["status"]="INSUFFICIENT_SPATIAL_SUPPORT"
            else:
                rms={}
                coefs={}
                for cols,label in ((3,"plane"),(4,"plane+r"),(5,"plane+r+SHASSA")):
                    view=design[:,:cols]
                    fit,_,rank,_=np.linalg.lstsq(view[selected],observed[selected],rcond=None)
                    if rank!=cols:
                        break
                    rms[label]=float(np.sqrt(np.mean((observed[held]-view[held]@fit)**2)))
                    coefs[label]=fit
                if len(rms)!=3:
                    item["status"]="RANK_DEFICIENT"
                else:
                    item.update(status="EVALUATED",rmse=rms,comparisonCoefficient=float(coefs["plane+r+SHASSA"][-1]),
                                improvementFraction=1-rms["plane+r+SHASSA"]/rms["plane+r"])
            if radius==0:
                assert item["status"]==ref["status"]
                if item["status"]=="EVALUATED":
                    assert all(np.isclose(item["rmse"][label],ref["rmse"][label],atol=1e-10,rtol=0) for label in item["rmse"])
                    assert np.isclose(item["comparisonCoefficient"],ref["comparisonCoefficient"],atol=1e-10,rtol=0)
            results[str(radius)].append(item)
    return results


def main(base,out):
    evidence=json.loads(pinned(base/"riscontro.json",PARENT).read_bytes())
    policy=json.loads(pinned(base/"protocollo.json",PARENT_PLAN).read_bytes())
    thresholds={}
    for cutoff, prior in evidence["thresholds"].items():
        folds=test(prior["cellsDetail"],prior["folds"],policy)
        thresholds[cutoff]={}
        for radius, block in folds.items():
            items=[row for row in block if row["status"]=="EVALUATED"]
            thresholds[cutoff][radius]=dict(evaluated=len(items),
                improved=sum(row["improvementFraction"]>0 for row in items),
                positiveCoefficient=sum(row["comparisonCoefficient"]>0 for row in items),
                medianImprovement=float(np.median([row["improvementFraction"] for row in items])) if items else None,
                folds=block)

    report=dict(schema="BKL046_M20_VPHAS_SHASSA_SPATIAL_GUARD_V1",thresholds=thresholds,
                parentResultSha256=PARENT,parentProtocolSha256=PARENT_PLAN,originalFoldsReproduced=True,
                guard="Chebyshev distance in native SHASSA detector pixels; remove training within each radius of any held cell",
                sameHeldoutCellsAtEveryRadius=True,psfEquivalenceEstablished=False, modelRespectsBandpass=False,
                nativeExecutions=0,scientificClosures=0)
    with out.open("x", encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
