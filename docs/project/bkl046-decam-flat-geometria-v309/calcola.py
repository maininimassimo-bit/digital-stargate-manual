from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent
SCI=Path("U:/coordinatore-r4-bkl046/BKL046-DECam-controlli-indipendenti-FITS-v1")
FLATS=Path("O:/BKL046-DECam-flat-provenienza-v308")
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def doc(path,pin):
    return json.loads(pinned(path,pin))

plan=doc(ROOT/"protocollo.json","38217094780d01ba35a0417f4c9be41e044a12961eaa03bb62ec0745496444e9")
lineage=doc(FLATS/"riscontro.json",plan["flatAuditSha256"])
acq=doc(SCI/"acquisizione.json","95ac803ca984ea42d420e1dadf9475bc6199c393c9c20e026ef64e295cfbe9c9")
stable={}
geometry={}
for prefix in ("c4d_14","c4d_23"):
    selected=[(v,row) for v,row in acq["visits"].items() if v.startswith(prefix)]
    require(len(selected)==3,"Field visits differ")
    masks=[]
    for visit,row in selected:
        item=row["dq"]
        path=SCI/item["file"]
        pinned(path,item["sha256"])
        with fits.open(path,memmap=False) as hdus:
            h=hdus["S12"]
            require(h.header["CCDNUM"]==23 and hdus[0].header["EXPNUM"]==item["identity"]["EXPNUM"],"DQ detector differs")
            masks.append((h.data&1)!=0)
            geometry[visit]={
                "geometry":[*h.data.shape,h.header.get("DETSEC"),h.header.get("LTV1"),h.header.get("LTV2")],
                "digest":item["sha256"]
            }
    require(len({tuple(geometry[v]["geometry"]) for v,_ in selected})==1,"DQ geometry differs within field")
    stable[prefix]=np.logical_and.reduce(masks)

results={}
for key,f in lineage["flats"].items():
    path=FLATS/(key+"-S12.fits")
    pinned(path,f["subsetSha256"])
    with fits.open(path,memmap=False) as hdus:
        ext=hdus["S12"]
        require(ext.header["CCDNUM"]==23 and ext.header["DETSEC"]==f["detsec"],"Flat CCD differs")
        flat=ext.data.astype(float)
    masks=stable["c4d_14" if key=="m83" else "c4d_23"]
    fh,fw=flat.shape
    mh,mw=masks.shape
    require((mh-fh,mw-fw)==(6,6),"Unexpected footprint difference")
    core=flat[64:-64,64:-64]
    y,x=np.nonzero(np.isfinite(core)&(core<0.8*np.median(core)))
    x,y=x+64,y+64
    halves=(y//256)%2
    half_sizes=[int((halves==i).sum()) for i in (0,1)]
    candidates=[]
    for flip_x,flip_y,dx,dy in product((False,True),(False,True),range(7),range(7)):
        tx=(fw-1-x if flip_x else x)+dx
        ty=(fh-1-y if flip_y else y)+dy
        score=[int((masks[ty,tx]&(halves==i)).sum()) for i in (0,1)]
        candidates.append({"flipX":flip_x,"flipY":flip_y,"dx":dx,"dy":dy,"matchesByHalf":score})
    ranked=[sorted(candidates,key=lambda row:row["matchesByHalf"][i],reverse=True)[:2] for i in (0,1)]
    lead=[(rr[0]["matchesByHalf"][i]-rr[1]["matchesByHalf"][i])/half_sizes[i] if half_sizes[i] else 0
          for i,rr in enumerate(ranked)]
    rate=[rr[0]["matchesByHalf"][i]/half_sizes[i] if half_sizes[i] else 0 for i,rr in enumerate(ranked)]
    qualified=ranked[0][0]==ranked[1][0] and min(half_sizes)>=20 and min(lead)>=.25 and min(rate)>=.5
    results[key]={"landmarksByHalf":half_sizes,"testedMappings":len(candidates),"topTwoByHalf":ranked,
                  "hitFractionByHalf":rate,"marginByHalf":lead,
                  "status":"LANDMARK_MAPPING_SUPPORTED" if qualified else "AMBIGUOUS_OR_INSUFFICIENT_LANDMARKS",
                  "candidates":candidates}
report={"schema":plan["schema"], "dqGeometry":geometry,"flatResults":results,
        "flatApplied":False,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
