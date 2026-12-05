"""Test repeated aperture flux in two successfully observed NGC104 visits."""
from contextlib import ExitStack
from hashlib import file_digest
import json
from pathlib import Path
import sys
import runpy

base=Path(__file__).resolve().parent
astro=runpy.run_path(str(base/"concordanza-gaia.py"))
np,fits=astro["np"],astro["fits"]
pam_base=Path(r"O:\BKL046-NGC288-FLT-fotometria-v1")
files={
    "jdg302ctq":Path(r"O:\BKL046-GO14949-nuovo-puntamento-v1\jdg302ctq_flc.fits"),
    "jfdp02vwq":Path(r"O:\BKL046-NGC104-recupero-carica-validazione-v1\jfdp02vwq_flc.fits"),
    "jfdp02w3q":Path(r"O:\BKL046-NGC104-recupero-carica-validazione-v1\jfdp02w3q_flc.fits"),
}
radii=(3,6,9,12)
annuli=((16,22),(20,28))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(h, point, areas):
    sci,err,dq=tuple(h[k,point["extver"]] for k in ("SCI","ERR","DQ"))
    need(sci.header["CCDCHIP"]==point["chip"] and sci.header["BUNIT"].strip().upper()=="ELECTRONS",point)
    x,y=np.rint(point["xy"]).astype(int)
    radius=28
    if not (radius<=x<sci.shape[1]-radius and radius<=y<sci.shape[0]-radius):
        return None
    window=np.s_[y-radius:y+radius+1,x-radius:x+radius+1]
    science,error,flags=(np.asarray(a.section[window]) for a in (sci,err,dq))
    pam=areas[point["chip"]][window]
    need(pam.shape==science.shape and np.isfinite(pam).all() and (pam>0).all(),point)
    good=np.isin(flags,[0,64]) & np.isfinite(science) & np.isfinite(error) & (error>0)
    return science.astype(float)*pam/40,good


def measure(stamps, distance):
    valid=np.logical_and.reduce([good for _,good in stamps])
    output=[]
    for lo,hi in annuli:
        sky=valid & (distance>=lo) & (distance<=hi)
        for radius in radii:
            aperture=distance<=radius
            use=valid & aperture
            row=dict(radius=radius,annulus=[lo,hi],apertureSupport=float(use.sum()/aperture.sum()))
            if not valid[distance<=3].all() or row["apertureSupport"]<.97 or sky.sum()<100:
                output.append(dict(row,status="INSUFFICIENT_SUPPORT"))
                continue
            rates=[float((science[use]-np.median(science[sky])).sum()) for science,_ in stamps]
            if min(rates)<=0:
                output.append(dict(row,status="NONPOSITIVE_SIGNAL"))
                continue
            ref,first,second=rates
            comparison=[200*(b-a)/(a+b) for a,b in ((ref,first),(ref,second),(first,second))]
            output.append(dict(row,status="MEASURED",rates=rates,differencesPct=comparison))
    return output


def main():
    astrometry_path=base/"riscontro-astrometria-ngc104.json"
    astrometry=json.loads(astrometry_path.read_bytes())
    sources={x["roots"][1]:{row["gaiaDR3"]:row for row in x["matches"]}
             for x in astrometry["pairedHoldout"] if x["roots"][0]=="jdg302ctq"}
    short1,short2=list(files)[1:]
    first,second=sources[short1],sources[short2]
    rosters=first.keys()&second.keys()
    pams={str(k):pam_base/f"wfc{k}_newpam.fits" for k in (1,2)}
    pins=json.loads((pam_base/"protocollo.json").read_bytes())["files"]
    areas={}
    for chip,path in pams.items():
        need(sha(path)==pins[path.name],path)
        areas[int(chip)]=fits.getdata(path)
    dist=np.hypot(*np.mgrid[-28:29,-28:29])
    results=[]
    with ExitStack() as stack:
        opened=[]
        for key,path in files.items():
            need(sha(path)==astrometry["exposures"][key]["sha256"],path)
            opened.append(stack.enter_context(fits.open(path,memmap=False)))
        for sid in sorted(rosters,key=int):
            a,b=first[sid],second[sid]
            need(a["left"]==b["left"],sid)
            points=(a["left"],a["right"],b["right"])
            stamps=[read(h,point,areas) for h,point in zip(opened,points,strict=True)]
            if any(x is None for x in stamps):
                results.append(dict(id=sid,status="EDGE"))
            else:
                results.append(dict(id=sid,status="COMPARED",measures=measure(stamps,dist)))
    summary=[]
    for r in radii:
        measured=[[item for item in row.get("measures",[]) if item["radius"]==r and item["status"]=="MEASURED"]
                  for row in results]
        both=[x for x in measured if len(x)==2]
        n=len(both)
        summary.append(dict(radius=r,measuredBothAnnuli=n,
            withinFivePctBothAcrossEpochs=sum(all(max(abs(x["differencesPct"][0]),abs(x["differencesPct"][1]))<=5 for x in star) for star in both),
            withinFivePctBoth2025=sum(all(abs(x["differencesPct"][2])<=5 for x in star) for star in both),
            acrossEpochMedianAbsPct=float(np.median([abs(d) for star in both for x in star for d in x["differencesPct"][:2]])) if n else None))
    record=(json.dumps(dict(astrometrySha256=sha(astrometry_path),roots=list(files),summary=summary,
                            catalogueIntersection=len(rosters),sources=results,saturationRecoveryQualified=False,
                            scientificClosures=0),indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    target=base/"riscontro-flusso-ngc104.json"
    if sys.argv[1:]==["--verify"]:
        need(target.read_bytes()==record,"Replay differs")
    else:
        need(not sys.argv[1:],"Invalid arguments")
        with target.open("xb") as stream:
            stream.write(record)
    print(json.dumps(dict(catalogueIntersection=len(rosters),summary=summary)))


if __name__=="__main__":
    main()
