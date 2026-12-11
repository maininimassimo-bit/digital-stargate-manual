import csv,io,json,math,sys
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from statistics import median
from zipfile import ZipFile

BANDS=("F438W","F606W","F814W")
SYSTEM="573fa11667da5501801d2d4cd92f3a7686e8069b4a37bd8c80acc759dc792e8e"
SPECTRUM="6faea1017d3beb7c77f4c48a5d5b8f75abf2c0386a2f99a72111eaa688211c40"
HISTORIC="189c81558830fef860ed69339a1ee5abdc01811d2a0f5851a16c94abc351ea17"
EE={1:"222dc1fc05a55d58221cf76b4d9edbe36fc41ff09f82d79fcbe59d9078cf6948",
    2:"57dfa01d79a27d4dd16bb69ee03ecc7bd104c7b2df1ab8ca0b7f8ef450f311e2"}
COHORTS=(
 ("visite-11907","9e6902c9f5ac8672f851bc64524272744205a1ef408286c8baee4a8c6bde8019",
   "afa982258831b8a0b060581062ff0a28071e9d889a096df715535068dc27f3f6"),
 ("replica-epoche","cd532c4f14609939a53c36ed4763ca28d684d745d408e5d627ef5f2a55bba090",
   "9557d5bb438df263f624a95a2bdabac8822dc195080992005cf8812e7e0879d9"),
 ("11907-censimento","229491f064feec06e5cef1cc01605fa89bbb3755839af082def9bc794d10eb5b",
   "0b16f9a4700b03733e172bd6ccbc8b3e4de301404a772a223cd8a4ace06e72fe"),
)
MODES={"official":(False,False),"filter002":(True,False),"qe002":(False,True),"both002":(True,True)}
RADII={"5":"APER#0.20","10":"APER#0.40"}

def sha(b):
    return sha256(b).hexdigest()

def pin(path,digest):
    raw=path.read_bytes()
    if sha(raw)!=digest:
        raise ValueError(f"Pinned object differs: {path}")
    return raw

