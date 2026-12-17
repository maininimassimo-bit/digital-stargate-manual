"""Fit two fixed-library ePSFs on native detector pixels in the NGC104 blend case."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
dither=runpy.run_path(str(base/"verifica-flusso-dither.py"))
parent,phot=dither["parent"],dither["phot"]
np,fits=parent["np"],parent["fits"]
library=Path(r"O:\BKL046-GO14949-ePSF-STScI-v1")
functions=runpy.run_path(str(library/"compare_epsf.py"))
psf_digest="6f0438f15faa7d6abe3924cc3b43073d8e46047a27abe96fbce6d2553c70a1d4"
fit_radius=4
test_radius=6


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def basis(psf,x,y,center):
    dx,dy=x-center[0],y-center[1]
    within=(np.abs(dx)<12.25)&(np.abs(dy)<12.25)
    result=np.zeros(len(x))
    result[within]=functions["sample"](np,psf,dx[within],dy[within])
    return result


def fit(psfs,x,y,z,error,seeds,training):
    plane=np.stack([np.ones(len(x)),(x-seeds[0,0])/12,(y-seeds[0,1])/12],axis=1)
    w=1/error[training]
    obs=z[training]*w

    def evaluate(centers):
        shape=np.column_stack((basis(psfs[0],x,y,centers[0]),basis(psfs[1],x,y,centers[1]),plane))
        m=shape[training]*w[:,None]
        c,_,rank,_=np.linalg.lstsq(m,obs,rcond=None)
        need(rank==5,"Unidentified two-source fit")
        resid=(z-shape@c)/error
        if min(c[:2])<=0:
            return np.inf,c,resid
        return float(np.sum(resid[training]**2)),c,resid

    best=seeds.copy()
    cost,_,_=evaluate(best)
    for step in (.2,.05,.01):
        for index in (0,1,0,1):
            candidates=[]
            for dx in (-2,-1,0,1,2):
                for dy in (-2,-1,0,1,2):
                    center=best.copy()
                    center[index]+=[dx*step,dy*step]
                    if np.linalg.norm(center[index]-seeds[index])<=.85:
                        candidates.append((evaluate(center)[0],center))
            score,centers=min(candidates,key=lambda v:v[0])
            if score<cost:
                cost,best=score,centers
    cost,values,residual=evaluate(best)
    need(np.isfinite(cost),"No positive two-source fit")
    return best,values,residual


def extract(image,point,offset,cube,areas):
    ext,det=point["extver"],point["chip"]
    sci,err,dq=(image[k,ext] for k in ("SCI","ERR","DQ"))
    need(sci.header["BUNIT"].strip().upper()=="ELECTRONS" and sci.header["CCDCHIP"]==det,point)
    target=np.asarray(point["xy"])
    seeds=np.array([target,target+offset])
    lo=np.floor(seeds.min(axis=0)).astype(int)-7
    hi=np.ceil(seeds.max(axis=0)).astype(int)+8
    need(np.all(lo>=0) and np.all(hi<=[sci.shape[1],sci.shape[0]]),point)
    sl=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
    s,e,d=(np.asarray(obj.section[sl]) for obj in (sci,err,dq))
    y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
    p=areas[det][sl]
    ok=np.isin(d,[0,64])&np.isfinite(s)&np.isfinite(e)&(e>0)&np.isfinite(p)&(p>0)
    dist=np.minimum(*(np.hypot(x-u,y-v) for u,v in seeds))
    used=ok&(dist<=test_radius)
    x,y,z,e=x[used],y[used],s[used]*p[used],e[used]*p[used]
    train=dist[used]<=fit_radius
    need(train.sum()>=50 and (~train).sum()>=35,point)
    psfs=np.array([functions["psf_at"](np,cube,c,det) for c in seeds])
    best,values,residual=fit(psfs,x,y,z,e,seeds,train)
    return dict(detector=det,seedXY=seeds.tolist(),fittedXY=best.tolist(),
                amplitudesElectronsPerSecond=(values[:2]/40).tolist(),
                skyPerPixel=float(values[2]/40),trainingPixels=int(train.sum()),
                heldOutsideFitPixels=int((~train).sum()),
                trainingReducedChiSquare=float(np.sum(residual[train]**2)/(train.sum()-9)),
                holdoutRmsOverERR=float(np.sqrt(np.mean(residual[~train]**2))),
                fitOffsetsPx=np.linalg.norm(best-seeds,axis=1).tolist())


def main():
    exposure,paths,points,pins=parent["load_sources"]()
    source=base/"riscontro-vicino-ngc104.json"
    case=json.loads(source.read_bytes())
    obj=case["gaiaDR3Source"]
    p=library/"STDPSF_ACSWFC_F606W_SM4.fits"
    need(sha(p)==psf_digest,p)
    cube=fits.getdata(p)
    need(cube.shape==(90,101,101),cube.shape)
    pam=phot["pam_base"]
    checks=json.loads((pam/"protocollo.json").read_bytes())["files"]
    area={}
    for chip in (1,2):
        path=pam/f"wfc{chip}_newpam.fits"
        need(sha(path)==checks[path.name],path)
        area[chip]=fits.getdata(path)
    results={}
    with ExitStack() as stack:
        for root,row in case["exposures"].items():
            path=paths[root]
            need(sha(path)==exposure[root]["sha256"],path)
            h=stack.enter_context(fits.open(path,memmap=False))
            need(h[0].header["EXPTIME"]==40 and h[0].header["FILTER1"]=="F606W",root)
            results[root]=extract(h,points[root][obj],row["measuredOffsetPx"],cube,area)
    metrics={}
    for index,key in enumerate(("target","neighbour")):
        first=[r["amplitudesElectronsPerSecond"][index] for name,r in results.items() if name.startswith("jfdp")]
        second=[r["amplitudesElectronsPerSecond"][index] for name,r in results.items() if name.startswith("jfln")]
        values=[200*(b-a)/(a+b) for a in first for b in second]
        metrics[key]=dict(symmetricDifferencesPct=values,maxAbsolutePct=max(map(abs,values)))
    report=dict(modelSha256=psf_digest,closePairReportSha256=sha(source),sources=[
        obj,case["gaiaDR3CloseNeighbour"]],fits=results,measurements=metrics,
        fitRadius=fit_radius,validationAnnulusPx=[fit_radius,test_radius],
        epochIndependentModelQualification=False,saturationRecoveryQualified=False,scientificClosures=0)
    body=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    output=base/"riscontro-fit-due-stelle-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(output.read_bytes()==body,"Replay differs")
    else:
        need(not sys.argv[1:],"Unknown argument")
        with output.open("xb") as stream:
            stream.write(body)
    print(json.dumps(dict(metrics=metrics,quality={k:[v["trainingReducedChiSquare"],v["holdoutRmsOverERR"]]
                                                   for k,v in results.items()})))


if __name__=="__main__":
    main()
