from hashlib import sha256
from io import BytesIO
import json,math,sys
from pathlib import Path
from statistics import median
from contextlib import ExitStack

PINS={
 "flatPosition":"960836f0a8db3902bccfce9ff167b1fb0ab406a886555c3c69816ac951afdb44",
 "noise":"182de4df0097ce682072072aa40be4b31c1a63c0e3e93026f870e5dbc0028104",
 "epoch":"5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e",
 "geometry":"cd890601b037508ce9eeca7d9bb78cbec39f7230235f1fcada1f28cf85122e54",
 "flt":"1cbb3a0e5a6770f00d7abdb7c130637a321afedb29b2d4423d6fcef21a6ae53d",
}
OBS=(
 ("visite-11907","9e6902c9f5ac8672f851bc64524272744205a1ef408286c8baee4a8c6bde8019"),
 ("replica-epoche","cd532c4f14609939a53c36ed4763ca28d684d745d408e5d627ef5f2a55bba090"),
 ("11907-censimento","229491f064feec06e5cef1cc01605fa89bbb3755839af082def9bc794d10eb5b"),
)

def sha(raw):
    return sha256(raw).hexdigest()

def pinned(p,expected):
    raw=p.read_bytes()
    if sha(raw)!=expected:
        raise ValueError(f"Input changed: {p}")
    return raw

