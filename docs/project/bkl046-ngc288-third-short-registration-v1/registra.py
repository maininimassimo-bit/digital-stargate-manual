from hashlib import file_digest
from pathlib import Path
import json
import runpy
import warnings

base=Path(__file__).resolve().parent
old=runpy.run_path(str(base/"verifica.py"))
np=old["np"]
fits=old["fits"]
WCS=old["WCS"]
Time=old["Time"]
limit=512
binning=2
max_sources=2000
root="j9l929dwq"


def peak_map(sci,dq):
    values=sci.data
    quality=dq.data
    good=(quality==0)|(quality==64)
    core=values[1:-1,1:-1]
    finite=core[np.isfinite(core)]
    sky=float(np.median(finite))
    sigma=1.4826*float(np.median(np.abs(finite-sky)))
    selected=np.isfinite(core)&(core>sky+5*sigma)&good[1:-1,1:-1]
    for y in (-1,0,1):
        for x in (-1,0,1):
            if x or y:
                neighbor=values[1+y:values.shape[0]-1+y,1+x:values.shape[1]-1+x]
                selected&=(core>neighbor)&good[1+y:values.shape[0]-1+y,1+x:values.shape[1]-1+x]
    y,x=np.nonzero(selected)
    if len(x)>max_sources:
        top=np.argsort(core[y,x],kind="stable")[-max_sources:]
        x,y=x[top],y[top]
    return np.column_stack((x+1,y+1))


