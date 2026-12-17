from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from math import log10
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

PINS = {
    "acquisizione.json": "9ef2ef24e5724285a51a176e36c572b3eaa11171f0d94d900e4cf4829e907c3c",
    "protocollo.json": "a5a55823e81051807d6a72ca341c1044ab0b5b7590a8b69205b75880548a0387",
}
NOISE="306037c4620d42564a971b24b5a199144231a68c246a574c2568c1658f1982ca"
COLORS=("F438W-F606W","F438W-F814W","F606W-F814W")


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path,expected):
    raw=path.read_bytes()
    if digest(raw)!=expected:
        raise ValueError(f"Input changed: {path}")
    return raw


def freeze(path,obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as out:
            out.write(raw)
    return digest(raw)


def main():
    root,parent,deps,target=map(Path,sys.argv[1:5])
    mode=sys.argv[5]
    if mode not in ("online","offline"):
        raise ValueError("Unknown acquisition mode")
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differs")
    old=json.loads(pinned(root/"riscontro-incertezza.json",NOISE))
    capture=json.loads(pinned(parent/"acquisizione.json",PINS["acquisizione.json"]))
    plan=json.loads(pinned(parent/"protocollo.json",PINS["protocollo.json"]))
    files={leaf["file"]:(leaf,rec) for rec in capture["records"] for leaf in rec["entries"]}
    pam=fits.getdata(BytesIO(pinned(parent/"UVIS1wfc3_map.fits",plan["pam"]["1"])))
    protocol=freeze(root/"protocollo.json",dict(schema="BKL046_IAAU61_FLT_FLC_PAIRED_V1",parents=PINS,noise=NOISE,
        measurement="Same nominal aperture centers and good pixels in both products; sky medians use identical common pixel positions.",
        scope="Product-level comparison net of sky support. May include product-specific calibration branches.",
        noiseModel="Retain nominal FLC uncertainty as a comparison scale; no estimated FLT significance."))
    source=root/"source"
    source.mkdir(exist_ok=True)
    roster={r["file"] for g in old["dithers"] for r in g["states"].values()}
    if len(roster)!=6:
        raise ValueError("Dither roster differs")

    def acquire(name):
        leaf,rec=files[name]
        obs=rec["observation"]
        raw=pinned(parent/"source"/f"{obs}-products.json",rec["productsSha256"])
        response=json.loads(raw)
        if response["status"]!="COMPLETE":
            raise ValueError("Partial MAST product response")
        product_name=name.replace("_flc.fits","_flt.fits")
        matches=[r for r in response["data"] if r["productFilename"]==product_name and r["dataRights"]=="PUBLIC"
                 and r["project"]=="CALWF3" and r["productType"]=="SCIENCE" and r["productSubGroupDescription"]=="FLT"]
        if not matches:
            return dict(flc=name,flt=product_name,status="NO_FLT_IN_FROZEN_RESPONSE",responseSha256=digest(raw))
        product,=matches
        uri=product["dataURI"]
        size=product["size"]
        if not 0<size<=8*1024**2 or uri!="mast:HST/product/"+product_name:
            raise ValueError("Product differs")
        local=source/product_name
        if not local.exists() and mode=="online":
            url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":uri})
            with urlopen(url,timeout=30) as response:
                if response.status!=200:
                    raise ValueError(f"Download status {response.status}")
                payload=response.read(size+1)
            if len(payload)!=size or len(payload)%2880 or not payload.startswith(b"SIMPLE  ="):
                raise ValueError(f"Incomplete FITS: {product_name}")
            with local.open("xb") as out:
                out.write(payload)
        payload=local.read_bytes()
        if len(payload)!=size:
            raise ValueError("Archived FLT size differs")
        return dict(flc=name,flt=product_name,status="CAPTURED",responseSha256=digest(raw),
                    sha256=digest(payload),bytes=size,uri=uri)

    with ThreadPoolExecutor(max_workers=3) as pool:
        acquisitions={r["flc"]:r for r in pool.map(acquire,sorted(roster))}
    evidence=freeze(root/"acquisizione.json",dict(products=acquisitions,protocolSha256=protocol))

    def layers(raw):
        with fits.open(BytesIO(raw),memmap=False) as image:
            h=image[0].header.copy()
            sci,=[p for p in image if p.name=="SCI" and p.header["CCDCHIP"]==1]
            sh=sci.header
            err,dq=(image[key,sh["EXTVER"]] for key in ("ERR","DQ"))
            ox,oy=(abs(float(sh[k])) for k in ("LTV1","LTV2"))
            if not ox.is_integer() or not oy.is_integer():
                raise ValueError("Nonintegral PAM address")
            nx,ny=sci.shape[1],sci.shape[0]
            area=pam[int(oy):int(oy)+ny,int(ox):int(ox)+nx]
            flux=sci.data.astype(float)*area
            error=err.data.astype(float)*area
            good=(dq.data==0)&np.isfinite(flux)&np.isfinite(error)&(error>0)
            return h,(sci.shape,ox,oy,sh["PHOTFLAM"],sh["BUNIT"]),flux,good

    def measure(saved):
        name=saved["file"]
        receipt=acquisitions[name]
        if receipt["status"]!="CAPTURED":
            return dict(file=name,state=receipt["status"])
        p,keys,c,clean_c=layers(pinned(parent/"source"/name,files[name][0]["sha256"]))
        q,other,t,clean_t=layers(pinned(source/receipt["flt"],receipt["sha256"]))
        ids=("ROOTNAME","TARGNAME","PROPOSID","FILTER","EXPSTART","EXPTIME","CCDAMP","APERTURE","POSTARG1","POSTARG2")
        if keys!=other or any(p[k]!=q[k] for k in ids) or p["PCTECORR"]!="COMPLETE" or q["PCTECORR"] not in ("PERFORM","OMIT","SKIPPED"):
            raise ValueError(f"Product geometry, identity or CTE state differs: {name}")
        x,y=saved["centerXY"]
        yy,xx=np.ogrid[:c.shape[0],:c.shape[1]]
        rad=(xx-x)**2+(yy-y)**2
        lo,hi=plan["skyAnnulus"]
        sky=(rad>=lo*lo)&(rad<=hi*hi)
        old_sky=sky&clean_c
        common=old_sky&clean_t
        row=dict(file=name,state="COMMON_SUPPORT_REJECTED",flt=receipt["flt"],
                 flcSkyPixels=int(old_sky.sum()),sharedSkyPixels=int(common.sum()),
                 differingHeaders={k:[p.get(k),q.get(k)] for k in ("PCTECORR","PCTETAB","PFLTFILE","LFLTFILE","DFLTFILE",
                    "BIASFILE","DARKFILE","DRKCFILE","CAL_VER") if p.get(k)!=q.get(k)})
        if not clean_c[rad<=100].all() or not clean_t[rad<=100].all() or common.sum()<plan["minSkyFraction"]*sky.sum():
            return row
        def growth(data,region,verify=False):
            mid=float(np.median(data[region]))
            f={r:float(np.sum(data[rad<=r*r]-mid)) for r in (5,10)}
            if not 0<f[5]<f[10]:
                raise ValueError("Invalid nested flux")
            if verify and any(abs(f[r]/saved["fluxElectrons"][str(r)]-1)>1e-9 for r in f):
                raise ValueError("Frozen FLC did not replay")
            return 2500*log10(f[10]/f[5])
        row.update(state="PAIRED",archiveFLCMmag=growth(c,old_sky,True),commonFLCMmag=growth(c,common),
                   commonFLTMmag=growth(t,common))
        return row

    records=[dict(dither=g["dither"],bands={band:measure(saved) for band,saved in g["states"].items()}) for g in old["dithers"]]
    measures={}
    states=Counter(r["state"] for d in records for r in d["bands"].values())
    for color in COLORS:
        a,b=color.split("-")
        p,q,r,s=(records[i]["bands"][k] for i,k in ((0,a),(0,b),(1,a),(1,b)))
        if any(e["state"]!="PAIRED" for e in (p,q,r,s)):
            measures[color]=dict(state="INCOMPLETE_PAIRED_SUPPORT")
            continue
        def contrast(key):
            return p[key]-q[key]-r[key]+s[key]
        base,ref,alt=map(contrast,("archiveFLCMmag","commonFLCMmag","commonFLTMmag"))
        if abs(base-old["summary"][color]["ditherDifferenceMmag"])>1e-8:
            raise ValueError("Original contrast differs")
        measures[color]=dict(state="MEASURED",nominalFLCMmag=base,commonFLCMmag=ref,commonFLTMmag=alt,
                             skySupportEffectMmag=ref-base,productEffectMmag=alt-ref,
                             nominalFLCSigmaMmag=old["summary"][color]["sigmaMmag"]["medianSector"])
    out=freeze(target,dict(protocolSha256=protocol,acquisitionSha256=evidence,summary=measures,dithers=records,
                           exposureStates=dict(states),scientificClosures=0,nativeExecutions=0))
    print(out,json.dumps(dict(states=states,colors=measures),sort_keys=True))


if __name__=="__main__":
    main()

