from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-fotometria-raw-v312")
BIAS=Path("O:/BKL046-DECam-S12-amplificatori-v314")
V315=Path("O:/BKL046-DECam-bias-fotometria-v315")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def rawjson(report):
    return (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

plan=json.loads(pinned(ROOT/"protocollo.json","c6d8f3c3de942dc187a0421248f4bf90ed45b9b5c928a9eddf5e2d789666c43b"))
baseline=json.loads(pinned(V315/"riscontro.json",plan["v315Sha256"]))["unitBiasAblation"]["measurement"]
bias=json.loads(pinned(BIAS/"riscontro.json","8aad7633bacaf377989c45ad3c5df09256fe63fcab9477d6654ce9b82091eae7"))
require(bias["geometryQualified"],"Missing master geometry")
bx,by,flip_x,flip_y=bias["placementDxDyFlipXFlipY"]
require((bx,by,flip_x,flip_y)==(4,4,False,False),"Invalid bias placement")
source=PRIOR/"calcola.py"
code=pinned(source,"1ce2d05b03a5cd8e8f7e8e4cf0d89d9e92caad5e04e6d3e7be4397122b8934b3").decode()
definitions,marker,work=code.partition("\nmaster_path=")
require(marker,"Pinned work boundary is missing")
body,marker,_=work.partition("\nwith (ROOT / sys.argv")
require(marker,"Pinned output boundary is missing")
ctx={"__file__":str(source),"__name__":"pinned_replay"}
exec(compile(definitions,str(source),"exec"),ctx)
np,fits=ctx["np"],ctx["fits"]
path=BIAS/"bias-S12.fits"
pinned(path,bias["master"]["sha256"])
with fits.open(path,memmap=False) as handle:
    master=handle["S12"].data.astype(float)
require(np.isfinite(master).all(),"Nonfinite master bias")
bh,bw=master.shape

def robust(x,y):
    mask=np.ones(len(x),dtype=bool)
    for k in range(4):
        require(mask.sum()>=500,"Insufficient training pixels")
        a,b=x[mask],y[mask]
        centered=a-a.mean()
        require(np.sum(centered**2)>0,"Constant predictor")
        slope=float(np.sum(centered*(b-b.mean()))/np.sum(centered**2))
        offset=float(b.mean()-slope*a.mean())
        residual=b-offset-slope*a
        med=np.median(residual)
        mad=1.4826*np.median(abs(residual-med))
        if k==3 or mad==0:
            return offset,slope,int(mask.sum()),float(mad)
        keep=abs(residual-med)<=4*mad
        if keep.all():
            return offset,slope,int(mask.sum()),float(mad)
        mask[mask]=keep

diagnostic={}
def inspect(visit,targets,corrected,common,dx,dy):
    with ctx["images"]["opened"](visit,"sci") as data:
        actual=data["S12"].data.astype(float)
    require(actual.shape==corrected.shape,"InstCal mapped shape differs")
    eligible=common&np.isfinite(actual)
    predicted=np.full_like(actual,np.nan)
    nx=corrected.shape[1]
    seam=1024-dx
    fitting={}
    for amp,(x0,x1,centres) in {"A":(seam,nx,(1280,1792)),"B":(0,seam,(256,768))}.items():
        xv,yv=[],[]
        for cx in centres:
            for cy in (512,1536,2560,3584):
                xc,yc=cx-dx,cy-dy
                sy,sx=slice(yc-32,yc+32),slice(xc-32,xc+32)
                require(x0<=sx.start<sx.stop<=x1,"Training tile crosses amplifier")
                yy,xx=np.mgrid[sy,sx]
                good=eligible[sy,sx].copy()
                for target in targets.values():
                    tx,ty=target["gaiaCenter"]
                    good&=(xx-tx)**2+(yy-ty)**2>=16**2
                xv.extend(corrected[sy,sx][good])
                yv.extend(actual[sy,sx][good])
        offset,slope,n,mad=robust(np.array(xv),np.array(yv))
        require(slope>0,"Negative reduction scale")
        predicted[:,x0:x1]=offset+slope*corrected[:,x0:x1]
        fitting[amp]={"usable":len(xv),"retained":n,"mad":mad,"offset":offset,"scale":slope}
    flags=(~eligible).astype(np.uint8)
    rows={}
    measure=ctx["aperture"]["measure"]
    for sid,pos in targets.items():
        xy=np.array(pos["gaiaCenter"])
        raws=measure(corrected,flags,xy)
        archival=measure(actual,flags,xy)
        forecast=measure(predicted,flags,xy)
        expected=baseline["measurements"][visit][sid]
        require(raws[0] is not None and archival[0] is not None and expected["status"]=="OK","Baseline flux unavailable")
        require(raws[0]["largeFluxDetectorUnits"]==expected["overscanAndMaster"] and
                archival[0]["largeFluxDetectorUnits"]==expected["instcal"],"Frozen baseline flux differs")
        if forecast[0] is None:
            rows[sid]={"status":"UNAVAILABLE","reason":forecast[1]}
            continue
        observed=archival[0]["largeFluxDetectorUnits"]
        model=forecast[0]["largeFluxDetectorUnits"]
        rows[sid]={"status":"OK","prediction":model,"observed":observed,"fractionalResidual":model/observed-1,
                   "crossesAmplifierBoundary":bool(abs(xy[0]-seam)<=ctx["aperture"]["half"])}
    diagnostic[visit]={"fits":fitting,"measurements":rows}

raw_anchor="        active,sat=reduce_amplifiers(h.data,h.header)"
fit_anchor="    flags=(~common).astype(np.uint8)"
require(body.count(raw_anchor)==body.count(fit_anchor)==1,"Calibration or diagnostics boundary differs")
body=body.replace(raw_anchor,raw_anchor+"\n        active[by:by+bh,bx:bx+bw]-=master")
body=body.replace(fit_anchor,fit_anchor+"\n    inspect(visit,targets,corrected,common,dx,dy)")
ctx.update(by=by,bx=bx,bh=bh,bw=bw,master=master,inspect=inspect)
exec(compile("master_path="+body,str(source),"exec"),ctx)
require(ctx["report"]==baseline,"Full v315 replay differs")
groups={visit:group["measurements"] for visit,group in diagnostic.items()}
complete=all(row["status"]=="OK" for group in groups.values() for row in group.values())
results={}
if complete:
    vs=sorted(groups)
    ids=sorted(groups[vs[0]])
    results={name:ctx["summarize_drift"](name,vs,ids,groups) for name in ("prediction","observed")}
errors=[abs(v["fractionalResidual"]) for rows in groups.values() for v in rows.values() if v["status"]=="OK"]
report={"schema":plan["schema"], "baselineExact":True,"diagnostics":diagnostic,"complete":complete,
        "error":{"count":len(errors),"medianAbsoluteFraction":statistics.median(errors) if errors else None,"maxAbsoluteFraction":max(errors,default=None)},
        "contrasts":results,"instcalModified":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("xb") as out:
    out.write(rawjson(report))