def freeze(path,obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay differs: {path}")
    else:
        with path.open("xb") as f:
            f.write(raw)

def main():
    root,volume,deps,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np,astropy
    from astropy.io import fits
    from numpy.polynomial.legendre import leggauss
    if (np.__version__,astropy.__version__)!=("2.3.5","7.2.0"):
        raise ValueError("Runtime differs")
    spec=dict(schema="BKL046_WFC3_GRW70_OBSERVED_COLOR_SYSTEM_TEST_V1",axis="FILTER_COLOR/2",
              cohortSelection="All disjoint visits recorded as complete at both radii in the three frozen relative-center reports",
              cohorts=COHORTS,spectralPin=SPECTRUM,systemArchive=SYSTEM,historicalComponentProtocol=HISTORIC,
              apertureEE=EE,apertures=RADII,referenceThroughputMjd=55008,rangeAngstrom=[2000,10900],
              observationalConvention="Reverse calibrated aperture flux using PHOTFLAM and undo FLUXCORR on UVIS2 with PHTRATIO.",
              variants=MODES,limitations="No epoch adjustment. No fit to photometry. Repeated visits of one standard.")
    freeze(root/"protocollo.json",spec)
    hist=volume/"BKL046-WFC3-filtro-terra-volo-v1"
    hspec=json.loads(pin(hist/"protocollo.json",HISTORIC))
    def load(raw,column):
        with fits.open(io.BytesIO(raw),memmap=False) as f:
            table=f[1].data
            x,y=(np.asarray(table[k],dtype=float) for k in ("WAVELENGTH",column))
        if not np.isfinite([x,y]).all() or np.any(np.diff(x)<=0) or np.any(y<0):
            raise ValueError("Non-physical curve values")
        return x,y
    sed=load(pin(volume/"BKL046-ACS-GRW-CALSPEC-bandpass-v1"/"grw_70d5824_stiswfcnic_003.fits",SPECTRUM),"FLUX")
    tables={}
    with ZipFile(io.BytesIO(pin(volume/"BKL046-WFC3-QE-peso-sistema-v1"/"UVIS.zip",SYSTEM))) as z:
        for chip in (1,2):
            for band in BANDS:
                tables[chip,band]=load(z.read(f"wfc3_uvis{chip}_{band.lower()}.fits"),"THROUGHPUT")
    lo,hi=spec["rangeAngstrom"]
    prec={}
    @lru_cache
    def comp(part,version):
        name=f"wfc3_uvis_{part}_{version}_syn.fits"
        return load(pin(hist/name,hspec["sha256"][name]),"THROUGHPUT")
    for (chip,band),response in tables.items():
        curves=(sed,response,*(comp(k,v) for k in (band.lower(),f"ccd{chip}") for v in ("002","003")))
        if any(lo<x[0] or hi>x[-1] for x,_ in curves):
            raise ValueError("Wavelength support differs")
        knots=np.unique(np.concatenate(([lo,hi],*(x[(x>lo)&(x<hi)] for x,_ in curves))))
        half=np.diff(knots)/2
        mid=(knots[1:]+knots[:-1])/2
        trials=[]
        for degree in (8,16):
            nodes,weights=leggauss(degree)
            grid=mid[:,None]+half[:,None]*nodes
            fl,sy,f0,f1,q0,q1=(np.interp(grid,x,y) for x,y in curves)
            w=grid*fl*sy*half[:,None]*weights
            allowed=(f1>1e-15)&(q1>1e-15)
            if np.any(w[~allowed]>0):
                raise ValueError("Nominal photon weight outside historical ratio support")
            fr=np.divide(f0,f1,out=np.ones_like(f0),where=allowed)
            qr=np.divide(q0,q1,out=np.ones_like(q0),where=allowed)
            trials.append({m:float(np.sum(w*(fr if f else 1)*(qr if q else 1))) for m,(f,q) in MODES.items()})
        if max(abs(trials[0][m]/trials[1][m]-1) for m in MODES)>1e-8:
            raise ValueError("Integrals did not converge")
        prec[chip,band]=trials[1]

    aperture={}
    for chip,digest in EE.items():
        raw=pin(volume/"BKL046-WFC3-EE-ammassi-v1"/f"wfc3uvis{chip}_aper_007_syn.csv",digest)
        for row in csv.DictReader(io.StringIO(raw.decode())):
            if row["FILTER"] in BANDS:
                aperture[chip,row["FILTER"]]={k:float(row[c]) for k,c in RADII.items()}

    visits=[]
    dropped=[]
    cases=[]
    transformations=[]
    used=set()
    for folder,ap,rp in COHORTS:
        basis=volume/f"BKL046-WFC3-GRW70-{folder}-v1"
        acquisition=json.loads(pin(basis/"acquisizione.json",ap))
        offsets=json.loads(pin(basis/"riscontro-centro.json",rp))
        entries={r["file"]:r for p in acquisition["records"] for r in p["entries"]}
        for visit in offsets["visits"]:
            name=visit["visit"]
            if name in used:
                raise ValueError(f"Duplicate visit {name}")
            used.add(name)
            if set(visit["colors"])!=set(RADII):
                dropped.append(name)
                continue
            selected=[x for x in offsets["rows"] if x["visit"]==name]
            if len(selected)!=3 or {r["band"] for r in selected}!=set(BANDS):
                raise ValueError(f"Not exactly three measured bands: {name}")
            chip,={r["chip"] for r in selected}
            if visit.get("chip",chip)!=chip:
                raise ValueError("Visit summary chip differs from measured rows")
            rates={}
            dates=[]
            for r in selected:
                if set(r["fluxCalibratedRadii"])!=set(RADII) or r["chip"]!=chip:
                    raise ValueError("Recorded aperture or chip differs")
                file=r["file"]
                raw=pin(basis/"source"/file,entries[file]["sha256"])
                with fits.open(io.BytesIO(raw),memmap=False) as f:
                    h=f[0].header
                    sci,=[i for i in f if i.name=="SCI" and i.header["CCDCHIP"]==chip]
                    ph=sci.header
                    if (h["ROOTNAME"].lower()+"_flc.fits",h["PROPOSID"],h["TARGNAME"],h["FILTER"],h["FLUXCORR"],h["EXPTIME"])!=(
                       file,11907,"GRW+70D5824",r["band"],"COMPLETE",r["exptimeSeconds"]):
                        raise ValueError(f"Unexpected FITS identity: {file}")
                    phot=float(ph["PHOTFLAM"])
                    ratio=float(ph["PHTRATIO"])
                    if min(phot,ph["PHTFLAM1"],ph["PHTFLAM2"])<=0 or abs(phot/ph["PHTFLAM1"]-1)>=1e-6:
                        raise ValueError("Invalid photometric sensitivity")
                    valid_ratio=ratio>0 and abs(ratio/(ph["PHTFLAM2"]/ph["PHTFLAM1"])-1)<1e-6
                    if not (valid_ratio or chip==1 and ratio==0):
                        raise ValueError(f"Chip scaling mismatch {file} {phot} {ratio} {ph.get('PHTFLAM1')} {ph.get('PHTFLAM2')} {h.get('PHTRATIO')}")
                    epoch=float(h["EXPSTART"])
                    dates.append(epoch)
                factor=ratio if chip==2 else 1.0
                rates[r["band"]]={radius:value/(phot*factor) for radius,value in r["fluxCalibratedRadii"].items()}
                transformations.append(dict(file=file,chip=chip,band=r["band"],photflam=phot,phtRatio=ratio,
                                            nativeCountRatePerSecond=rates[r["band"]],mjd=epoch))
            visits.append(dict(visit=name,chip=chip,epochMjd=median(dates),spanDays=max(dates)-min(dates)))
            def color(a,b):
                return -2500*math.log10(a/b)
            for radius in RADII:
                for a,b in combinations(BANDS,2):
                    obs=color(rates[a][radius]/aperture[chip,a][radius],rates[b][radius]/aperture[chip,b][radius])
                    prediction={m:color(prec[chip,a][m],prec[chip,b][m]) for m in MODES}
                    cases.append(dict(visit=name,chip=chip,radiusPx=int(radius),color=f"{a}-{b}",observedMmag=obs,
                                      predictedMmag=prediction,residualMmag={m:obs-prediction[m] for m in MODES}))
    if len(visits)!=8 or len(used)!=70:
        raise ValueError(f"Cohort narrowed unexpectedly: {len(visits)}/{len(used)}")
    summary={}
    for radius in RADII:
        summary[radius]={}
        for a,b in combinations(BANDS,2):
            tag=f"{a}-{b}"
            selected=[r for r in cases if r["color"]==tag and r["radiusPx"]==int(radius)]
            summary[radius][tag]={m:dict(medianResidual=median(r["residualMmag"][m] for r in selected),
                                        medianAbsoluteResidual=median(abs(r["residualMmag"][m]) for r in selected))
                                    for m in MODES}
    result=dict(protocolSha256=sha((root/"protocollo.json").read_bytes()),visits=visits,excludedVisits=dropped,
                cases=cases,summary=summary,transforms=transformations,scientificClosures=0,nativeExecutions=0)
    freeze(out,result)
    print(json.dumps(dict(visits=len(visits),excluded=len(dropped),summary=summary),sort_keys=True),flush=True)
if __name__=="__main__":
    main()
