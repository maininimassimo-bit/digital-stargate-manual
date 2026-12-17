"""Screen ePSF wing extrapolation on known real saturations and independent short references."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
model=runpy.run_path(str(base/"verifica-fit-due-stelle.py"))
np,fits=model["np"],model["fits"]
input_base=Path(r"O:\BKL046-NGC104-recupero-carica-validazione-v1")
gaia_source="4689641598997168000"
windows=((2,7),(3,7),(4,8))
max_center_shift=1.0


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(h,xy,area):
    matches=[x for x in h if x.name=="SCI" and x.header["CCDCHIP"]==1]
    sci,=matches
    err,dq=(h[k,sci.ver] for k in ("ERR","DQ"))
    x,y=xy
    need(sci.header["BUNIT"].strip().upper()=="ELECTRONS",h[0].header["ROOTNAME"])
    cut=np.s_[y-10:y+11,x-10:x+11]
    v,e,q=(np.asarray(k.section[cut]) for k in (sci,err,dq))
    p=area[cut]
    yy,xx=np.mgrid[y-10:y+11,x-10:x+11]
    good=np.isin(q,[0,64])&np.isfinite(v)&np.isfinite(e)&(e>0)&np.isfinite(p)&(p>0)
    rr=np.hypot(xx-x,yy-y)
    valid=good&(rr<=10)
    return dict(x=xx[valid],y=yy[valid],z=(v*p)[valid],e=(e*p)[valid],limit=rr[valid],
                exptime=h[0].header["EXPTIME"],seed=np.array(xy,dtype=float),
                saturatedCorePixels=int(np.count_nonzero(((q&256)!=0)&(rr<=3))),
                flag4096Within10=int(np.count_nonzero(((q&4096)!=0)&(rr<=10))))


def estimate(stamp,cube,radii):
    xy=stamp["seed"]
    psf=model["functions"]["psf_at"](np,cube,xy,1)
    x,y,z,e=(stamp[n] for n in ("x","y","z","e"))
    inner,outer=radii
    train=(stamp["limit"]>=inner)&(stamp["limit"]<=outer)
    hold=(stamp["limit"]>8)&(stamp["limit"]<=10)
    need(train.sum()>=35 and hold.sum()>=30,(radii,int(train.sum()),int(hold.sum())))
    plane=np.column_stack((np.ones(len(x)),(x-xy[0])/10,(y-xy[1])/10))
    wt=1/e[train]
    observed=z[train]*wt

    def evaluate(center):
        col=model["basis"](psf,x,y,center)
        matrix=np.column_stack((col,plane))
        coef,_,rank,_=np.linalg.lstsq(matrix[train]*wt[:,None],observed,rcond=None)
        if rank!=4 or coef[0]<=0:
            return float("inf"),coef,None
        residual=(z-matrix@coef)/e
        return float(np.sum(residual[train]**2)),coef,residual

    best=xy.copy()
    for step in (.25,.05,.01):
        trial=[]
        for dx in (-2,-1,0,1,2):
            for dy in (-2,-1,0,1,2):
                point=best+np.array([dx,dy])*step
                if np.linalg.norm(point-xy)<=max_center_shift:
                    trial.append((evaluate(point)[0],point))
        _,best=min(trial,key=lambda row:row[0])
    cost,coef,residual=evaluate(best)
    need(np.isfinite(cost),"Fit not positive")
    return dict(amplitudePerSecond=float(coef[0]/stamp["exptime"]),
                fitReducedChiSquare=cost/int(train.sum()-6),
                holdoutRmsOverErr=float(np.sqrt(np.mean(residual[hold]**2))),
                positionShiftPx=(best-xy).tolist(),validFitPixels=int(train.sum()),
                validHoldoutPixels=int(hold.sum()))


def main():
    protocol=input_base/"protocollo.json"
    pins=json.loads(protocol.read_bytes())
    positions_path=input_base/"centri.json"
    centers=json.loads(positions_path.read_bytes())["centersXY"]
    need(sha(positions_path)==pins["pins"]["centri.json"],positions_path)
    pam=input_base/"wfc1_newpam.fits"
    need(sha(pam)==pins["pins"][pam.name],pam)
    area=fits.getdata(pam)
    p=base/"STDPBF_ACSWFC_F606W_SM4.fits"
    standard_path=model["library"]/"STDPSF_ACSWFC_F606W_SM4.fits"
    lib=json.loads((base/"custodia-modelli-focus.json").read_bytes())
    need(sha(p)==lib["sha256"] and sha(standard_path)==model["psf_digest"],p)
    full=fits.getdata(p)
    standard=fits.getdata(standard_path)
    models=[("standard",standard)]+[(f"plane{j}",v) for j,v in enumerate(full,1)]
    stamps={}
    names=[]
    inputs={}
    with ExitStack() as stack:
        for row in sorted(pins["inputs"],key=lambda r:r["slot"]):
            if row["mode"]!="flc":
                continue
            path=input_base/row["file"]
            need(sha(path)==row["sha256"],path)
            h=stack.enter_context(fits.open(path,memmap=False))
            need(h[0].header["EXPTIME"]==row["exptime"] and h[0].header["FILTER1"]=="F606W",path)
            key=h[0].header["ROOTNAME"].lower()
            stamps[key]=read(h,centers[row["slot"]],area)
            names.append(key)
            inputs[key]=row["sha256"]
    need(len(names)==4 and all(stamps[k]["saturatedCorePixels"]>0 for k in names[:2]) and
         all(stamps[k]["saturatedCorePixels"]==0 for k in names[2:]),names)
    measurements={}
    groups={}
    for win in windows:
        label=f"{win[0]}_{win[1]}"
        details={}
        for key,cube in models:
            values={root:estimate(stamps[root],cube,win) for root in names}
            shorts=[values[a]["amplitudePerSecond"] for a in names[2:]]
            shorts_mean=float(np.mean(shorts))
            deviations={root:100*(values[root]["amplitudePerSecond"]/shorts_mean-1)
                        for root in names[:2]}
            details[key]=dict(poses=values,longAgainstShortMeanPct=deviations)
        measurements[label]=details
        summary={}
        for root in names[:2]:
            scores=[(name, row["longAgainstShortMeanPct"][root]) for name,row in details.items()]
            summary[root]=dict(rangePct=[min(x[1] for x in scores),max(x[1] for x in scores)],
                              modelsWithinFivePct=sum(abs(x[1])<=5 for x in scores),
                              modelCount=len(scores),standardPct=scores[0][1])
        groups[label]=summary
    payload=dict(source=gaia_source,inputSha256=inputs,librarySha256=lib["sha256"],
        standardSha256=model["psf_digest"],fittedFlux=measurements,summary=groups,
        stampFlags={r:{k:int(stamps[r][k]) for k in ("saturatedCorePixels","flag4096Within10")}
                    for r in names},holdoutAnnulus=[8,10],noFocusPlaneSelectedAfterTest=True,
        saturationRecoveryQualified=False,scientificClosures=0)
    data=(json.dumps(payload,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    out=base/"riscontro-epsf-ali-sature-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(out.read_bytes()==data,"Replay differs")
    else:
        need(not sys.argv[1:],"Unknown argument")
        with out.open("xb") as stream:
            stream.write(data)
    print(json.dumps(groups))


if __name__=="__main__":
    main()