def raster(points, shape):
    rows,cols=shape
    raster=np.zeros((rows//binning,cols//binning),dtype=np.float32)
    ix,iy=(np.floor(points/binning).astype(int)).T
    keep=(0<=ix)&(ix<raster.shape[1])&(0<=iy)&(iy<raster.shape[0])
    raster[iy[keep],ix[keep]]=1
    return raster


def coarse_shift(projected, image_peaks, shape):
    a=raster(projected,shape)
    b=raster(image_peaks,shape)
    corr=np.fft.irfft2(np.fft.rfft2(b)*np.conj(np.fft.rfft2(a)),s=a.shape,axes=(0,1))
    lo=limit//binning
    axis=np.arange(-lo,lo+1)
    neighborhood=corr[np.ix_(axis%corr.shape[0],axis%corr.shape[1])]
    iy,ix=np.unravel_index(np.argmax(neighborhood),neighborhood.shape)
    dy,dx=int(axis[iy]*binning),int(axis[ix]*binning)
    tested=(axis[None,:]-axis[ix])**2+(axis[:,None]-axis[iy])**2>4**2
    second=float(np.max(neighborhood[tested]))
    votes=int(round(float(neighborhood[iy,ix])))
    report=dict(shiftXY=[dx,dy],votes=votes,secondVotes=int(round(second)),
                boundary=abs(dx)==limit or abs(dy)==limit)
    return np.array([dx,dy]),report


class AstrometricQuality:
    def __init__(self, hdu):
        self.data=np.asarray(hdu.data,dtype=np.uint16)&np.uint16(0xefff)
        self.section=self.data


def correction_model(points, degree):
    x,y=(np.asarray(points)/4096).T
    first=np.column_stack((np.ones(len(x)),x,y))
    if degree==1:
        return first
    return np.column_stack((first,x*x,x*y,y*y))


def estimate_adjustment(ref, measured, training, degree, minimum):
    design=correction_model(ref,degree)
    fit=training.copy()
    for _ in range(4):
        coeff,_,rank,_=np.linalg.lstsq(design[fit],(measured-ref)[fit],rcond=None)
        if rank!=design.shape[1]:
            raise ValueError("Degenerate distortion correction")
        lengths=np.linalg.norm(measured-ref-design@coeff,axis=1)
        updated=training&(lengths<=max(.5,4*np.median(lengths[fit])))
        if updated.sum()<minimum or np.array_equal(updated,fit):
            break
        fit=updated
    return coeff,lengths,int(fit.sum())


def register(s, e, q, pos, ids, g, quality, targets, astro, cfg):
    sci_peaks=peak_map(s,q)
    x,y=pos.T
    good=np.isfinite(pos).all(axis=1)
    interior=good&(x>=8)&(x<s.shape[1]-8)&(y>=8)&(y<s.shape[0]-8)
    gmin,gmax=cfg["anchorGmag"]
    anchors=interior&(g>=gmin)&(g<=gmax)&(quality<=cfg["maximumRuWe"])
    anchors&=np.array([str(k) not in targets for k in ids])
    train=np.array([(int(k)//4096)%2==0 for k in ids],dtype=bool)
    shift,rough=coarse_shift(pos[anchors&train],sci_peaks,s.shape)
    report=dict(coarse=rough,cleanImagePeaks=len(sci_peaks),trainingCatalogue=int((anchors&train).sum()))
    if rough["boundary"] or rough["votes"]<16 or rough["votes"]-rough["secondVotes"]<5:
        return None, dict(report,status="COARSE_SHIFT_UNRESOLVED")
    adjusted=pos+shift
    complete=adjusted[good]
    pairs=[]
    for i in np.flatnonzero(anchors):
        guess=adjusted[i]
        if np.count_nonzero(np.sum((complete-guess)**2,axis=1)<cfg["minimumNeighborSeparationPx"]**2)!=1:
            continue
        measured=astro["centroid"](s,e,q,guess,cfg)
        if measured is not None:
            pairs.append((i,measured))
    if not pairs:
        return None,dict(report,status="NO_REFINED_ANCHORS")
    indices=np.array([x[0] for x in pairs])
    measured=np.array([x[1] for x in pairs])
    fit_train=train[indices]
    holdout=~fit_train
    report.update(train=int(fit_train.sum()),holdout=int(holdout.sum()))
    if fit_train.sum()<cfg["minTraining"] or holdout.sum()<cfg["minHoldout"]:
        return None,dict(report,status="INSUFFICIENT_REFINED_ANCHORS")
    ref=adjusted[indices]
    internal=np.array([(int(ids[i])//8192)%3==0 for i in indices],dtype=bool)&fit_train
    model_train=fit_train&~internal
    if internal.sum()<16 or model_train.sum()<cfg["minTraining"]:
        return None,dict(report,status="INSUFFICIENT_MODEL_SELECTION_ANCHORS")
    validation={}
    for degree in (1,2):
        _,residual,_=estimate_adjustment(ref,measured,model_train,degree,cfg["minTraining"])
        validation[degree]=float(np.quantile(residual[internal],.9))
    degree=min(validation,key=lambda d:(validation[d],d))
    coeff,lengths,fitted=estimate_adjustment(ref,measured,fit_train,degree,cfg["minTraining"])
    p90=float(np.quantile(lengths[holdout],.9))
    passed=p90<=cfg["maximumHoldoutP90Px"]
    report.update(status="PASS" if passed else "HOLDOUT_OUTSIDE_THRESHOLD",
                  trainFit=fitted,holdoutP90Px=p90,coefficients=coeff.tolist(),degree=degree,
                  modelSelectionP90Px=validation,internalValidation=int(internal.sum()))
    return (adjusted+correction_model(adjusted,degree)@coeff if passed else None),report


def main():
    warnings.filterwarnings("ignore",category=old["FITSFixedWarning"])
    wanted=next(v for v in json.loads((base/"manifest-full.json").read_bytes()) if v["root"]==root)
    path=base/wanted["file"]
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=wanted["sha256"]:
            raise ValueError("Input changed")
    tests={x["gaiaDR3"] for x in json.loads(old["verified"]("posizioni.json"))}
    cfg=json.loads(old["verified"]("astrometria.json"))
    detail=json.loads(old["verified"]("criteri.json"))
    scope=dict(ET=old["ET"],votable=old["votable"],np=np,math=old["math"],io=old["io"])
    astro=old["functions"]("astrometria.py",{"gaia_sky","design","centroid","fit_anchors"},scope)
    metrics=old["functions"]("selezione.py",{"short_metrics"},dict(np=np,math=old["math"]))
    chips=[]
    trials={oid:[] for oid in tests}
    with fits.open(path,memmap=False) as h:
        ep=float(Time(h[0].header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,ids,g,quality=astro["gaia_sky"](old["verified"]("gaia.xml"),ep,cfg)
        if h[0].header["ROOTNAME"]!=root or h[0].header["EXPTIME"]!=10:
            raise ValueError("Unexpected exposure")
        for s in (x for x in h if x.name=="SCI"):
            chip=s.header["CCDCHIP"]
            w=WCS(s.header,h).celestial
            pos=np.array(w.all_world2pix(ra,dec,0,quiet=True)).T
            e,q=h["ERR",s.ver],h["DQ",s.ver]
            strict,strict_status=register(s,e,q,pos,ids,g,quality,tests,astro,cfg)
            if strict is None:
                final,status=register(s,e,AstrometricQuality(q),pos,ids,g,quality,tests,astro,cfg)
            else:
                final,status=strict,strict_status
            chips.append(dict(chip=chip,registration=status,strictRegistration=strict_status,
                              astrometricOnlyRelaxation=strict is None))
            if final is not None:
                for idx,key in enumerate(map(str,ids)):
                    if key in tests:
                        x,y=final[idx]
                        if 0<=x<s.shape[1] and 0<=y<s.shape[0]:
                            trials[key].append(dict(chip=chip,**metrics["short_metrics"](s,e,q,(x,y),detail)))
    ready=[key for key,t in trials.items() if len(t)==1 and t[0]["status"]=="READY_FOR_FLUX_COMPARISON"]
    print(json.dumps(dict(root=root,sourceSha256=wanted["sha256"],allowedShiftPerAxis=limit,
                          maximumHoldoutP90Px=cfg["maximumHoldoutP90Px"],photometryDQMaskUnchanged=True,chips=chips,
                          controls=trials,referencesReady=sorted(ready),photometryQualified=False),
                     indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
