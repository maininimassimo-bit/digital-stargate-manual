"""Hold astrometry fixed and diagnose insufficient aperture support in F502N."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace
import sys

base=Path(__file__).resolve().parent
m=run_path(str(base/"verifica-carica-f502n.py"))
np,fits=(m[k] for k in ("np","fits"))
prior=m["prior"]
aperture,core=(m[k] for k in ("aperture","core"))
flags=(1,2,4,8,16,32,128,256,512,1024,2048,4096,8192,16384,32768)


def measure(tables,points,ids,mag,pams,diagnose=False):
    trials=[]
    detailed=[]
    for i,r,maps in points:
        long=m["extract"](tables[r],maps[r],pams,False)
        state,owned=m["component"](long["dq"])
        if state=="NO_FULL_WELL_AT_CORE":
            continue
        row=dict(gaiaDR3=str(ids[i]),g=float(mag[i]),long=r,centerXY=long["centre"])
        if state:
            trials.append(dict(row,status=state))
            continue
        if any(maps[s] is None for s in m["shorts"]):
            trials.append(dict(row,status="NO_SHORT_FOOTPRINT"))
            continue
        controls=[m["extract"](tables[s],maps[s],pams,True) for s in m["shorts"]]
        if any(stamp is None for stamp in controls):
            trials.append(dict(row,status="SHORT_CENTRE_NOT_VERIFIED"))
            continue
        result=m["compare"](long,controls,owned)
        trials.append(dict(row,**result))
        if diagnose and result["status"]=="INSUFFICIENT_COMMON_SUPPORT":
            exposures=[long,*controls]
            good=[np.isin(stamp["dq"],[0,64])&stamp["numeric"] for stamp in exposures]
            good[0]|=owned&np.isin(long["dq"],[256,320])&long["numeric"]
            intersection=np.logical_and.reduce(good)
            assert int((intersection&aperture).sum())==result["included"]
            rejected=[]
            for stamp,eligible in zip(exposures,good,strict=True):
                reg=aperture&~eligible
                q=stamp["dq"][reg]
                counts={str(bit):int(np.count_nonzero(q&bit)) for bit in flags if np.any(q&bit)}
                rejected.append(dict(excluded=int(reg.sum()),flagCounts=counts,
                   excludedCore=int((reg&core).sum()),nonNumeric=int((reg&~stamp["numeric"]).sum())))
            detailed.append(dict(source=row["gaiaDR3"],long=r,included=result["included"],frames=rejected))
    return trials,detailed


def clear(tables,roots):
    altered=dict(tables)
    for root in roots:
        altered[root]={}
        for ext,row in tables[root].items():
            d=np.asarray(row["dq"].data,dtype=np.uint16)
            altered[root][ext]=dict(row,dq=SimpleNamespace(section=d&0xEFFF))
    return altered


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    src=base/"riscontro-carica-f502n.json"
    old=json.loads(src.read_bytes())
    protocol=prior/"protocollo-astrometria-ngc104.json"
    cfg=json.loads(protocol.read_bytes())
    assert m["sha"](protocol)==old["fitProtocolSha256"]
    ids,values=m["ast"]["catalogue"](m["ast"]["prior"]/"gaia-dr3.csv",cfg)
    mag=values[:,5]
    m["extract"].__globals__["CONFIG"]=cfg
    pams={}
    p=m["pam_base"]
    pins=json.loads((p/"protocollo.json").read_bytes())["files"]
    for chip in (1,2):
        path=p/f"wfc{chip}_newpam.fits"
        assert m["sha"](path)==pins[path.name]
        pams[chip]=fits.getdata(path)
    with ExitStack() as stack:
        tables={}
        for r in m["roots"]:
            path=base/"flc-f502n"/f"{r}_flc.fits"
            assert m["sha"](path)==old["pins"][r]
            h=stack.enter_context(fits.open(path,memmap=False))
            tables[r]=m["positions"](h,values,cfg)
            assert {str(row["chip"]):row["stats"] for row in tables[r].values()}==old["astrometry"][r]
        points=[]
        for i in np.flatnonzero((mag>=11)&(mag<=18)):
            maps={r:m["position"](tables[r],i,mag,mag[i]) for r in m["roots"]}
            points.extend((i,l,maps) for l in m["longs"] if maps[l] is not None)
        archived,details=measure(tables,points,ids,mag,pams,True)
        assert archived==old["sources"]
        brief,_=measure(clear(tables,m["shorts"]),points,ids,mag,pams)
        all_frames,_=measure(clear(tables,m["roots"]),points,ids,mag,pams)
    variants={"original":archived,"shortsOnly":brief,"allFrames":all_frames}
    outcomes={}
    for name,trials in variants.items():
        good=[r for r in trials if r.get("longAgreesWithinFivePct")]
        outcomes[name]=dict(statuses=Counter(r["status"] for r in trials),withinFivePct=len(good),
                            distinctSources=len({r["gaiaDR3"] for r in good}),records=trials)
    summary=[Counter() for _ in range(3)]
    for row in details:
        for i,frame in enumerate(row["frames"]):
            summary[i].update(frame["flagCounts"])
    report=dict(originalReportSha256=m["sha"](src),sameAstrometry=True,originalRecordsExactlyReproduced=True,
                hypotheticalOnly=True,shorts=list(m["shorts"]),rejectedApertureBitsByRole=summary,
                variants=outcomes,details=details,scientificClosures=0)
    data=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-sensibilita-dq-f502n.json"
    if verify:
        assert out.read_bytes()==data
    else:
        with out.open("xb") as f:f.write(data)
    print(json.dumps(dict(flags=summary,variants={k:{q:v for q,v in x.items() if q!="records"}
                                                 for k,x in outcomes.items()})))

if __name__=="__main__":
    main()
