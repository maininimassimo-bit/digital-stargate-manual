"""Characterize measured held Gaia residuals without changing the fit."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

PIN="5d2b2e6e4b5f3184ea12cf9dc9b12599a7eac149cf6f6ce660b260e7c1851fe8"
BASE="BKL046-NGC288-Ancore-Gaia-Profondita-DQ-20261207"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(root, protocol):
    plan=json.loads(checked(protocol,PIN))
    code=checked(root/BASE/"wcs-archivio.py",plan["wcsCodeSha256"]).decode("ascii")
    original=json.loads(checked(root/BASE/"riscontro-wcs.json",plan["wcsReportSha256"]))
    before='            alternatives = {"unchangedWcs":'
    after='            if shift is not None:'
    cursor='    p90 = float(np.quantile(residuals, .9))'
    if any(code.count(token)!=1 for token in (before,after,cursor)):
        raise ValueError("Pinned astrometry interface differs")
    code=code.replace(before,"            set_chip(root, chip)\n"+before)
    code=code.replace(after,"            set_chip(None, None)\n"+after)
    code=code.replace(cursor,"    capture(held, predicted, measured, close, config, np)\n"+cursor)
    current=[None]
    vectors={}
    def set_chip(exposure,chip):
        current[0]=None if exposure is None else (exposure,chip)
    def capture(held,predicted,measured,matches,cfg,np):
        key=current[0]
        if key is None:
            return
        if key in vectors or not matches:
            raise ValueError("Unexpected holdout match roster")
        select, observed=zip(*matches,strict=True)
        index=np.asarray(select)
        xy=np.floor(held[index]/cfg["tilePx"]).astype(int)
        if np.any(xy.sum(axis=1)%2!=1):
            raise ValueError("Training tile entered the holdout")
        delta=measured[np.asarray(observed)]-predicted[index]
        vectors[key]=(xy,delta)
    scope=dict(__name__="frozen_astrometry",set_chip=set_chip,capture=capture)
    exec(compile(code,"frozen-archival-wcs", "exec"),scope)
    replayed=scope["main"](root)
    if json.loads(json.dumps(replayed))!=original or len(vectors)!=4:
        raise ValueError("Published astrometry did not reproduce")
    np=sys.modules["numpy"]

    summary=[]
    for row in original["shortFits"]:
        exposure,chip=row["root"],row["chip"]
        tile, delta=vectors[exposure,chip]
        ref=row["alternatives"]["unchangedWcs"]
        rad=np.linalg.norm(delta,axis=1)
        if len(rad)!=ref["matchedHoldout"] or abs(float(np.quantile(rad,.9))-ref["p90Px"])>1e-12:
            raise ValueError("Residual vectors differ from published radial quantiles")
        tile_results=[]
        for x,y in sorted(set(map(tuple,tile))):
            mask=(tile[:,0]==x)&(tile[:,1]==y)
            n=int(mask.sum())
            if n<plan["minAnchorsPerTileMedian"]:
                continue
            median=np.median(delta[mask],axis=0)
            tile_results.append(dict(tileXY=[int(x),int(y)],matches=n,medianResidualPx=median.tolist(),
                                     radialMedianVectorPx=float(np.linalg.norm(median))))
        sectors=plan["directions"]
        angle=np.mod(np.arctan2(delta[:,1],delta[:,0]),2*np.pi)
        labels=np.floor((angle+np.pi/sectors)/(2*np.pi/sectors)).astype(int)%sectors
        stresses=[]
        for sector in range(sectors):
            points=np.flatnonzero(labels==sector)
            if not len(points):
                raise ValueError("Empty directional stress sector")
            radius=float(np.quantile(rad[points],plan["directionalQuantile"]))
            representative=points[np.argmin(abs(rad[points]-radius))]
            stresses.append(dict(sector=sector,matches=len(points),radialP90Px=radius,
                                 observedRepresentativePx=delta[representative].tolist()))
        medians=[t["radialMedianVectorPx"] for t in tile_results]
        summary.append(dict(exposure=exposure,chip=chip,matchedAnchors=len(rad),candidateAnchors=ref["candidateHoldout"],
            radialPercentilesPx=np.quantile(rad,[.5,.9,.95]).tolist(),
            countsBeyondStressRadius={str(r):int(np.count_nonzero(rad>r)) for r in plan["stressRadiiPx"]},
            medianResidualVectorPx=np.median(delta,axis=0).tolist(),
            tileCounts=dict(Counter("sufficient" if sum(np.all(tile==other,axis=1))>=plan["minAnchorsPerTileMedian"]
                else "insufficient" for other in sorted(set(map(tuple,tile))))),
            regionalMedianRadiusP90Px=float(np.quantile(medians,.9)) if medians else None,
            tileMedians=tile_results,sectors=stresses))
    return dict(schema="BKL046_NGC288_GAIA_HOLDOUT_RESIDUAL_RESULT_V1",protocolSha256=PIN,
                publishedFitReproduced=True,heldAnchors=sum(row["matchedAnchors"] for row in summary),
                groupedByExposureChip=summary,scientificClosures=0,nativeExecutions=0)

if __name__=="__main__":
    root,protocol,out=map(Path,sys.argv[1:])
    report=main(root,protocol)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
