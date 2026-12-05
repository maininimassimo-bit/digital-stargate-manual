from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).parent
ROOT=HERE.parent
OLD=ROOT/"BKL046-N11B-ACS-drizzle-flusso-apertura-fissa-20261204"
CHECK=ROOT/"BKL046-N11B-Drizzle-registro-e-flusso-20261204"
LOADER="e9f2a4b06da78db8f15bd2b676c86d439b4b895fb060353d9f2f52044b72ec9b"
DISCLOSURE="b3e83ee2f75becc6b87586f90d08a4907dd687ab3f565111da71a296f2f6d10f"
RUNTIME=Path("O:/BKL046-ACS-WFC-runtime-7.2.0")
ENGINE=Path("O:/BKL046-Orion-Drizzle-runtime-registrazione-2.2.0")
FILES=("j8dj01xgq_flc.fits","j8dj01xiq_flc.fits")
N=1024
SEED=20261204
RADIUS=.25
SCALE=.025
PIXFRAC=.7
PHASES=(0.,.5)


def need(ok,message):
    if not ok:
        raise ValueError(message)


def encode(row):
    return (json.dumps(row,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def pinned(path,wanted):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==wanted,"PIN:"+path.name)
    return raw


def once(text,old,new):
    need(text.count(old)==1,"LOADER_ANCHOR")
    return text.replace(old,new,1)


def stable(path,raw):
    if path.exists():
        need(raw==path.read_bytes(),"PLAN_DIFFERS")
    else:
        with path.open("xb") as file:
            file.write(raw)
    return sha256(raw).hexdigest()


def circle_weights(np,xy,offset):
    """Integrate the overlap of a disk with the pixels of a regular square grid."""
    half=SCALE/2
    x,y=np.moveaxis(xy-offset,-1,0)

    def integral(t):
        return .5*(t*np.sqrt(np.maximum(0,RADIUS**2-t*t))+
                   RADIUS**2*np.arcsin(t/RADIUS))

    def quadrant(a,b):
        x1=np.minimum(np.abs(a),RADIUS)
        y1=np.minimum(np.abs(b),RADIUS)
        cut=np.sqrt(np.maximum(0,RADIUS**2-y1*y1))
        flat=np.minimum(x1,cut)
        value=flat*y1+integral(x1)-integral(flat)
        return np.sign(a)*np.sign(b)*value

    area=(quadrant(x+half,y+half)-quadrant(x-half,y+half)-
          quadrant(x+half,y-half)+quadrant(x-half,y-half))
    need(np.min(area)>=-1e-14 and np.max(area)<=SCALE**2+1e-14,"APERTURE_PIXEL_AREA")
    area=np.clip(area,0,SCALE**2)
    area[area<1e-14]=0.
    np.testing.assert_allclose(float(area.sum()),np.pi*RADIUS**2,rtol=0,atol=2e-12)
    return area


def main():
    report=Path(sys.argv[1])
    comparison=json.loads(pinned(CHECK/"riscontro.json",DISCLOSURE))
    held={(r["file"],r["phase"]):r for r in comparison["rows"]
          if r["file"] in FILES and r["radius"]==RADIUS and r["scale"]==SCALE
          and r["pixfrac"]==PIXFRAC and r["phase"] in PHASES and r["variant"]=="measuredCentroid"}
    need(len(held)==4 and all(r["complete"] for r in held.values()),"PAIRED_SCOPE")
    plan={"referenceSha256":DISCLOSURE,"loaderSha256":LOADER,"files":FILES,"radiusArcsec":RADIUS,
          "scaleArcsec":SCALE,"pixfrac":PIXFRAC,"phases":PHASES,"samplesPerFile":N,"randomSeed":SEED,
          "simulation":"Gaussian independent ERR, same per-pixel draws in joint/center-only branches",
          "exactCircleRectangleOutputWeights":True,"annulusAndDqFixed":True,
          "quantiles":[.025,.5,.975],"independentCoverageClaimed":False}
    key=stable(HERE/"protocollo.json",encode(plan))
    program=pinned(OLD/"verifica.py",LOADER).decode()
    program=once(program,"    for row in cases:\n","    for row in cases:\n        if row['file'] not in FILES:\n            continue\n")
    program=once(program,'            stamp[name]=dict(meta=meta,',
                 '''            err=hd["ERR",scan["chip"]]
            sigma=np.asarray(err.section[index],dtype=np.float64)*err.header.get("BSCALE",1)+err.header.get("BZERO",0)
            if err.shape!=sci.shape or err.header["BUNIT"].strip().upper()!="ELECTRONS" or not np.all(np.isfinite(sigma[usable])&(sigma[usable]>0)):
                raise ValueError("FROZEN_ERR")
            stamp[name]=dict(meta=meta,sigma=np.where(usable,sigma,0),''')
    program=once(program,"    radii=(.10,.25,.35)\n","    radii=(.25,)\n")
    program=once(program,"    subdivisions=(24,48)\n","    subdivisions=(96,)\n")
    prefix,separator,_=program.partition("    rows=[]\n    for name,frame in sorted(stamp.items()):")
    need(separator,"MEASUREMENT_BOUNDARY")
    scope={"__name__":"fixed_n11b_stamps","__file__":str(OLD/"verifica.py"),"FILES":FILES}
    exec(compile(prefix+"    return np,stamp,geometry,integrate,coadd,output_x,output_y,nominal_area\n",
                 str(OLD/"verifica.py"),"exec"),scope)
    saved=sys.argv
    try:
        sys.argv=[saved[0],str(HERE),str(RUNTIME),str(ENGINE),str(ROOT)]
        np,stamps,geometry,integrate,coadd,ox,oy,nominal=scope["main"]()
    finally:
        sys.argv=saved
    rng=np.random.default_rng(SEED)
    by_file={}
    for name in FILES:
        frame=stamps[name]
        science=frame["science"].astype("float64")
        points=frame["sky"]
        valid=frame["weights"]>0
        x,y=np.moveaxis(points,-1,0)
        rad=np.hypot(x,y)
        pedestal=valid&(rad>=.30)&(rad<=.50)
        local=valid&(rad<=.1375)
        annulus=valid&(rad>=.45)&(rad<=.65)
        basis=np.stack([np.ones_like(x),x,y],axis=-1)
        dx,dy=np.gradient(points,axis=1),np.gradient(points,axis=0)
        detector_area=np.abs(dx[...,0]*dy[...,1]-dx[...,1]*dy[...,0])
        aperture=geometry(points,dx,dy)[RADIUS,96]

        def centroid(values):
            sky=np.median(values[pedestal])
            weights=np.where(local,np.maximum(values-sky,0),0)
            need(np.sum(weights)>0,"CENTROID_SUPPORT")
            return np.array([np.sum(weights*x),np.sum(weights*y)])/weights.sum()

        def dark(values):
            fit,_,rank,_=np.linalg.lstsq(basis[annulus],values[annulus],rcond=None)
            need(rank==3,"BACKGROUND_RANK")
            return np.where(valid,values-basis@fit,0).astype("float32")

        measured=centroid(science)
        np.testing.assert_allclose(measured,frame["center"],rtol=0,atol=1e-12)
        signal=dark(science)
        grid_xy={f:np.stack([(ox-f)*SCALE,(oy-f)*SCALE],axis=-1) for f in PHASES}
        circles={f:circle_weights(np,xy,np.zeros(2)) for f,xy in grid_xy.items()}

        def raster(net,offset,phase):
            return coadd([dict(frame,science=net,sky=points-offset)],SCALE,PIXFRAC,"gaia",phase)

        def measure(image,wht,area):
            used=area>0
            if not np.all((wht[used]>0)&np.isfinite(image[used])):
                return None
            return float(np.sum(image[used]*area[used])/nominal)

        def evaluate(net,center,phase,baseline=None):
            zero=np.zeros(2)
            image,weights=baseline if baseline is not None else raster(net,zero,phase)
            shifted,shifted_weights=raster(net,center,phase)
            fixed=measure(image,weights,circle_weights(np,grid_xy[phase],center))
            new=measure(shifted,shifted_weights,circles[phase])
            base=measure(image,weights,circles[phase])
            detector=integrate(net.astype("float64")/frame["exposure"],valid,detector_area,aperture)
            need(detector is not None and detector>0,"REFERENCE_APERTURE")
            if None in (fixed,new,base):
                return None
            return (100*(fixed-base)/detector,100*(new-base)/detector,100*(new-fixed)/detector)

        baselines={phase:raster(signal,np.zeros(2),phase) for phase in PHASES}
        original={phase:evaluate(signal,measured,phase,baselines[phase]) for phase in PHASES}
        for phase in PHASES:
            existing=held[name,phase]
            np.testing.assert_allclose(original[phase],[existing[k] for k in (
                "fixedGridChangePp","translationGridChangePp","gridPhaseInteractionPp")],rtol=0,atol=.06)
        samples={f:{"centerOnly":[],"jointCenterAndPixels":[],"pixelsOnly":[]} for f in PHASES}
        offsets=[]
        for _ in range(N):
            exposure=science+rng.normal(size=science.shape)*frame["sigma"]
            center=centroid(exposure)
            offsets.append(center)
            perturbed=dark(exposure)
            for phase in PHASES:
                samples[phase]["centerOnly"].append(evaluate(signal,center,phase,baselines[phase]))
                noisy_base=raster(perturbed,np.zeros(2),phase)
                samples[phase]["jointCenterAndPixels"].append(evaluate(perturbed,center,phase,noisy_base))
                samples[phase]["pixelsOnly"].append(evaluate(perturbed,measured,phase,noisy_base))
        metrics=("fixedGridChangePp","translationGridChangePp","phaseInteractionPp")

        def summarize(values):
            present=np.array([v for v in values if v is not None])
            need(present.size>0,"NO_SUPPORTED_DRAWS")
            return {"supported":len(present),"missing":N-len(present),
                    "quantiles":{metric:np.quantile(present[:,i],(.025,.5,.975)).tolist()
                                 for i,metric in enumerate(metrics)}}

        by_file[name]={"centerOffsetArcsec":measured.tolist(),
                       "centerCovarianceMas2":(np.cov(np.array(offsets).T,ddof=1)*1e6).tolist(),
                       "results":{str(f):{"baseline":dict(zip(metrics,original[f],strict=True)),
                                          "models":{k:summarize(v) for k,v in samples[f].items()}}
                                  for f in PHASES}}
    result={"schema":"BKL046_N11B_DRIZZLE_CENTROID_ERR_DIAGNOSTIC_V1","planSha256":key,
            "byFile":by_file,"nativeExecutions":0,"scientificClosures":0}
    print(stable(report,encode(result)))


if __name__=="__main__":
    main()