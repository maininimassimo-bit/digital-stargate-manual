"""Compute an upper bound and target sky positions for additional ZTF exposures."""

from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE = "BKL046-M20-Copertura-Interepoca-Giugno08-20261207/verifica.py"
REPORT = "BKL046-M20-Copertura-Interepoca-Giugno08-20261207/riscontro.json"
PINS = {
    SOURCE:"a58285d106e14e75e0ff863134f20404bce5635ecbd52929d7d95f3323714ce6",
    REPORT:"ca5fbedf0d0c53b7193d9a305907c37e0588069dafe2866955a8aa54d1f2eda4",
}


def pinned(root, name):
    raw=(root/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Different parent input: {name}")
    return raw


def opportunity(np, support, sky, slots, after, other, describe):
    references=tuple(sorted(set(slots.values())))
    options={}
    all_cells={}
    for minimum in (1,2):
        baseline=(after>=minimum)&(other>=minimum)
        summary,current=describe(baseline)
        models={}
        for add2018,add2019 in ((1,0),(0,1),(1,1)):
            label=f"{add2018}+{add2019}"
            possible=(after+add2018>=minimum)&(other+add2019>=minimum)
            bound,reachable=describe(possible)
            assert current<=reachable
            models[label]=dict(**bound, addedShassaPixels=len(reachable-current),
                               crosses250=bound["shassaPixels"]>=250)
            if minimum!=1:
                continue
            reusable=support & baseline
            new_possible=support & possible & ~baseline
            opportunities={}
            candidate_rows=np.flatnonzero((reusable.sum(axis=1)+new_possible.sum(axis=1))>=20)
            for cell in candidate_rows:
                key=slots.get(int(cell))
                if key is None or key in current:
                    continue
                need=20-int(reusable[cell].sum())
                indices=np.flatnonzero(new_possible[cell])
                assert len(indices)>=need>0
                center=sky[cell,12].icrs
                positions=sky[cell,indices].icrs
                point=dict(center=[float(center.ra.deg),float(center.dec.deg)],minAdditionalSamples=need,
                           candidateSamples=[[float(x),float(y)] for x,y in
                                             zip(positions.ra.deg,positions.dec.deg,strict=True)])
                opportunities.setdefault(key,[]).append(point)
            assert set(opportunities)==reachable-current
            all_cells[label]=[dict(shassaPixel=key,candidateCells=sorted(cells,
                    key=lambda cell:(cell["minAdditionalSamples"], -len(cell["candidateSamples"]),cell["center"])))
                for key,cells in sorted(opportunities.items())]
        options[str(minimum)]=dict(baseline=summary, modelUpperBounds=models)
    return dict(possible=options, coarsePixelsInOriginalGeometry=len(references),
                targetCoordinates=all_cells, modelAssumesPerfectCleanSamples=True,
                simulatedObservationNotMeasuredCoverage=True)


def main(root,work,assets,archive,candidate):
    raw=pinned(root,SOURCE).decode("utf-8-sig")
    previous=json.loads(pinned(root,REPORT))
    hook='        output["qualification"]=dict(usableStars=len(widths),psfEquivalentFwhmQuantilesArcsec=quantiles,'
    if raw.count(hook)!=1:
        raise ValueError("Parent interface changed")
    raw=raw.replace(hook,'        additional.update(opportunity(np,support,sky,slots,after,other,describe))\n'+hook)
    additional={}
    scope=dict(__name__="m20_epoch_bound",opportunity=opportunity,additional=additional)
    exec(compile(raw,str(root/SOURCE),"exec"),scope)
    fresh=scope["main"](root,work,assets,archive,candidate)
    if json.loads(json.dumps(fresh,allow_nan=False))!=previous or additional["possible"]["1"]["baseline"]["shassaPixels"]!=247:
        raise ValueError("Previous visit comparison not reproduced")
    return dict(schema="BKL046_M20_4ARCSEC_INTEREPOCH_OPTIMISTIC_BOUND_V1", pins=PINS,
                minimumShassaPixels=250,minSamplesPerCell=20,priorResultReproduced=True,
                result=additional,photometricComparisonRun=False,scientificClosures=0,nativeExecutions=0)


if __name__=="__main__":
    report=main(*(Path(arg) for arg in sys.argv[1:6]))
    with Path(sys.argv[6]).open("x", encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")