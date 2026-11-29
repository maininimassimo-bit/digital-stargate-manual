from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

PINS={"riscontro-gaia.json":"e875980faddb7a215bfa3b578ddae2b61f7dedfa2710934157397461b8ff3a99",
      "acquisizione.json":"bb1da29d2c2b0bbf9c57721df25f8bbfc539b4215c381aecd367474b002867b5",
      "protocollo.json":"8a49840ac729095a0d53b629a569a56ead0a34790efdb54500e079aa196c2a7f"}


def read(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"Input changed: {path}")
    return data


def freeze(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError("Replay differs")
    else:
        with path.open("xb") as f:
            f.write(raw)
    return sha256(raw).hexdigest()


def audit(np,fits,saved,chip,data,pam,plan):
    with fits.open(BytesIO(data),memmap=False) as image:
        sci,=[h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==chip]
        header=sci.header
        err,dq=(image[k,header["EXTVER"]].data for k in ("ERR","DQ"))
        ox,oy=(abs(float(header[k])) for k in ("LTV1","LTV2"))
        if not ox.is_integer() or not oy.is_integer():
            raise ValueError("Non-integral PAM address")
        ox,oy=int(ox),int(oy)
        ny,nx=sci.shape
        area=pam[oy:oy+ny,ox:ox+nx]
        light=sci.data.astype(float)*area
        error=err.astype(float)*area
        scale=float(header["PHOTFLAM"])/saved["exptimeSeconds"]
    yy,xx=np.ogrid[:ny,:nx]
    x,y=saved["centerXY"]
    radius=(xx-x)**2+(yy-y)**2
    lo,hi=plan["skyAnnulus"]
    sky=(radius>=lo**2)&(radius<=hi**2)
    numeric=np.isfinite(light)&np.isfinite(error)&(error>0)
    clean=(dq==0)&numeric
    use=clean&sky
    if not (hi<=x<nx-hi and hi<=y<ny-hi and use.sum()>=plan["minSkyFraction"]*sky.sum()):
        raise ValueError("Archived sky support differs")
    level=float(np.median(light[use]))
    reproduced={}
    support={}
    inner=radius<=25
    outer=radius<=100
    for r,mask in ((5,inner),(10,outer)):
        if clean[mask].all():
            f=float(np.sum(light[mask]-level))*scale
            if f>0:
                reproduced[str(r)]=f
        support[str(r)]=int(np.count_nonzero(mask&~clean))
    if reproduced.keys()!=saved["fluxCalibratedRadii"].keys() or any(
            abs(reproduced[k]/v-1)>1e-9 for k,v in saved["fluxCalibratedRadii"].items()):
        raise ValueError("Archived radius eligibility differs")
    def region(mask):
        q=dq[mask].astype(np.uint16)
        bits=[2**k for k in range(16) if np.any(q&(2**k))]
        return dict(dqPixels=int(np.count_nonzero(q)),invalidNumericalPixels=int(np.count_nonzero(mask&~numeric)),bits=bits)
    return dict(retainedRadii=sorted(reproduced),invalidPixelCounts=support,inner=region(inner),annulus=region(outer&~inner))


def main():
    root,parent,deps,output=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differs")
    d={n:json.loads(read(parent/n,h)) for n,h in PINS.items()}
    p=d["protocollo.json"]
    pam={int(k):fits.getdata(BytesIO(read(parent/f"UVIS{k}wfc3_map.fits",v))) for k,v in p["pam"].items()}
    files={v["file"]:v["sha256"] for r in d["acquisizione.json"]["records"] for v in r["entries"]}
    protocol=freeze(root/"protocollo.json",dict(schema="BKL046_GRW70_12333_NESTED_APERTURE_VETO_V1",
        parents=PINS,axis="FILTER_COLOR/2",radii=[5,10],
        method="Replay archived flux with fixed centers and distinguish vetoes in the five-pixel disk and its outer shell.",
        trial="Retrospective explanation of rejected support; diagnostic radius-five-only group count leaves admission unchanged."))
    rows=[]
    groups=[]
    for g in d["riscontro-gaia.json"]["groups"]:
        restored=[]
        for band,r in g.get("crossBandStates",{}).items():
            if r["state"]=="APERTURE_SUPPORT":
                item=audit(np,fits,r,g["chip"],read(parent/"source"/r["file"],files[r["file"]]),pam[g["chip"]],p)
                rows.append(dict(item,file=r["file"],visit=g["visit"],chip=g["chip"],band=band))
            if "5" in r.get("fluxCalibratedRadii",{}):
                restored.append(band)
        groups.append(dict(visit=g["visit"],chip=g["chip"],dither=g["dither"],bandsAt5=sorted(restored)))
    if len(rows)!=59 or len(groups)!=36:
        raise ValueError("Frozen cohort differs")
    summary=dict(frames=len(rows),retainedRadii=dict(Counter(",".join(r["retainedRadii"]) or "none" for r in rows)),
                 noInvalidPixelButRejected=sum(not r["invalidPixelCounts"]["10"] for r in rows),
                 hotBitInner=sum(16 in r["inner"]["bits"] for r in rows),
                 hotBitOuter=sum(16 in r["annulus"]["bits"] for r in rows),
                 innerDQ=sum(bool(r["inner"]["dqPixels"]) for r in rows),outerDQ=sum(bool(r["annulus"]["dqPixels"]) for r in rows),
                 anySaturation=sum(any(k in (256,2048) for k in r["inner"]["bits"]+r["annulus"]["bits"]) for r in rows),
                 completenessAt5=dict(Counter(str(len(g["bandsAt5"])) for g in groups)))
    digest=freeze(output,dict(protocolSha256=protocol,summary=summary,frames=rows,groups=groups,
                              scientificClosures=0,nativeExecutions=0))
    print(digest,json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()


