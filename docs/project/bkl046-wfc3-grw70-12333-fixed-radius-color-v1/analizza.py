from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from math import hypot, log, log10, sqrt
from pathlib import Path
from statistics import mean, median
import sys

PINS={
    "riscontro-gaia.json":"e875980faddb7a215bfa3b578ddae2b61f7dedfa2710934157397461b8ff3a99",
    "acquisizione.json":"bb1da29d2c2b0bbf9c57721df25f8bbfc539b4215c381aecd367474b002867b5",
    "protocollo.json":"8a49840ac729095a0d53b629a569a56ead0a34790efdb54500e079aa196c2a7f",
}
SUPPORT="6f67ef43138e4b39274a2a2beb271ef55b04345131b27900c5162e9352b6c0de"
BANDS=("F438W","F606W","F814W")
MODELS=("errOnly","medianMad","medianSector")


def pinned(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Input changed: {path}")
    return raw


def freeze(path,value):
    data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("Replay differs")
    else:
        with path.open("xb") as out:
            out.write(data)
    return sha256(data).hexdigest()


def measure(np,fits,blob,row,chip,pam,plan):
    with fits.open(BytesIO(blob),memmap=False) as image:
        h=image[0].header
        if h["PROPOSID"]!=12333 or h["EXPTIME"]!=row["exptimeSeconds"]:
            raise ValueError("Wrong exposure")
        sci,=[e for e in image if e.name=="SCI" and e.header["CCDCHIP"]==chip]
        sh=sci.header
        err,dq=(image[k,sh["EXTVER"]] for k in ("ERR","DQ"))
        ox,oy=(abs(float(sh[k])) for k in ("LTV1","LTV2"))
        if not ox.is_integer() or not oy.is_integer():
            raise ValueError("Invalid PAM address")
        ox,oy=int(ox),int(oy)
        ny,nx=sci.shape
        area=pam[oy:oy+ny,ox:ox+nx]
        signal=sci.data.astype(float)*area
        error=err.data.astype(float)*area
        clean=(dq.data==0)&np.isfinite(signal)&np.isfinite(error)&(error>0)
        scale=float(sh["PHOTFLAM"])/row["exptimeSeconds"]
    yy,xx=np.ogrid[:ny,:nx]
    x,y=row["centerXY"]
    rad=(xx-x)**2+(yy-y)**2
    lo,hi=plan["skyAnnulus"]
    use=(rad>=lo*lo)&(rad<=hi*hi)&clean
    sky=signal[use]
    ap=rad<=25
    if not clean[ap].all():
        raise ValueError("Aperture support did not replay")
    background=float(np.median(sky))
    electrons=float(np.sum(signal[ap]-background))
    flux=electrons*scale
    if electrons<=0 or abs(flux/row["fluxCalibratedRadii"]["5"]-1)>1e-9:
        raise ValueError("Five-pixel flux did not replay")
    ar_y,ar_x=np.nonzero(use)
    angle=np.arctan2(ar_y-y,ar_x-x)
    sectors=(np.floor((angle+np.pi)/(2*np.pi)*8).astype(int)%8)
    if len(set(sectors))!=8:
        raise ValueError("Incomplete sky sectors")
    delete=[float(np.median(sky[sectors!=i])) for i in range(8)]
    errors=dict(errOnly=0.,medianMad=sqrt(np.pi/(2*len(sky)))*1.482602218505602*float(np.median(abs(sky-background))),
                medianSector=sqrt(7/8*sum((v-mean(delete))**2 for v in delete)))
    variance=float(np.sum(error[ap]**2))
    formal={k:2500/log(10)*sqrt(variance+(ap.sum()*v)**2)/electrons for k,v in errors.items()}
    return dict(file=row["file"],flux=flux,skySize=len(sky),sigmaMmag=formal)


def summary(pairs):
    values=[abs(r["differenceMmag"]) for r in pairs]
    return dict(contrasts=len(values),medianAbsoluteMmag=median(values),maxAbsoluteMmag=max(values),
                countsAbove3={m:sum(abs(r["differenceMmag"])>3*r["sigmaMmag"][m] for r in pairs) for m in MODELS})


def main():
    root,parent,deps,target=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import astropy
    import numpy as np
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differs")
    support=json.loads(pinned(root/"riscontro-supporto.json",SUPPORT))
    inputs={n:json.loads(pinned(parent/n,h)) for n,h in PINS.items()}
    plan=inputs["protocollo.json"]
    capture=inputs["acquisizione.json"]
    raw={e["file"]:e["sha256"] for a in capture["records"] for e in a["entries"]}
    pam={int(k):fits.getdata(BytesIO(pinned(parent/f"UVIS{k}wfc3_map.fits",v))) for k,v in plan["pam"].items()}
    groups={(g["visit"],g["chip"],tuple(g["dither"])):g for g in inputs["riscontro-gaia.json"]["groups"]}
    eligible=[g for g in support["groups"] if g["bandsAt5"]==list(BANDS)]
    protocol=freeze(root/"protocollo.json",dict(schema="BKL046_GRW70_12333_FIXED_RADIUS_COLOR_REPEATABILITY_V1",parents=PINS,
        support=SUPPORT,axis="FILTER_COLOR/2",radiusPx=5,noiseModels=MODELS,
        scope="Fixed-radius calibrated fluxes from the headers; no ten-pixel extrapolation or additional model fitting.",
        aggregation="Mean color of valid dithers within a visit; formal quadrature for distinct exposures; only same-chip comparisons."))
    dithers=[]
    by_visit=defaultdict(list)
    colors=list(combinations(BANDS,2))
    for row in eligible:
        v,chip,d=row["visit"],row["chip"],row["dither"]
        states=groups[v,chip,tuple(d)]["crossBandStates"]
        evidence={b:measure(np,fits,pinned(parent/"source"/s["file"],raw[s["file"]]),s,chip,pam[chip],plan)
                  for b,s in states.items()}
        values={}
        for a,b in colors:
            x,y=evidence[a],evidence[b]
            values[f"{a}-{b}"]=dict(colorMmag=-2500*log10(x["flux"]/y["flux"]),
                                    sigmaMmag={m:hypot(x["sigmaMmag"][m],y["sigmaMmag"][m]) for m in MODELS})
        item=dict(visit=v,chip=chip,dither=d,frames=evidence,colors=values)
        dithers.append(item)
        by_visit[v,chip].append(item)
    if len(dithers)!=11 or len(by_visit)!=8 or len({v["file"] for g in dithers for v in g["frames"].values()})!=33:
        raise ValueError("Cohort changed")
    visits=[]
    inside=[]
    outside=[]
    def compare(a,b,kind):
        for color,p in a["colors"].items():
            q=b["colors"][color]
            kind.append(dict(chip=a["chip"],visits=[a["visit"],b["visit"]],color=color,
                        differenceMmag=p["colorMmag"]-q["colorMmag"],
                        sigmaMmag={m:hypot(p["sigmaMmag"][m],q["sigmaMmag"][m]) for m in MODELS}))
    for (v,chip),g in sorted(by_visit.items()):
        colors={}
        for name in g[0]["colors"]:
            data=[r["colors"][name] for r in g]
            colors[name]=dict(colorMmag=mean(r["colorMmag"] for r in data),
                     sigmaMmag={m:hypot(*(r["sigmaMmag"][m] for r in data))/len(data) for m in MODELS})
        visits.append(dict(visit=v,chip=chip,dithers=len(g),colors=colors))
        for a,b in combinations(g,2):
            compare(a,b,inside)
    for a,b in combinations(visits,2):
        if a["chip"]==b["chip"]:
            compare(a,b,outside)
    results=dict(withinVisit=summary(inside),betweenVisits=summary(outside),
                 betweenVisitsByChip={str(c):summary([r for r in outside if r["chip"]==c]) for c in (1,2)})
    digest=freeze(target,dict(protocolSha256=protocol,summary=results,dithers=dithers,visits=visits,
                               withinVisit=inside,betweenVisits=outside,scientificClosures=0,nativeExecutions=0))
    print(digest,json.dumps(results,sort_keys=True))


if __name__=="__main__":
    main()

