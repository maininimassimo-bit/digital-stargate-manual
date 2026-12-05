from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys
import warnings

ROOT=Path(__file__).parent
PREVIOUS=Path("O:/BKL046-DECam-PSF-stelle-osservate-v319")
APERTURE=Path("O:/BKL046-DECam-aperture-pilota-v1")
GAIA=Path("O:/BKL046-DECam-Gaia-astrometria-v1")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def doc(path,pin):
    return json.loads(pinned(path,pin))

plan=doc(ROOT/"protocollo.json","c2227175f73664b70b385a6195f8a332ef6b564472727fdac30d748807c9b0af")
gaia=doc(GAIA/"riscontro.json",plan["gaiaSha256"])
ap=doc(APERTURE/"riscontro.json",plan["apertureSha256"])
grid=doc(Path("O:/BKL046-DECam-PSF-griglia-estesa-v320/protocollo.json"),plan["gridProtocolSha256"])
source=PREVIOUS/"calcola.py"
code,marker,_=pinned(source,plan["modelRunnerSha256"]).decode().partition("\nfields={}")
require(marker,"Pinned setup boundary missing")
subs={
    "phase=(-.75,-.375,0.,.375,.75)":"phase=tuple(expansion['centerOffsetsPixels'])",
    "widths=tuple(np.arange(1.,7.1,.5))":"widths=tuple(expansion['fwhmPixels'])",
    "abs(bx)==.75 or abs(by)==.75 or w in (1,7)":"bx in (phase[0],phase[-1]) or by in (phase[0],phase[-1]) or w in (widths[0],widths[-1])",
    "def template(dx,dy,params,order):":"quadrature={order:np.polynomial.legendre.leggauss(order) for order in (4,8)}\n\ndef template(dx,dy,params,order):",
    "node,weight=np.polynomial.legendre.leggauss(order)":"node,weight=quadrature[order]"
}
for old,new in subs.items():
    require(code.count(old)==1,"Pinned expansion boundary differs")
    code=code.replace(old,new)
scope={"__file__":str(source),"__name__":"pinned_psf","expansion":grid}
exec(compile(code,str(source),"exec"),scope)
np=scope["np"]
loader=APERTURE/"analizza.py"
load_code,marker,_=pinned(loader,"4d889f06b929f6007879f2ec9faec44dc97edc71d1009f3bc82a14769326836e").decode().partition("\ndef background")
require(marker,"Pinned image access boundary missing")
helpers={"__file__":str(loader),"__name__":"pinned_loader"}
exec(compile(load_code,str(loader),"exec"),helpers)
from astropy.wcs import FITSFixedWarning

def summarize(rows):
    good=[r["models"] for r in rows if r["status"]=="OK"]
    stats={}
    for metric in ("relativeSseFull","relativeSseOuter"):
        paired=[(r["gaussian"][metric],r["moffat"][metric]) for r in good if all(v[metric] is not None for v in r.values())]
        stats[metric]={"count":len(paired),"moffatWins":sum(b<a for a,b in paired),
                      "medianGaussian":statistics.median(a for a,b in paired) if paired else None,
                      "medianMoffat":statistics.median(b for a,b in paired) if paired else None}
    stats["boundaryByModel"]={n:sum(f["gridBoundary"] for r in good for f in r[n]["folds"]) for n in ("gaussian","moffat")}
    stats["status"]=dict(Counter(r["status"] for r in rows))
    return stats

field=sys.argv[1]
g,=[f for f in gaia["fields"] if f["field"]==field]
a,=[f for f in ap["fields"] if f["field"]==field]
stamps=[]
sources=[m for m in g["matches"] if m.get("strictSubset")]
require(len(sources)==g["strictSubset"],"Cohort differs")
positions=np.array([p["worldDeg"] for p in sources])
for row in a["visits"]:
    v,det=row["visit"],row["detector"]
    require(v in helpers["acq"]["pairedIdentityVerified"],"SCI/DQ identity not frozen")
    with ExitStack() as stack:
        sci,hdr,primary=helpers["read"](stack,v,det,"sci")
        dq,_,dq_primary=helpers["read"](stack,v,det,"dq")
        require(sci.shape==dq.shape and float(primary["EXPTIME"])==90.0 and str(primary["FILTER"]).startswith("r "), "Unexpected input")
        require(primary.get("EXPNUM")==dq_primary.get("EXPNUM"),"SCI/DQ exposure differs")
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always",category=FITSFixedWarning)
            xy=helpers["WCS"](hdr).celestial.all_world2pix(positions,0,quiet=True)
        for target,pos in zip(sources,xy,strict=True):
            annotation={"visit":v,"ccd":det,"sourceId":target["sourceId"],"wcsWarningCount":len(seen)}
            if not np.isfinite(pos).all():
                output={"status":"NONFINITE_POSITION"}
            elif any(key not in hdr for key in ("SATURATA","SATURATB")):
                output={"status":"SATURATION_THRESHOLD_UNAVAILABLE"}
            else:
                output=scope["stamp"](sci,dq,pos,min(hdr[k] for k in ("SATURATA","SATURATB")))
            stamps.append({**annotation,**output})
report={"schema":plan["schema"], "field":field,"targets":len(sources),"summary":summarize(stamps),
        "visits":{v["visit"]:summarize([s for s in stamps if s["visit"]==v["visit"]]) for v in a["visits"]},
        "rows":stamps,"scientificClosures":0}
with (ROOT / sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
