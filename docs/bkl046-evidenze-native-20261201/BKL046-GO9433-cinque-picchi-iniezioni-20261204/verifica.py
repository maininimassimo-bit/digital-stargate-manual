"""Calibrate conditional recovery with empirical donor shapes excluded from the fit."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).parent
PRIOR=HERE.parent/"BKL046-GO9433-cinque-picchi-fotometria-20261204"
PINS={"verifica.py":"5d2c1c88b7e88ec4a4bc711743315ca247d612bf5afc20e2786beea11233e851",
      "riscontro.json":"e2e759a2fe6e9d0fb2ead3d7ba271d9601fa7614ae893f8bfa49eceb077a6eb5"}
RATIOS=(.003,.01,.02)
ANGLES=(60,120,180,240,300)
MASKS=(0,4,6)

def read(name):
    raw=(PRIOR/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Prior photometry changed: {name}")
    return raw

def calibrate(scope, report):
    np,fitted=scope["np"],scope["fitted"]
    spline_filter,map_coordinates=scope["spline_filter"],scope["map_coordinates"]
    PSF,core=scope["PSF"],scope["core"]
    full=json.loads(read("riscontro.json"))
    if scope["report_rows"]!=full["records"]:
        raise ValueError("Pinned forced photometry did not replicate")
    baselines={(row["source"],row["filter"]):row for row in full["records"]}
    rows=[]
    for band,(mag,windows) in scope["bands"].items():
        for star,w in windows.items():
            shape=[pair[0] for sid,item in windows.items() if sid!=star for pair in item["stars"].values()]
            psf=np.median(shape,axis=0)
            psf/=psf[core].sum()
            coeff=spline_filter(psf,order=3)
            donors=sorted(w["stars"],key=lambda i:(abs(mag[i]-20.),i))[:2]
            if len(donors)!=2:
                raise ValueError("Need two empirical donors excluded from PSF estimation")
            p0=w["target"][0]
            p1=w["target"][1:].mean(axis=0)
            dist_primary=np.linalg.norm(w["coords"]-p0,axis=1)
            primary=int(np.argmin(dist_primary))
            p0=w["coords"][primary]
            around=np.flatnonzero((mag<24)&(dist_primary<25)&(np.arange(len(mag))!=primary)
                                  &(np.linalg.norm(w["coords"]-p1,axis=1)>4))
            neighbours=list(w["coords"][around])
            for angle in ANGLES:
                r=math.radians(angle)
                u,v=p1-p0
                point=p0+np.array([u*math.cos(r)-v*math.sin(r),u*math.sin(r)+v*math.cos(r)])
                if min(np.linalg.norm(q-point) for q in [p1,*neighbours])<4:
                    continue
                x,y=np.rint(point).astype(int)
                yy,xx=np.mgrid[y-PSF:y+PSF+1,x-PSF:x+PSF+1]
                for donor in donors:
                    donor_coeff=spline_filter(w["stars"][donor][0],order=3)
                    shifted=map_coordinates(donor_coeff,np.array([yy-point[1]+PSF,xx-point[0]+PSF]),
                                            order=3,prefilter=False,mode="constant",cval=0)
                    for mask in MASKS:
                        for order in (1,2):
                            center=(p0+point)/2.
                            model=[p0,point,p1,*neighbours]
                            base=fitted(w,center,model,coeff,order,exclude_primary=mask)
                            # Anchor injection to the original target primary as measured
                            # without masking, then reuse the same input flux for every
                            # mask and background fit for this band and primary.
                            ref=baselines[(star,band)]["models"]["1"]["primaryFlux"]
                            changed=w["data"].copy()
                            changed[yy,xx]+=shifted*ref*RATIOS[1]
                            injected=fitted(w|{"data":changed},center,model,coeff,order,exclude_primary=mask)
                            base_secondary=base["amplitudes"][1]
                            response=(injected["amplitudes"][1]-base_secondary)/(ref*RATIOS[1])
                            # The fit is linear for fixed pixel support. Check the
                            # independently applied upper amplitude before extrapolation.
                            changed[yy,xx]+=shifted*ref*(RATIOS[2]-RATIOS[1])
                            upper=fitted(w|{"data":changed},center,model,coeff,order,exclude_primary=mask)
                            linear=(upper["amplitudes"][1]-base_secondary)/(ref*RATIOS[2])
                            if abs(linear-response)>1e-8:
                                raise ValueError("Fixed-support linearity control failed")
                            rows.append(dict(source=star,filter=band,donorCatalogueId=int(scope["catalogue"][donor,0]),
                                             rotationDegrees=angle,primaryCoreMask=mask,skyOrder=order,
                                             recoveredIncrementFraction=float(response),
                                             baseFraction=float(base_secondary/ref),
                                             absoluteRecoveredFractions={str(q):float(base_secondary/ref+response*q)
                                                                         for q in RATIOS}))
    summary=[]
    for band in sorted(scope["bands"]):
        for mask in MASKS:
            for order in (1,2):
                use=[row for row in rows if row["filter"]==band and row["primaryCoreMask"]==mask and row["skyOrder"]==order]
                response=np.array([row["recoveredIncrementFraction"] for row in use])
                offsets=np.abs([row["baseFraction"] for row in use])
                ratios={}
                for q in RATIOS:
                    value=np.array([row["absoluteRecoveredFractions"][str(q)] for row in use])/q
                    ratios[str(q)]=dict(withinHalfToOneAndHalf=int(np.count_nonzero((value>=.5)&(value<=1.5))),
                                       median=float(np.median(value)),p90AbsoluteRelativeError=float(np.quantile(np.abs(value-1),.9)))
                summary.append(dict(filter=band,coreMask=mask,skyOrder=order,cases=len(use),
                                    primaryWindows=len({row["source"] for row in use}),
                                    recoveredIncrementMedian=float(np.median(response)),
                                    recoveredIncrementP90AbsoluteRelativeError=float(np.quantile(np.abs(response-1),.9)),
                                    baselineP90AbsoluteRatio=float(np.quantile(offsets,.9)),ratios=ratios))
    data=dict(schema="BKL046_GO9433_EMPIRICAL_DONOR_INJECTION_V1",pins=PINS,summary=summary,rows=rows,
              offsetsAndDonorsReuseSamePrimary=True,modelFixesPrimaryAndDonorPosition=True,
              newShotNoiseSimulated=False, independentPhotometricUncertaintyQualified=False,
              falseSplitRateQualified=False,nativeExecutions=0,scientificClosures=0)
    encoded=json.dumps(data,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)
    print(json.dumps(summary))

def main():
    report=Path(sys.argv[1]).resolve()
    file=PRIOR/"verifica.py"
    source=read("verifica.py").decode("utf-8-sig")
    boundary='    data=dict(schema="BKL046_GO9433_FIVE_PEAK_FORCED_PHOTOMETRY_V1",pins=PINS,'
    if source.count(boundary)!=1:
        raise ValueError("Prior fitting state boundary changed")
    source=source.replace(boundary,"    calibrate(globals()|locals(), report)\n    return\n"+boundary)
    sys.argv=[str(file),str(report)]
    exec(compile(source,str(file),"exec"),{"__name__":"__main__","__file__":str(file),"calibrate":calibrate})

if __name__=="__main__":
    main()
