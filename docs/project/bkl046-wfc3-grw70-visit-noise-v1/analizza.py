from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from itertools import combinations
from pathlib import Path
from statistics import median
import json,math,sys

PINS={
 "geometry":"cd890601b037508ce9eeca7d9bb78cbec39f7230235f1fcada1f28cf85122e54",
 "observed":"f6b63c3f8fa5e7149cbcb6ba50c113d14dfd9f23515a32511d15db7a07956044",
 "response":"5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e",
}
COHORTS=(
 ("visite-11907","9e6902c9f5ac8672f851bc64524272744205a1ef408286c8baee4a8c6bde8019",
   "afa982258831b8a0b060581062ff0a28071e9d889a096df715535068dc27f3f6"),
 ("replica-epoche","cd532c4f14609939a53c36ed4763ca28d684d745d408e5d627ef5f2a55bba090",
   "9557d5bb438df263f624a95a2bdabac8822dc195080992005cf8812e7e0879d9"),
 ("11907-censimento","229491f064feec06e5cef1cc01605fa89bbb3755839af082def9bc794d10eb5b",
   "0b16f9a4700b03733e172bd6ccbc8b3e4de301404a772a223cd8a4ace06e72fe"),
)
BANDS=("F438W","F606W","F814W")
MMAG=2500/math.log(10)

def sha(b):
    return sha256(b).hexdigest()

def pin(p,digest):
    raw=p.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f"Pinned input differs: {p}")
    return raw

