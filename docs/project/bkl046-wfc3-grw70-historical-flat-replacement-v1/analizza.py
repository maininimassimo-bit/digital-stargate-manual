from hashlib import sha256,file_digest
from io import BytesIO
import json,math,re,sys
from pathlib import Path
from statistics import median

FLATS={
 "F438W":("v8816167i_pfl.fits","zcv2053si_pfl.fits"),
 "F606W":("v8816169i_pfl.fits","zcv20548i_pfl.fits"),
 "F814W":("v881616bi_pfl.fits","zcv2054mi_pfl.fits"),
}
MAPS={
 "hst_wfc3_pfltfile_0250.rmap":"42659a6076fc802641e3646534d51fa0f64355fd67f3c8485e4543da2b680769",
 "hst_wfc3_pfltfile_0252.rmap":"529c782e7d60de283dcd8f91de04bc05235a9bbe41065b8fcc802c879c9ee562",
}
PINS={
 "flatAcquisition":"84f658f9edce4b16c5e0667433a99cc0f5d1de6d2fe34b596e2a8679d043ce53",
 "position":"960836f0a8db3902bccfce9ff167b1fb0ab406a886555c3c69816ac951afdb44",
 "noise":"182de4df0097ce682072072aa40be4b31c1a63c0e3e93026f870e5dbc0028104",
 "epoch":"5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e",
 "geometry":"cd890601b037508ce9eeca7d9bb78cbec39f7230235f1fcada1f28cf85122e54",
}
OBS=(
 ("visite-11907","9e6902c9f5ac8672f851bc64524272744205a1ef408286c8baee4a8c6bde8019"),
 ("replica-epoche","cd532c4f14609939a53c36ed4763ca28d684d745d408e5d627ef5f2a55bba090"),
 ("11907-censimento","229491f064feec06e5cef1cc01605fa89bbb3755839af082def9bc794d10eb5b"),
)

def sha(b):
    return sha256(b).hexdigest()

def digest(p):
    with p.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def pinned(p,fp):
    b=p.read_bytes()
    if sha(b)!=fp:
        raise ValueError(f"Input differs: {p}")
    return b

