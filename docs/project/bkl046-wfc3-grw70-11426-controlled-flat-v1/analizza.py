from hashlib import file_digest, sha256
from io import BytesIO
import json
from math import log10
from pathlib import Path
from statistics import mean
import sys

PINS = {
    "acquisizione.json": "9ef2ef24e5724285a51a176e36c572b3eaa11171f0d94d900e4cf4829e907c3c",
    "protocollo.json": "a5a55823e81051807d6a72ca341c1044ab0b5b7590a8b69205b75880548a0387",
}
NOISE = "306037c4620d42564a971b24b5a199144231a68c246a574c2568c1658f1982ca"
REFS = "84f658f9edce4b16c5e0667433a99cc0f5d1de6d2fe34b596e2a8679d043ce53"
FLATS = {
    "F438W": ("v8816167i_pfl.fits","zcv2053si_pfl.fits"),
    "F606W": ("v8816169i_pfl.fits","zcv20548i_pfl.fits"),
    "F814W": ("v881616bi_pfl.fits","zcv2054mi_pfl.fits"),
}
COLORS=("F438W-F606W","F438W-F814W","F606W-F814W")


def pin(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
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
    return sha256(raw).hexdigest()


def shift(h):
    offsets=(float(h.get("LTV1",0)),float(h.get("LTV2",0)))
    geometry={"LTM1_1":1,"LTM2_2":1,"LTM1_2":0,"LTM2_1":0}
    if any(not v.is_integer() for v in offsets) or any(float(h.get(k,v))!=v for k,v in geometry.items()):
        raise ValueError("Non-unit reference geometry")
    return tuple(map(int,offsets))


def get_flat(path,metadata,band,fits):
    with path.open("rb") as stream:
        if path.stat().st_size!=metadata["bytes"] or file_digest(stream,"sha256").hexdigest()!=metadata["sha256"]:
            raise ValueError(f"Flat identity differs: {path}")
    with fits.open(path,memmap=False) as hd:
        h=hd[0].header
        if (h["FILTER"],h["DETECTOR"],h["FILETYPE"])!=(band,"UVIS","PIXEL-TO-PIXEL FLAT"):
            raise ValueError("Unexpected reference type")
        sci,=[v for v in hd if v.name=="SCI" and v.header["CCDCHIP"]==1]
        dq=hd["DQ",sci.header["EXTVER"]]
        if sci.shape!=dq.shape:
            raise ValueError("Reference planes differ")
        return sci.data,dq.data,shift(sci.header)


def measure(np,fits,pam,blob,saved,band,flats,annulus):
    with fits.open(BytesIO(blob),memmap=False) as hd:
        h=hd[0].header
        names=FLATS[band]
        actual=tuple(h[k] for k in ("FILTER","PFLTFILE","DFLTFILE","LFLTFILE","FLATCORR"))
        if actual!=(band,"iref$"+names[1],"N/A","N/A","COMPLETE"):
            raise ValueError(f"Applied flat differs: {saved['file']}")
        sci,=[v for v in hd if v.name=="SCI" and v.header["CCDCHIP"]==1]
        sh=sci.header
        err,dq=(hd[k,sh["EXTVER"]] for k in ("ERR","DQ"))
        sx,sy=shift(sh)
        ny,nx=sci.shape
        area=pam[-sy:-sy+ny,-sx:-sx+nx]
        data=sci.data.astype(float)*area
        err=err.data.astype(float)*area
        clean=(dq.data==0)&np.isfinite(data)&np.isfinite(err)&(err>0)
    x,y=saved["centerXY"]
    yy,xx=np.ogrid[:ny,:nx]
    r2=(xx-x)**2+(yy-y)**2
    lo,hi=annulus
    sky=clean&(r2>=lo**2)&(r2<=hi**2)
    support=sky|(r2<=100)
    local=[]
    for values,flags,(ox,oy) in flats:
        a,b=ox-sx,oy-sy
        if a<0 or b<0 or a+nx>values.shape[1] or b+ny>values.shape[0]:
            raise ValueError("Reference does not cover subarray")
        local.append((values[b:b+ny,a:a+nx],flags[b:b+ny,a:a+nx]))
    (old,old_dq),(new,new_dq)=local
    ok=np.isfinite(old)&np.isfinite(new)&(old>0)&(new>0)&(old_dq==0)&(new_dq==0)
    flagged=int(np.count_nonzero(support&~ok))
    if flagged or not clean[r2<=100].all():
        raise ValueError(f"Controlled flat support differs: {saved['file']}")
    ratio=np.divide(new,old,out=np.ones(new.shape,dtype=float),where=ok,dtype=float)
    growth={}
    means={}
    for label,candidate in (("applied",data),("predecessor",data*ratio)):
        background=float(np.median(candidate[sky]))
        sums={r:float(np.sum(candidate[r2<=r*r]-background)) for r in (5,10)}
        if not 0<sums[5]<sums[10]:
            raise ValueError("Invalid nested flux")
        if label=="applied" and any(abs(sums[r]/saved["fluxElectrons"][str(r)]-1)>1e-9 for r in sums):
            raise ValueError("Original flux did not replay")
        growth[label]=2500*log10(sums[10]/sums[5])
    for r in (5,10):
        means[str(r)]=float(np.mean(ratio[r2<=r*r]))
    return dict(file=saved["file"],band=band,physicalCenterXY=saved["physicalCenterXY"],
                growthMmag=growth,flatRatioMean=means,referenceFlaggedPixels=flagged)


def main():
    root,parent,refs,deps,target=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    import astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Numerical runtime differs")
    metadata={v["filename"]:v for v in json.loads(pin(root/"acquisizione-flat.json",REFS))["files"]}
    observed=json.loads(pin(root/"riscontro-incertezza.json",NOISE))
    plan=json.loads(pin(parent/"protocollo.json",PINS["protocollo.json"]))
    capture=json.loads(pin(parent/"acquisizione.json",PINS["acquisizione.json"]))
    files={r["file"]:r["sha256"] for a in capture["records"] for r in a["entries"]}
    pam=fits.getdata(BytesIO(pin(parent/"UVIS1wfc3_map.fits",plan["pam"]["1"])))
    spec=freeze(root/"protocollo.json",dict(schema="BKL046_IAAU61_CONTROLLED_PREDECESSOR_FLAT_V1",
        parents=PINS,noiseReport=NOISE,flatAcquisition=REFS,pairs=FLATS,
        metric="Keep nominal centers, DQ, sky and pixel weights. Multiply SCI by applied P-flat / predecessor P-flat, then recompute sky.",
        scope="Controlled P-flat substitution; no reprocessing of other CALWF3 stages or absolute flat error estimate."))
    exposures=[dict(dither=g["dither"],bands={}) for g in observed["dithers"]]
    if len(exposures)!=2:
        raise ValueError("Unexpected physical visit cohort")
    for band,names in FLATS.items():
        maps=[get_flat(refs/n,metadata[n],band,fits) for n in names]
        for index,record in enumerate(exposures):
            saved=observed["dithers"][index]["states"][band]
            record["bands"][band]=measure(np,fits,pam,pin(parent/"source"/saved["file"],files[saved["file"]]),
                                          saved,band,maps,plan["skyAnnulus"])
    results={}
    for c in COLORS:
        a,b=c.split("-")
        def contrast(key):
            return ((exposures[0]["bands"][a]["growthMmag"][key]-exposures[0]["bands"][b]["growthMmag"][key])
                   -(exposures[1]["bands"][a]["growthMmag"][key]-exposures[1]["bands"][b]["growthMmag"][key]))
        base,alt=map(contrast,("applied","predecessor"))
        sigma=observed["summary"][c]["sigmaMmag"]["medianSector"]
        if abs(base-observed["summary"][c]["ditherDifferenceMmag"])>1e-8:
            raise ValueError("Nominal dither contrast differs")
        results[c]=dict(originalMmag=base,predecessorMmag=alt,shiftMmag=alt-base,
                        nominalFLCSigmaMmag=sigma,predecessorOverNominalSigma=abs(alt)/sigma)
    out=freeze(target,dict(protocolSha256=spec,summary=results,exposures=exposures,scientificClosures=0,nativeExecutions=0))
    print(out,json.dumps(results,sort_keys=True))


if __name__=="__main__":
    main()