def freeze(path,data):
    raw=(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Stored replay differs: {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)
    return sha(raw)

def main():
    root,volume,dep,target=map(Path,sys.argv[1:])
    sys.path.insert(0,str(dep))
    import astropy,numpy as np
    from astropy.io import fits
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Numerical runtime differs")
    old=volume/"BKL046-WFC3-calibratori-indipendenti-v1"
    geometry=json.loads(pin(old/"protocollo.json",PINS["geometry"]))
    phot=json.loads(pin(volume/"BKL046-WFC3-GRW70-riscontro-throughput-v1"/"riscontro.json",PINS["observed"]))
    resp=json.loads(pin(volume/"BKL046-WFC3-GRW70-correzione-epoca-v1"/"riscontro.json",PINS["response"]))
    pams={int(i):fits.getdata(BytesIO(pin(old/f"UVIS{i}wfc3_map.fits",fp))) for i,fp in geometry["pam"].items()}
    spec=dict(schema="BKL046_WFC3_GRW70_COLOR_ERROR_DIAGNOSTIC_V1",axis="FILTER_COLOR/2",pins=PINS,cohorts=COHORTS,
              scope="All twenty-four previously retained GRW70 exposures, selected and measured as archived.",
              skySectors=8,annulus=geometry["skyAnnulus"],radii=geometry["apertureRadii"],
              methods=["ERR diagonal","ERR diagonal plus independent annulus median (Gaussian MAD approximation)",
                       "ERR diagonal plus delete-one-sector scatter of the annulus median"],
              restrictions="No full pixel covariance, encircled energy uncertainty, flat field systematics, or atmospheric/time inference.")
    spec_pin=freeze(root/"protocollo.json",spec)
    descriptors={}
    control={}
    for label,acq,fp in COHORTS:
        home=volume/f"BKL046-WFC3-GRW70-{label}-v1"
        captured=json.loads(pin(home/"acquisizione.json",acq))
        measured=json.loads(pin(home/"riscontro-centro.json",fp))
        for group in captured["records"]:
            for leaf in group["entries"]:
                if leaf["file"] in descriptors:
                    raise ValueError("Duplicate captured FITS")
                descriptors[leaf["file"]]=(home/"source"/leaf["file"],leaf["sha256"])
        for row in measured["rows"]:
            if row["file"] in control:
                raise ValueError("Duplicate measured FITS")
            control[row["file"]]=row
    transforms={}
    max_flux_error=0
    for row in phot["transforms"]:
        f=row["file"]
        saved=control[f]
        visit=f[:6]
        chip=row["chip"]
        pam=pams[chip]
        with fits.open(BytesIO(pin(*descriptors[f]))) as h:
            sci,=[item for item in h if item.name=="SCI" and item.header["CCDCHIP"]==chip]
            err,dq=(h[name,sci.header["EXTVER"]] for name in ("ERR","DQ"))
            ph=sci.header
            if ph["CCDCHIP"]!=saved["chip"] or ph["PHOTFLAM"]!=row["photflam"]:
                raise ValueError(f"Changed chip or scaling: {f}")
            x0,y0=(abs(float(ph[k])) for k in ("LTV1","LTV2"))
            if not x0.is_integer() or not y0.is_integer():
                raise ValueError("PAM address is nonintegral")
            x0,y0=int(x0),int(y0)
            height,width=sci.shape
            local=pam[y0:y0+height,x0:x0+width]
            data=sci.data.astype(float)*local
            error=err.data.astype(float)*local
            good=(dq.data==0)&np.isfinite(data)&np.isfinite(error)&(error>0)
        x,y=saved["centerXY"]
        gy,gx=np.ogrid[:height,:width]
        r2=(gx-x)**2+(gy-y)**2
        lo,hi=geometry["skyAnnulus"]
        ann=good&(r2>=lo**2)&(r2<=hi**2)
        sky=data[ann]
        level=float(np.median(sky))
        n=len(sky)
        sigma_mad=float(np.sqrt(np.pi/(2*n))*1.482602218505602*np.median(np.abs(sky-level)))
        ypix,xpix=np.nonzero(ann)
        bins=np.floor((np.arctan2(ypix-y,xpix-x)+np.pi)/(2*np.pi)*8).astype(int)%8
        if len(set(bins))!=8:
            raise ValueError("Incomplete background sectors")
        dej=[float(np.median(sky[bins!=k])) for k in range(8)]
        sigma_sector=math.sqrt(7/8*sum((v-sum(dej)/8)**2 for v in dej))
        values={}
        pixel_variance={}
        pixel_counts={}
        for radius in (5,10):
            aperture=r2<=radius**2
            if not good[aperture].all():
                raise ValueError(f"Frozen aperture lost support: {f}")
            signal=float(np.sum(data[aperture]-level))
            replay=signal*row["photflam"]/saved["exptimeSeconds"]
            bound=abs(replay/saved["fluxCalibratedRadii"][str(radius)]-1)
            max_flux_error=max(max_flux_error,bound)
            if bound>1e-9 or signal<=0:
                raise ValueError(f"Frozen flux did not replay: {f} {bound:g}")
            pixel_variance[radius]=float(np.sum(np.square(error[aperture])))
            pixel_counts[radius]=int(aperture.sum())
            values[radius]=signal
        terms={}
        for key,bg in (("errOnly",0),("medianMad",sigma_mad),("medianSector",sigma_sector)):
            v={radius:pixel_variance[radius]+(pixel_counts[radius]*bg)**2 for radius in (5,10)}
            covariance=pixel_variance[5]+pixel_counts[5]*pixel_counts[10]*bg**2
            relvar={rad:v[rad]/values[rad]**2 for rad in (5,10)}
            relgrowth=relvar[5]+relvar[10]-2*covariance/(values[5]*values[10])
            if relgrowth<0:
                raise ValueError("Nonphysical nested aperture variance")
            terms[key]=dict(sigmaMmag={str(rad):MMAG*math.sqrt(relvar[rad]) for rad in (5,10)},
                            growthSigmaMmag=MMAG*math.sqrt(relgrowth))
        transforms[visit,row["band"]]=dict(file=f,chip=chip,skyPixels=n,skyMedian=level,medianMadSigma=sigma_mad,
                                                medianSectorSigma=sigma_sector,flux=values,estimates=terms)

    rows=[]
    grouped=defaultdict(list)
    for r in resp["rows"]:
        s1,s2=r["color"].split("-")
        a,b=(transforms[r["visit"],name]["estimates"] for name in (s1,s2))
        radius=str(r["radiusPx"])
        estimates={k:math.hypot(a[k]["sigmaMmag"][radius],b[k]["sigmaMmag"][radius]) for k in a}
        growth={k:math.hypot(a[k]["growthSigmaMmag"],b[k]["growthSigmaMmag"]) for k in a}
        record=dict(visit=r["visit"],chip=r["chip"],color=r["color"],radiusPx=r["radiusPx"],
                    officialResidualMmag=r["epochResidualMmag"]["official"],sigmaMmag=estimates,growthSigmaMmag=growth)
        rows.append(record)
        grouped[r["chip"],r["radiusPx"],r["color"]].append(record)
    pairs=[]
    for (chip,radius,color),sample in sorted(grouped.items()):
        for a,b in combinations(sample,2):
            delta=abs(a["officialResidualMmag"]-b["officialResidualMmag"])
            noise={key:math.hypot(a["sigmaMmag"][key],b["sigmaMmag"][key]) for key in a["sigmaMmag"]}
            pairs.append(dict(chip=chip,visits=[a["visit"],b["visit"]],radiusPx=radius,color=color,deltaMmag=delta,
                              pairSigmaMmag=noise,deltaOverEstimate={k:delta/v for k,v in noise.items()}))
    result=dict(protocolSha256=spec_pin,maxRelativeFluxReplayError=max_flux_error,
                exposures=list(transforms.values()),rows=rows,withinChipVisitComparisons=pairs,
                perColorEstimateRange={key:[min(r["sigmaMmag"][key] for r in rows),max(r["sigmaMmag"][key] for r in rows)]
                                       for key in rows[0]["sigmaMmag"]},
                condition="Analytic and resampling estimates only. No probabilistic claim from repeated visits of one source.",
                scientificClosures=0,nativeExecutions=0)
    print(freeze(target,result),json.dumps(dict(exposures=len(transforms),maxReplay=max_flux_error,
             ranges=result["perColorEstimateRange"],largestSectorNormalizedPair=max(d["deltaOverEstimate"]["medianSector"] for d in pairs),
             exceedSector3=sum(d["deltaOverEstimate"]["medianSector"]>3 for d in pairs))),flush=True)
if __name__=="__main__":
    main()
