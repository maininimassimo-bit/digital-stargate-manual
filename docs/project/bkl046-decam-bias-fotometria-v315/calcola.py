from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-fotometria-raw-v312")
BIAS=Path("O:/BKL046-DECam-S12-amplificatori-v314")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def rawjson(report):
    return (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

plan=json.loads(pinned(ROOT/"protocollo.json","f5d162783b31f41c0b8c4901f76856aebbaab6b3f55f89f6831cb11c9ded31d6"))
bias_receipt=json.loads(pinned(BIAS/"riscontro.json",plan["biasReceiptSha256"]))
require(bias_receipt["geometryQualified"],"Missing master geometry")
bx,by,flip_x,flip_y=bias_receipt["placementDxDyFlipXFlipY"]
require((bx,by,flip_x,flip_y)==(4,4,False,False),"Invalid bias placement")
baseline=pinned(PRIOR/"riscontro.json",plan["baselineSha256"])
source=PRIOR/"calcola.py"
code=pinned(source,plan["baselineRunnerSha256"]).decode()
definitions,marker,work=code.partition("\nmaster_path=")
require(marker,"Pinned work boundary is missing")
body,marker,_=work.partition("\nwith (ROOT / sys.argv")
require(marker,"Pinned output boundary is missing")
ctx={"__file__":str(source),"__name__":"pinned_replay"}
exec(compile(definitions,str(source),"exec"),ctx)
exec(compile("master_path="+body,str(source),"exec"),ctx)
require(rawjson(ctx["report"])==baseline,"Baseline replay differs")
np,fits=ctx["np"],ctx["fits"]
path=BIAS/"bias-S12.fits"
pinned(path,bias_receipt["master"]["sha256"])
with fits.open(path,memmap=False) as handle:
    master=handle["S12"].data.astype(float)
    require(handle["S12"].header["CCDNUM"]==23,"Bias CCD not S12")
require(np.isfinite(master).all(),"Nonfinite master bias")

def lap(a):
    return 4*a[1:-1,1:-1]-a[1:-1,:-2]-a[1:-1,2:]-a[:-2,1:-1]-a[2:,1:-1]

bh,bw=master.shape
m=lap(master)
scales={}
for label,info in bias_receipt["rawControls"].items():
    path=BIAS/(label+"-S12.fits")
    pinned(path,info["sha256"])
    with fits.open(path,memmap=False) as raw:
        h=raw["S12"]
        active,_=ctx["reduce_amplifiers"](h.data,h.header)
    aligned=active[by:by+bh,bx:bx+bw]
    require(aligned.shape==master.shape,"Zero range differs")
    r=lap(aligned)
    rows=[]
    for amp,(x0,x1) in (("B",(128,896)),("A",(1152,1920))):
        for band,(y0,y1) in enumerate(((256,1536),(2400,3680))):
            a=m[y0:y1,x0:x1].ravel()
            b=r[y0:y1,x0:x1].ravel()
            lo,hi=np.percentile(a,[1,99])
            use=np.isfinite(a)&np.isfinite(b)&(a>=lo)&(a<=hi)
            a,b=a[use],b[use]
            X,Y=a-a.mean(),b-b.mean()
            coef=float(np.sum(X*Y)/np.sum(X**2))
            r0=float(np.sqrt(np.mean(Y**2)))
            r1=float(np.sqrt(np.mean((Y-X)**2)))
            rows.append({"amp":amp,"band":band,"samples":len(a),"rawVsMasterSlope":coef,
                         "fitIntercept":float(b.mean()-coef*a.mean()),"baselineRms":r0,"unitSubtractedRms":r1,
                         "diagnosticWithinBounds":0.8<=coef<=1.2 and r1<r0})
    scales[label]=rows
qualified=all(v["diagnosticWithinBounds"] for group in scales.values() for v in group)
anchor="        active,sat=reduce_amplifiers(h.data,h.header)"
require(body.count(anchor)==1,"Raw calibration boundary differs")
variant=body.replace(anchor,anchor+"\n        active[by:by+bh,bx:bx+bw]-=master")
ctx.update(by=by,bx=bx,bh=bh,bw=bw,master=master)
exec(compile("master_path="+variant,str(source),"exec"),ctx)
ablation=ctx["report"]
ref=json.loads(baseline)
changes={}
for arm in ("overscanOnly","overscanAndMaster"):
    ratios=[abs(row[arm]/ref["measurements"][v][s][arm]-1) for v,rows in ablation["measurements"].items()
            for s,row in rows.items() if row["status"]=="OK"]
    changes[arm]={"count":len(ratios),"medianAbsoluteFraction":statistics.median(ratios) if ratios else None,
                  "maxAbsoluteFraction":max(ratios) if ratios else None}
result={"schema":plan["schema"],"baselineExact":True,"scaleDiagnosticQualified":qualified,"scaleChecks":scales,
        "unitBiasAblation":{"status":"UNIT_SCALE_CONSISTENT_IN_ZERO_CONTROLS" if qualified else "HYPOTHETICAL_UNIT_SCALE",
                           "rawBeforeFlatKey":"overscanOnly","rawAfterFlatKey":"overscanAndMaster",
                           "measurement":ablation,"changes":changes},
        "instcalModified":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("xb") as out:
    out.write(rawjson(result))