def freeze(p,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if p.exists():
        if p.read_bytes()!=data:
            raise ValueError(f"Replay differs: {p}")
    else:
        with p.open("xb") as f:
            f.write(data)
    return sha(data)

def main():
    root,vol,dep,target=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np,astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differs")
    acq=json.loads(pinned(root/"acquisizione.json",PINS["flt"]))
    pos=json.loads(pinned(vol/"BKL046-WFC3-GRW70-posizione-flat-v1"/"riscontro.json",PINS["flatPosition"]))
    noise=json.loads(pinned(vol/"BKL046-WFC3-GRW70-incertezza-v1"/"riscontro.json",PINS["noise"]))
    epoch=json.loads(pinned(vol/"BKL046-WFC3-GRW70-correzione-epoca-v1"/"riscontro.json",PINS["epoch"]))
    geom=vol/"BKL046-WFC3-calibratori-indipendenti-v1"
    rule=json.loads(pinned(geom/"protocollo.json",PINS["geometry"]))
    pam={int(k):fits.getdata(BytesIO(pinned(geom/f"UVIS{k}wfc3_map.fits",fp))) for k,fp in rule["pam"].items()}
    spec=dict(schema="BKL046_WFC3_GRW70_FIXED_APERTURE_FLT_FLC_V1",axis="FILTER_COLOR/2",pins=PINS,cohorts=OBS,
              comparison="Same detector pixels, aperture center, area map, flat references, and inverse sensitivity. Require both apertures valid and common support in sky annulus.",
              restrictions="Product comparison, not an isolation of the CTE algorithm. CTE-specific calibration branches and darks can differ.")
    plan=freeze(root/"protocollo.json",spec)
    by_observation={}
    for label,fp in OBS:
        r=vol/f"BKL046-WFC3-GRW70-{label}-v1"
        for a in json.loads(pinned(r/"acquisizione.json",fp))["records"]:
            for e in a["entries"]:
                if e["file"] in by_observation: raise ValueError("Repeated source file")
                by_observation[e["file"]]=(r/"source"/e["file"],e["sha256"])
    by_detector={a["file"]:a for a in pos["exposures"]}
    recorded_flux={a["file"]:a["flux"] for a in noise["exposures"]}
    estimates={}
    for row in acq["products"]:
        flc=row["flc"]
        if row["status"]!=200:
            estimates[flc]=dict(state="FLT_UNAVAILABLE")
            continue
        exposure=by_detector[flc]
        chip=exposure["chip"]
        data=(pinned(*by_observation[flc]),pinned(root/"source"/row["flt"],row["sha256"]))
        with ExitStack() as st:
            images=[st.enter_context(fits.open(BytesIO(b),memmap=False)) for b in data]
            a,b=(h[0].header for h in images)
            fixed=("ROOTNAME","PROPOSID","TARGNAME","APERTURE","CCDAMP","FILTER","EXPSTART",
                   "EXPTIME","PFLTFILE","DFLTFILE","LFLTFILE","FLATCORR","FLUXCORR","CAL_VER")
            if any(a[k]!=b[k] for k in fixed) or a["PCTECORR"]!="COMPLETE" or b["PCTECORR"] not in ("PERFORM","OMIT","SKIPPED"):
                raise ValueError(f"Product branches differ outside the protocol: {flc}")
            layers=[]
            for h in images:
                sci,=[x for x in h if x.name=="SCI" and x.header["CCDCHIP"]==chip]
                err,dq=(h[k,sci.header["EXTVER"]] for k in ("ERR","DQ"))
                ph=sci.header
                shape=sci.shape
                x,y=(float(ph[k]) for k in ("LTV1","LTV2"))
                if max(x,y)>0 or not (x.is_integer() and y.is_integer()):
                    raise ValueError("Nonintegral or positive LTV")
                xs,ys=-int(x),-int(y)
                area=pam[chip][ys:ys+shape[0],xs:xs+shape[1]]
                value=sci.data.astype(float)*area
                error=err.data.astype(float)*area
                good=(dq.data==0)&np.isfinite(value)&np.isfinite(error)&(error>0)
                layers.append((value,good,(shape,float(ph["PHOTFLAM"]),float(ph["PHTRATIO"]),x,y,ph.get("BINAXIS1"),ph.get("BINAXIS2"))))
            (c,goodc,metadata),(t,goodt,other)=layers
            if metadata!=other:
                raise ValueError("Pixel scale or photometric convention differs")
            shape,_,_,sx,sy,_,_=metadata
            x,y=exposure["physicalCenter"]
            x=x-1+sx
            y=y-1+sy
            gy,gx=np.ogrid[:shape[0],:shape[1]]
            radial=(gx-x)**2+(gy-y)**2
            lo,hi=rule["skyAnnulus"]
            sky0=(radial>=lo**2)&(radial<=hi**2)
            skyc=sky0&goodc
            common=skyc&goodt
            if not (goodc[radial<=100]).all():
                raise ValueError("Archived FLC aperture no longer valid")
            expected=float(np.median(c[skyc]))
            for r in (5,10):
                reproduced=float(np.sum(c[radial<=r**2]-expected))
                if abs(reproduced/recorded_flux[flc][str(r)]-1)>1e-9:
                    raise ValueError("Frozen FLC sum did not replay")
            story=dict(chip=chip,visit=flc[:6],band=a["FILTER"],flt=row["flt"],flcStatus=a["PCTECORR"],fltStatus=b["PCTECORR"],
                       sharedSkyPixels=int(common.sum()),flcSkyPixels=int(skyc.sum()),
                       differentHeaders={k:[a.get(k),b.get(k)] for k in ("DARKFILE","DRKCFILE","PCTETAB","BIASFILE","BPIXTAB")
                                         if a.get(k)!=b.get(k)})
            if not goodt[radial<=100].all() or common.sum()<rule["minSkyFraction"]*sky0.sum():
                estimates[flc]=dict(story,state="COMMON_SUPPORT_REJECTED",
                                    fltBadAperturePixels=int(np.count_nonzero((radial<=100)&~goodt)))
                continue
            ct,tt=(float(np.median(v[common])) for v in (c,t))
            scales={}
            support={}
            for r in (5,10):
                aperture=radial<=r**2
                cf,tf=(float(np.sum(n[aperture]-bg)) for n,bg in ((c,ct),(t,tt)))
                if min(cf,tf)<=0: raise ValueError("Nonpositive aperture count")
                scales[str(r)]=tf/cf
                support[str(r)]=cf/recorded_flux[flc][str(r)]
            estimates[flc]=dict(story,state="MEASURED",fltToFlc=scales,commonFlcToArchived=support,
                                medianBackgroundFlt=tt,medianBackgroundFlc=ct)
    measured={(r["visit"],r["band"]):r for r in estimates.values() if r["state"]=="MEASURED"}
    prior={(r["visit"],r["radiusPx"],r["color"]):r["epochResidualMmag"]["official"] for r in epoch["rows"]}
    rows=[]
    missing=[]
    for r in pos["rows"]:
        a,b=r["color"].split("-")
        k=str(r["radiusPx"])
        names=r["visits"]
        if not all((v,band) in measured for v in names for band in (a,b)):
            missing.append(dict(visits=names,color=r["color"],radiusPx=r["radiusPx"]))
            continue
        shifts=[]
        for v in names:
            p,q=(measured[v,n] for n in (a,b))
            shifts.append(-2500*math.log10((p["fltToFlc"][k]*p["commonFlcToArchived"][k])/
                                           (q["fltToFlc"][k]*q["commonFlcToArchived"][k])))
        d0=prior[names[0],r["radiusPx"],r["color"]]-prior[names[1],r["radiusPx"],r["color"]]
        if abs(abs(d0)-r["deltaMmag"])>1e-9: raise ValueError("Pair contrast did not replay")
        effect=shifts[0]-shifts[1]
        rows.append(dict(visits=names,chip=r["chip"],radiusPx=r["radiusPx"],color=r["color"],
                    flcAbsoluteMmag=abs(d0),fltAbsoluteMmag=abs(d0+effect),effectMmag=effect,
                    originalNoiseMmag=r["pairSigmaMmag"]["medianSector"]))
    summary=dict(matchedFrames=len(measured),pairs=len(rows),excludedPairs=len(missing),
                 medianAbsEffectMmag=median(abs(r["effectMmag"]) for r in rows) if rows else None,
                 maxAbsEffectMmag=max((abs(r["effectMmag"]) for r in rows),default=None),
                 flcAbove3=sum(r["flcAbsoluteMmag"]>3*r["originalNoiseMmag"] for r in rows),
                 fltAbove3=sum(r["fltAbsoluteMmag"]>3*r["originalNoiseMmag"] for r in rows))
    record=dict(protocolSha256=plan,summary=summary,exposures=estimates,pairs=rows,excludedPairs=missing,
                scientificClosures=0,nativeExecutions=0)
    print(freeze(target,record),json.dumps(summary,sort_keys=True),flush=True)
if __name__=="__main__":
    main()