def freeze(p,v):
    raw=(json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if p.exists():
        if p.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {p}")
    else:
        with p.open("xb") as f:
            f.write(raw)
    return sha(raw)

def shift(h):
    value=(float(h.get("LTV1",0)),float(h.get("LTV2",0)))
    if any(not v.is_integer() for v in value) or any(float(h.get(k,0))!=v for k,v in
            (("LTM1_1",1),("LTM2_2",1),("LTM1_2",0),("LTM2_1",0)) if k in h):
        raise ValueError("Reference geometry is not unit scale")
    return tuple(map(int,value))

def main():
    root,vol,dep,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import numpy as np,astropy
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Numerical runtime differs")
    mapping=[pinned(root/"source"/name,fp).decode() for name,fp in MAPS.items()]
    for i,table in enumerate(mapping):
        for band,names in FLATS.items():
            pattern=r"'UVIS', 'A\|ABCD\|AC\|AD\|B\|BC\|BD\|C\|D', '"+band+r"', 1, 1\) : UseAfter\(\{([^}]+)"
            match,=re.findall(pattern,table)
            if "'2009-05-14 00:00:00' : '"+names[i]+"'" not in match:
                raise ValueError("CRDS selection differs")
    flat_docs=json.loads(pinned(root/"acquisizione.json",PINS["flatAcquisition"]))
    position=json.loads(pinned(vol/"BKL046-WFC3-GRW70-posizione-flat-v1"/"riscontro.json",PINS["position"]))
    noise=json.loads(pinned(vol/"BKL046-WFC3-GRW70-incertezza-v1"/"riscontro.json",PINS["noise"]))
    ep=json.loads(pinned(vol/"BKL046-WFC3-GRW70-correzione-epoca-v1"/"riscontro.json",PINS["epoch"]))
    geom=vol/"BKL046-WFC3-calibratori-indipendenti-v1"
    rule=json.loads(pinned(geom/"protocollo.json",PINS["geometry"]))
    pams={int(chip):fits.getdata(BytesIO(pinned(geom/f"UVIS{chip}wfc3_map.fits",fp))) for chip,fp in rule["pam"].items()}
    protocol=dict(schema="BKL046_WFC3_GRW70_HISTORICAL_FLAT_REPLACEMENT_V1",axis="FILTER_COLOR/2",
                  inputs=PINS,observedCohorts=OBS,mappings=MAPS,selectedFlats=FLATS,
                  method="Keep observation masks, throughput predictions, aperture centers, PAM and readout unchanged. Multiply calibrated pixels by applied / prior P-flat and recompute the annulus median.",
                  caution="Controlled replacement, not a historical pipeline replay or calibration selection.")
    pid=freeze(root/"protocollo.json",protocol)
    raw={}
    for label,fp in OBS:
        d=vol/f"BKL046-WFC3-GRW70-{label}-v1"
        for rec in json.loads(pinned(d/"acquisizione.json",fp))["records"]:
            for e in rec["entries"]:
                if e["file"] in raw:
                    raise ValueError("Duplicate observation")
                raw[e["file"]]=(d/"source"/e["file"],e["sha256"])
    fits_by_name={x["filename"]:x for x in flat_docs["files"]}
    fl={}
    for band,names in FLATS.items():
        for name in names:
            p=root/"source"/name
            if digest(p)!=fits_by_name[name]["sha256"]:
                raise ValueError("Reference digest differs")
            with fits.open(p,memmap=False) as hdus:
                if hdus[0].header["FILTER"]!=band or hdus[0].header["DETECTOR"]!="UVIS":
                    raise ValueError("Reference FITS keyword differs")
                for sci in [h for h in hdus if h.name=="SCI"]:
                    dq=hdus["DQ",sci.header["EXTVER"]]
                    if dq.shape!=sci.shape:
                        raise ValueError("Reference plane shapes differ")
                    fl[name,sci.header["CCDCHIP"]]=(sci.data,dq.data,shift(sci.header))
    reference_flux={r["file"]:r["flux"] for r in noise["exposures"]}
    results={}
    for r in position["exposures"]:
        leaf=r["file"]
        with fits.open(BytesIO(pinned(*raw[leaf]))) as hdus:
            primary=hdus[0].header
            band=primary["FILTER"]
            a,b=FLATS[band]
            if (primary["PFLTFILE"],primary["DFLTFILE"],primary["LFLTFILE"],primary["FLATCORR"])!=(
                    "iref$"+b,"N/A","N/A","COMPLETE"):
                raise ValueError("Applied flat differs")
            chip=r["chip"]
            science,=[x for x in hdus if x.name=="SCI" and x.header["CCDCHIP"]==chip]
            err,dq=[hdus[k,science.header["EXTVER"]] for k in ("ERR","DQ")]
            sx,sy=shift(science.header)
            x,y=(r["physicalCenter"][0]-1+sx,r["physicalCenter"][1]-1+sy)
            height,width=science.shape
            area=pams[chip][-sy:-sy+height,-sx:-sx+width]
            if area.shape!=science.shape:
                raise ValueError("PAM coverage differs")
            original=science.data.astype(float)*area
            uncertainty=err.data.astype(float)*area
            original_valid=(dq.data==0)&np.isfinite(original)&np.isfinite(uncertainty)&(uncertainty>0)
            bounds=[]
            for name in (a,b):
                image,flags,(lx,ly)=fl[name,chip]
                dx,dy=lx-sx,ly-sy
                if dx<0 or dy<0 or dy+height>image.shape[0] or dx+width>image.shape[1]:
                    raise ValueError(f"Flat subarray exceeds full reference: {leaf} {name}")
                bounds.append((image[dy:dy+height,dx:dx+width].astype(float),flags[dy:dy+height,dx:dx+width]))
            (old,old_dq),(new,new_dq)=bounds
        ys,xs=np.ogrid[:height,:width]
        r2=(xs-x)**2+(ys-y)**2
        lo,hi=rule["skyAnnulus"]
        sky=original_valid&(r2>=lo**2)&(r2<=hi**2)
        use=sky|(r2<=100)
        valid_ratio=np.isfinite(old)&np.isfinite(new)&(old>0)&(new>0)
        alternate_valid=valid_ratio&(old_dq==0)&(new_dq==0)
        if np.any(use&(~valid_ratio)):
            raise ValueError("Nonpositive flat within measured support")
        counter=original*np.divide(new,old,out=np.ones_like(new),where=valid_ratio)
        old_level=float(np.median(original[sky]))
        hyp_level=float(np.median(counter[sky]))
        scale={}
        for radius in (5,10):
            aperture=r2<=radius**2
            flux=float(np.sum(original[aperture]-old_level))
            replacement=float(np.sum(counter[aperture]-hyp_level))
            if abs(flux/reference_flux[leaf][str(radius)]-1)>1e-9 or replacement<=0:
                raise ValueError("Baseline flux did not replay or replacement is nonpositive")
            scale[str(radius)]=replacement/flux
        results[leaf]=dict(band=band,visit=leaf[:6],chip=chip,oldFlat=a,appliedFlat=b,relativeFlux=scale,
                           referenceFlagsOnMeasuredSupport=int(np.count_nonzero(use&(~alternate_valid))))
    epoch={(r["visit"],r["color"],r["radiusPx"]):r["epochResidualMmag"]["official"] for r in ep["rows"]}
    by_visit={(r["visit"],r["band"]):r["relativeFlux"] for r in results.values()}
    pairs=[]
    for row in position["rows"]:
        a,b=row["color"].split("-")
        k=str(row["radiusPx"])
        original=[]
        new=[]
        for v in row["visits"]:
            e=epoch[v,row["color"],row["radiusPx"]]
            delta=-2500*math.log10(by_visit[v,a][k]/by_visit[v,b][k])
            original.append(e)
            new.append(e+delta)
        d0=original[0]-original[1]
        d1=new[0]-new[1]
        if abs(abs(d0)-row["deltaMmag"])>1e-9:
            raise ValueError("Pair did not replay")
        pairs.append(dict(visits=row["visits"],chip=row["chip"],color=row["color"],radiusPx=row["radiusPx"],
                          originalAbsoluteMmag=abs(d0),alternativeAbsoluteMmag=abs(d1),
                          signedPairEffectMmag=d1-d0,estimatedNoiseMmag=row["pairSigmaMmag"]["medianSector"]))
    sums=dict(pairs=len(pairs),maxPairEffectMmag=max(abs(r["signedPairEffectMmag"]) for r in pairs),
              medianAbsPairEffectMmag=median(abs(r["signedPairEffectMmag"]) for r in pairs),
              originalAbove3=sum(r["originalAbsoluteMmag"]>3*r["estimatedNoiseMmag"] for r in pairs),
              alternateAbove3=sum(r["alternativeAbsoluteMmag"]>3*r["estimatedNoiseMmag"] for r in pairs),
              framesWithReferenceFlagsOnSupport=sum(r["referenceFlagsOnMeasuredSupport"]>0 for r in results.values()))
    payload=dict(protocolSha256=pid,exposures=results,summary=sums,pairs=pairs,scientificClosures=0,nativeExecutions=0)
    print(freeze(out,payload),json.dumps(sums,sort_keys=True),flush=True)
if __name__=="__main__":
    main()
