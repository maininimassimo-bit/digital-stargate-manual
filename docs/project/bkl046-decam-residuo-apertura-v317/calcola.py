from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-raw-instcal-residui-v316")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def rawjson(report):
    return (json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

plan=json.loads(pinned(ROOT/"protocollo.json","60eac64ce1056ca1a2321b36362429c506d0eadd35540dc4d3dedea44c4a8523"))
baseline=pinned(PRIOR/"riscontro.json",plan["resultSha256"])
source=PRIOR/"calcola.py"
code=pinned(source,plan["runnerSha256"]).decode()
body,marker,_=code.partition("\nwith (ROOT / sys.argv")
require(marker,"Pinned output boundary missing")
points={}

def decompose(visit,sid,actual,predicted,xy,old,new,aperture,np):
    half=aperture["half"]
    x,y=np.rint(xy).astype(int)
    sy=slice(y-half,y+half+1)
    sx=slice(x-half,x+half+1)
    dx=aperture["xx"]+x-xy[0]
    dy=aperture["yy"]+y-xy[1]
    sub=aperture["off"]
    distance=(dx[:,:,None,None]+sub[None,None,:,None])**2+(dy[:,:,None,None]+sub[None,None,None,:])**2
    w3=np.mean(distance<9,axis=(2,3))
    w5=np.mean(distance<25,axis=(2,3))
    good=w5>0
    if not (w3<=w5).all():
        raise ValueError("Aperture weights are not nested")
    delta=(predicted[sy,sx]-actual[sy,sx])[good]
    require(np.isfinite(delta).all(),"Nonfinite residual")
    flux=old["largeFluxDetectorUnits"]
    core=float(np.sum(delta*w3[good]))/flux
    outer=float(np.sum(delta*(w5-w3)[good]))/flux
    bg=-float(np.sum(w5))*float(new["localBackground"][0]-old["localBackground"][0])/flux
    total=(new["largeFluxDetectorUnits"]-flux)/flux
    require(math.isclose(core+outer+bg,total,abs_tol=1e-10,rel_tol=0.0),"Aperture accounting does not close")
    image=core+outer
    points.setdefault(visit,{})[sid]={"core":core,"outer":outer,"image":image,"background":bg,"total":total,
                 "cancel":image*bg<0,"strongerTerm":"image" if abs(image)>abs(bg) else "background"}

anchor='        rows[sid]={"status":"OK","prediction":model,"observed":observed,"fractionalResidual":model/observed-1,'
require(body.count(anchor)==1,"Instrumented source boundary differs")
body=body.replace(anchor,'        decompose(visit,sid,actual,predicted,xy,archival[0],forecast[0],ctx["aperture"],np)\n'+anchor)
state={"__file__":str(source),"__name__":"pinned_replay","decompose":decompose}
exec(compile(body,str(source),"exec"),state)
require(rawjson(state["report"])==baseline,"Full v316 replay differs")
rows=[r for group in points.values() for r in group.values()]
require(len(rows)==12,"Aperture count differs")
terms={}
for name in ("core","outer","image","background","total"):
    values=[abs(row[name]) for row in rows]
    terms[name]={"medianAbsoluteFraction":statistics.median(values),"maxAbsoluteFraction":max(values)}
report={"schema":plan["schema"], "baselineExact":True,"measurements":points,"terms":terms,
        "imageDominant":sum(row["strongerTerm"]=="image" for row in rows),
        "backgroundDominant":sum(row["strongerTerm"]=="background" for row in rows),
        "cancellingSigns":sum(row["cancel"] for row in rows),"scientificClosures":0}
with (ROOT / sys.argv[1]).open("xb") as out:
    out.write(rawjson(report))
