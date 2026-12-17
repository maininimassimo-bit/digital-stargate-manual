"""Measure whether clean pixels in repeated NGC104 exposures complement each other."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys

base=Path(__file__).resolve().parent
parent=runpy.run_path(str(base/"verifica-flusso-tre-epoche.py"))
np,fits=parent["np"],parent["fits"]
local_radius=28
distance=np.hypot(*np.mgrid[-local_radius:local_radius+1,-local_radius:local_radius+1])
core=distance<=3
aperture=distance<=12
annuli=((16,22),(20,28))


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def validity(h,point):
    sci,err,dq=(h[k,point["extver"]] for k in ("SCI","ERR","DQ"))
    need(sci.header["CCDCHIP"]==point["chip"],point)
    x,y=np.rint(point["xy"]).astype(int)
    r=local_radius
    if not (r<=x<sci.shape[1]-r and r<=y<sci.shape[0]-r):
        return None
    window=np.s_[y-r:y+r+1,x-r:x+r+1]
    z,e,q=(np.asarray(plane.section[window]) for plane in (sci,err,dq))
    good=np.isin(q,[0,64])&np.isfinite(z)&np.isfinite(e)&(e>0)
    need(good.shape==distance.shape,point)
    return good


def summarize(valid):
    q=int(valid[aperture].sum())
    sky=[int((valid&(distance>=lo)&(distance<=hi)).sum()) for lo,hi in annuli]
    clean=bool(valid[core].all())
    ok=clean and q>=.97*int(aperture.sum()) and min(sky)>=100
    return dict(apertureValid=q,coreComplete=clean,sky=sky,passes=ok)


def main():
    roots,paths,points,pins=parent["load_sources"]()
    left="jdg302ctq"
    group25=("jfdp02vwq","jfdp02w3q")
    group26=("jfln06uxq","jfln06v3q")
    share=sorted(set.intersection(*(set(tab) for tab in points.values())),key=int)
    need(len(share)>0,"No shared catalogue targets")
    cases={
        "2018": (left,),
        "2025": group25,
        "2026": group26,
        "2018_2025": ((left,),group25),
        "2018_2026": ((left,),group26),
        "2025_2026": (group25,group26),
        "2018_2025_2026": ((left,),group25,group26),
    }
    details=[]
    edges=[]
    with ExitStack() as stack:
        input_hdus={}
        for root,path in paths.items():
            need(sha(path)==roots[root]["sha256"],path)
            input_hdus[root]=stack.enter_context(fits.open(path,memmap=False))
        for sid in share:
            masks={root:validity(h,points[root][sid]) for root,h in input_hdus.items()}
            if any(v is None for v in masks.values()):
                edges.append(sid)
                continue
            record={}
            for key in ("2018","2025","2026"):
                g=cases[key]
                merged=np.logical_or.reduce([masks[name] for name in g])
                baseline=np.logical_and.reduce([masks[name] for name in g])
                record[key]=dict(union=summarize(merged),allExposures=summarize(baseline))
            for key in ("2018_2025","2018_2026","2025_2026","2018_2025_2026"):
                groups=cases[key]
                feasible=np.logical_and.reduce([np.logical_or.reduce([masks[r] for r in epoch])
                                                for epoch in groups])
                strict=np.logical_and.reduce([masks[r] for epoch in groups for r in epoch])
                preserve=summarize(feasible)
                direct=summarize(strict)
                need(preserve["apertureValid"]>=direct["apertureValid"],sid)
                record[key]=dict(union=preserve,allExposures=direct)
            details.append(dict(gaiaDR3=sid,cases=record))
    need(details,"No usable footprint")
    summary={}
    for key in cases:
        table=[s["cases"][key] for s in details]
        summary[key]=dict(n=len(table),unionPass=sum(r["union"]["passes"] for r in table),
                          allExposurePass=sum(r["allExposures"]["passes"] for r in table),
                          maximumUnionPixels=max(r["union"]["apertureValid"] for r in table),
                          medianAdditionalPixels=float(np.median([
                              r["union"]["apertureValid"]-r["allExposures"]["apertureValid"] for r in table])))
    payload=dict(astrometryPins=pins,inputsSha256={r:roots[r]["sha256"] for r in roots},
                 catalogueMatches=len(share),edges=edges,apertureRadiusPx=12,aperturePixelCount=int(aperture.sum()),
                 fractionMinimum=.97,summary=summary,sources=details,
                 method="Union within a visit, intersection between visits, integer native-centred coordinates",
                 interpolatedPixels=0,fluxMeasured=False,scientificClosures=0)
    result=(json.dumps(payload,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    path=base/"riscontro-dither-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(path.read_bytes()==result,"Read-back differs")
    else:
        need(not sys.argv[1:],"Unknown argument")
        with path.open("xb") as stream:
            stream.write(result)
    print(json.dumps(summary))


if __name__=="__main__":
    main()
