"""Measure the archived relative WCS error on common held-out stellar centroids."""
from collections import Counter
from contextlib import ExitStack
import csv
import json
from pathlib import Path
from runpy import run_path
import sys

base=Path(__file__).resolve().parent
fpr=Path(r"O:\BKL046-UVIS-F814W-omega-FPR-v1")
source=Path(r"O:\BKL046-UVIS-F814W-replica-archivio-v1")
model=run_path(str(fpr/"qualifica-astrometria-fpr-v2.py"))
np,fits,WCS=(model[k] for k in ("np","fits","WCS"))
astro=model["astro"]
digest=model["digest"]
limit=768

def forward(points,coeff):
    return points+astro["design"](points)@coeff

def inverse(points,coeff):
    return (points-coeff[0])@np.linalg.inv(np.eye(2)+coeff[1:]/4096.0)

def summarise(data):
    distance=np.linalg.norm(data,axis=1)
    return dict(p50=float(np.quantile(distance,.5)),p90=float(np.quantile(distance,.9)),
                maximum=float(distance.max()),withinPoint75=int((distance<=.75).sum()))

def main():
    assert sys.argv[1:] in ([],["--verify"])
    verify=bool(sys.argv[1:])
    subset=fpr/"omega-gaia-fpr-subset.csv"
    fitpath=fpr/"riscontro-astrometria-fpr-v2.json"
    fit=json.loads(fitpath.read_bytes())
    assert fit["catalogueSha256"]==digest(subset) and fit["chipExposurePasses"]==8
    with subset.open(newline="",encoding="utf-8") as stream:
        identifiers=[r["source_id"] for r in csv.DictReader(stream)]
    values=model["catalogue"](subset)
    ra,dec,pmra,pmdec,ref,g,sra,sdec,spa,spd,params,periods=values.T
    cfg=json.loads((source/"riscontro-carica-omega-uvis-f814w.json").read_bytes())["effectiveProtocol"]
    quality=json.loads((fpr/"protocollo-v2.json").read_bytes())["quality"]
    source_analysis=Path(r"O:\BKL046-UVIS-F814W-omega-dq256-v2")
    sources=source_analysis/"inputs.json"
    frames=json.loads(sources.read_bytes())["frames"]
    serialized=base/"riscontro-serializzazione-wcs.json"
    products=json.loads(serialized.read_bytes())["files"]
    original_report=source_analysis/"riscontro-wcs-centroidi-indipendenti.json"
    previous=json.loads(original_report.read_bytes())["results"]
    with ExitStack() as stack:
        by_frame={}
        for name,row in frames.items():
            data=source/"flc"/row["file"]
            assert digest(data)==row["sha256"]
            fitone=fit["frames"][name]
            dt=fitone["epochTCB"]-ref
            hasmotion=np.isfinite(pmra)&np.isfinite(pmdec)&np.isfinite(dt)
            pmqual=hasmotion&(sra>0)&(sdec>0)&(spa>0)&(spd>0)
            pmqual &= np.hypot(sra+abs(dt)*spa,sdec+abs(dt)*spd)<=quality["maxPropagatedConservativePositionUncertaintyMas"]
            pmqual &= np.isin(params,quality["acceptedAstrometricParameterCodes"])&(periods>=quality["minimumVisibilityPeriods"])
            pmqual &= (g>=18.5)&(g<=21.5)
            ra_t=np.where(hasmotion,ra+dt*pmra/(3.6e6*np.cos(np.deg2rad(dec))),ra)
            dec_t=np.where(hasmotion,dec+dt*pmdec/3.6e6,dec)
            h=stack.enter_context(fits.open(data,memmap=False))
            corrected_file=base/"registered"/row["file"]
            assert digest(corrected_file)==products[name]["registeredSha256"]
            corrected=stack.enter_context(fits.open(corrected_file,memmap=False))
            chips={}
            for i in (1,2):
                sci,err,dq=(h[k,i] for k in ("SCI","ERR","DQ"))
                chip=str(sci.header["CCDCHIP"])
                w=WCS(sci.header,fobj=h)
                pos=np.column_stack(w.all_world2pix(ra_t,dec_t,0,quiet=True))
                coeff=np.array(fitone["chips"][chip]["coef"])
                finite=np.isfinite(pos).all(axis=1)
                withheld=np.zeros(len(pos),dtype=bool)
                withheld[finite]=np.floor(pos[finite]/cfg["tilePx"]).astype(int).sum(axis=1)%2==1
                x,y=pos.T
                inside=finite&(x>=32)&(x<sci.shape[1]-32)&(y>=32)&(y<sci.shape[0]-32)
                good=pmqual&withheld&inside
                chips[chip]=dict(wcs=w,p=pos,serialized=WCS(corrected["SCI",i].header,fobj=corrected),coeff=coeff,criteria=good,grid=model["grid"](pos,cfg["minimumNeighborSeparationPx"]),
                    frames=(sci,err,dq))
            by_frame[name]=chips
        first,second=by_frame.values()
        results={}
        for chip in sorted(first):
            a,b=first[chip],second[chip]
            ids=np.flatnonzero(a["criteria"]&b["criteria"])
            radius=cfg["minimumNeighborSeparationPx"]
            ids=np.array([i for i in ids if all(model["isolated"](k["grid"],*k["p"][i],radius) for k in (a,b))])
            picks=ids[np.linspace(0,len(ids)-1,min(limit,len(ids)),dtype=int)]
            counters=Counter()
            matches=[]
            for i in picks:
                predicted=[forward(k["p"][i:i+1],k["coeff"])[0] for k in (a,b)]
                measured=[astro["centroid"](*k["frames"],pos,cfg) for k,pos in zip((a,b),predicted,strict=True)]
                if any(p is None for p in measured):
                    counters["centreUnavailable"]+=1
                elif any(np.linalg.norm(p-q)>1 for p,q in zip(measured,predicted,strict=True)):
                    counters["outsideOnePixelAssociation"]+=1
                else:
                    matches.append((i,*measured))
            assert len(matches)>100
            x=np.array([r[1] for r in matches])
            y=np.array([r[2] for r in matches])
            arch=b["wcs"].all_world2pix(a["wcs"].all_pix2world(x,0),0,quiet=True)
            qualified=forward(b["wcs"].all_world2pix(a["wcs"].all_pix2world(inverse(x,a["coeff"]),0),0,quiet=True),b["coeff"])
            assert np.isfinite(arch).all() and np.isfinite(qualified).all()
            serialized_y=b["serialized"].all_world2pix(a["serialized"].all_pix2world(x,0),0,quiet=True)
            estimate=summarise(serialized_y-y)
            assert estimate["p90"]<=.75 and np.max(np.linalg.norm(serialized_y-qualified,axis=1))<=.02
            assert [identifiers[i] for i,*_ in matches]==previous[chip]["sourceIds"]
            assert summarise(qualified-y)==previous[chip]["correctedFprWcs"]
            results[chip]=dict(serializedRelativeWcs=estimate,eligible=len(ids),attempted=len(picks),matched=len(matches),rejected=counters,
                archivedWcs=summarise(arch-y),correctedFprWcs=summarise(qualified-y),
                sourceIds=[identifiers[i] for i,*_ in matches])
    report=dict(selectionUsesMasks=False,heldOutOnBothFrames=True,maxOnePixelAssociation=True,
                fitSha256=digest(fitpath),inputsSha256=digest(sources),results=results,
                serializationSha256=digest(serialized),controlCentroidsSha256=digest(original_report),
                scientificClosures=0,nativePixInsight=False)
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-wcs-serializzate-centroidi.json"
    if verify:
        assert out.read_bytes()==raw
    else:
        with out.open("xb") as f:f.write(raw)
    print(json.dumps({chip:{k:v for k,v in row.items() if k!="sourceIds"} for chip,row in results.items()}))

if __name__=="__main__":
    main()

