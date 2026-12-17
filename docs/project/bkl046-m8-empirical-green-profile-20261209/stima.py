"""Estimate a radial effective green response from M8-M20, then score held-out stars."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PIN="e6afe97b71db25b290eb04dd524c00959e43c3dde78279b75017b42d0d6f5c80"


def exact(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(driver,archive,output):
    plan=json.loads(exact(Path(__file__).with_name("protocollo.json"),PIN))
    source=exact(driver,plan["driverSha256"]).decode()
    env={"__name__":"archived_mosaics","capture":capture,"plan":plan}
    signal="    output={key:experiment(archive,manifest,[m[key] for m in maps]) for key in ids}"
    if source.count(signal)!=1:
        raise ValueError("Frozen archive loop differs")
    prepare=source.split(signal)[0]+"    result=capture(globals(),archive,manifest,maps,ids,plan)\n"
    old=sys.argv
    try:
        sys.argv=[str(driver),str(archive)]
        exec(compile(prepare,str(driver),"exec"),env)
    finally:
        sys.argv=old
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(env["result"],out,indent=2,sort_keys=True,allow_nan=False)
        out.write("\n")


def capture(ops,archive,manifest,maps,ids,plan):
    np=ops["np"]
    training=plan["training"]
    check=plan["independentCheck"]
    width=training["binWidth"]
    n=training["bins"]
    nodes=(np.arange(n)+.5)*width
    training_by_bin=[[] for _ in nodes]
    training_used=[]
    validation=[]
    excluded=[]

    for key in ids:
        parity=sha256(key.encode("utf-8")).digest()[0]%2
        for position,visit in enumerate(maps):
            row=visit[key]
            if parity!=row["half"]:
                continue
            data,valid=ops["read_stamp"](archive,row,manifest["files"],training["calibration"])
            x=ops["X"]-row["centerXY"][0]
            y=ops["Y"]-row["centerXY"][1]
            r=np.hypot(x,y)
            green=ops["CFA"]=="G"
            lo,hi=training["annulus"]
            annulus=(lo<=r)&(r<hi)&green
            norm=(r<=training["normalizeAperture"])&green
            masks=(annulus,norm)
            if any((mask&valid).sum()<training["minimumGreenCoverage"]*mask.sum() for mask in masks):
                excluded.append([key,position+1,"GREEN_SUPPORT"])
                continue
            grid=np.stack([np.ones_like(r),x,y],axis=-1)
            rim=annulus&valid
            pars,_,rank,_=np.linalg.lstsq(grid[rim],data[rim],rcond=None)
            if rank!=3:
                raise ValueError("Degenerate annulus")
            background=data-grid@pars
            if row["half"]==training["half"] and parity==training["starHashParity"]:
                normalizer=2*background[norm&valid].sum()
                if normalizer<=0:
                    excluded.append([key,position+1,"NONPOSITIVE_APERTURE"])
                    continue
                bins=np.floor(r/width).astype(int)
                for j,group in enumerate(training_by_bin):
                    group.extend((background[(bins==j)&green&valid]/normalizer).tolist())
                training_used.append([key,position+1])
            elif row["half"]==check["half"] and parity==check["starHashParity"]:
                validation.append((key,position+1,x,y,r,background,green&valid))

    counts=[len(values) for values in training_by_bin]
    if min(counts)<training["minPerBin"]:
        raise ValueError("Insufficient independent training samples in at least one annulus")
    raw=np.array([np.median(values) for values in training_by_bin])
    curve=np.maximum(0,raw)
    peak=curve[0]
    below=np.flatnonzero(curve<peak/2)
    if peak<=0 or not len(below) or not below[0]:
        raise ValueError("No half-height crossing")
    i=int(below[0])
    crossing=float(np.interp(peak/2,curve[i-1:i+1][::-1],nodes[i-1:i+1][::-1]))
    empirical=lambda r: np.interp(r,np.r_[0,nodes,n*width],np.r_[curve[0],curve,0])
    sigma=crossing/np.sqrt(2*np.log(2))
    beta=check["moffatBeta"]
    alpha=crossing/np.sqrt(2**(1/beta)-1)
    subpixel=ops["SUBPIXELS"]
    details=[]
    for key,frame,x,y,r,data,valid in validation:
        core=valid&(r<=check["coreFitRadius"])
        ring=valid&(r>check["coreFitRadius"])&(r<=check["validationOuterRadius"])
        if min(core.sum(),ring.sum())<check["minPerStampValidation"] or data[core].sum()<=0:
            excluded.append([key,frame,"VALIDATION_APERTURE"])
            continue
        r2=(x[...,None,None]+subpixel[:,None])**2+(y[...,None,None]+subpixel[None,:])**2
        models={"empirical":empirical(r),"gaussian":ops["source"](x,y,sigma),
                "moffat":((1+r2/alpha**2)**(-beta)).mean(axis=(-2,-1))}
        scores={}
        for name,value in models.items():
            amp=(data[core]@value[core])/(value[core]@value[core])
            error=data[ring]-amp*value[ring]
            scores[name]=float(100*np.sqrt(np.mean(error**2))/np.mean(data[core]))
        details.append(dict(star=key,frame=frame,ringRMSErrorPctCoreMean=scores))
    fitted_stars=sorted({key for key,frame in training_used})
    held_stars=sorted({row["star"] for row in details})
    training_frames=sorted({frame for key,frame in training_used})
    validation_frames=sorted({row["frame"] for row in details})
    if set(fitted_stars)&set(held_stars) or set(training_frames)&set(validation_frames) or not details:
        raise ValueError("Training and verification partitions overlap or are empty")
    summary={name:dict(median=float(np.median(scores)),p90=float(np.quantile(scores,.9)))
             for name in ("empirical","gaussian","moffat")
             for scores in [[row["ringRMSErrorPctCoreMean"][name] for row in details]]}
    return dict(schema="BKL046_EMPIRICAL_GREEN_RESPONSE_V1",protocolSha256=PIN,
                nativeExecutions=0,scientificClosures=0,annuli=list(nodes),
                outerZeroPx=n*width,unclippedMedians=raw.tolist(),nonnegativeResponse=curve.tolist(),
                binCounts=counts,halfHeightRadiusPx=crossing,matchedGaussianSigmaPx=float(sigma),
                trainedStars=fitted_stars,trainedFrames=training_frames,fitAssociations=len(training_used),
                validationStars=held_stars,validationFrames=validation_frames,
                exclusions=excluded,validation=details,summary=summary)


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
