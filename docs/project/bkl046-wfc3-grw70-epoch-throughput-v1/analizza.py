from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import median
from zipfile import ZipFile
import json,math,sys

PARENT="f6b63c3f8fa5e7149cbcb6ba50c113d14dfd9f23515a32511d15db7a07956044"
PARENT_PLAN="9911a95b2af811dbbda7dbddab2f2ff0c2bbd177497ed2949eda26bedb110550"
PINS={
 "wfc3uvis1_f438w_mjd_008_syn.fits":"cb8e80ebf28c0fdfb923104a211928650960ea808fbe58dabf1233e13ccc9ea0",
 "wfc3uvis1_f606w_mjd_008_syn.fits":"d3b183ba140a67dac689f936587149d3d27d695c71d49441910d9d9a611c20b4",
 "wfc3uvis1_f814w_mjd_008_syn.fits":"96fd203d93e75a402c16c27593a526b7b21651574ffec861fd4a7be92c46d23c",
 "wfc3uvis2_f438w_mjd_008_syn.fits":"78c132ea4c2e3d7b33f367d9e9f8d031b2baabf315cfbbad48d7375c42546bbf",
 "wfc3uvis2_f606w_mjd_008_syn.fits":"782c1a50bb7f2d437a56668c23f7c7ad6f6a90c9d6f89670f64b41da8448789b",
 "wfc3uvis2_f814w_mjd_008_syn.fits":"ace2a4f79ddc5284525c90cbedd8f7c795dfdaa185b39f3f2ed8e2503236ae8f",
}
BANDS=("F438W","F606W","F814W")

def sha(raw):
    return sha256(raw).hexdigest()

def pin(path,expected):
    value=path.read_bytes()
    if sha(value)!=expected:
        raise ValueError(f"Input fingerprint differs: {path.name}")
    return value

def freeze(path,data):
    raw=(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=raw:
            raise ValueError(f"Replay disagrees: {path.name}")
        return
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
    earlier=volume/"BKL046-WFC3-GRW70-riscontro-throughput-v1"
    base=json.loads(pin(earlier/"riscontro.json",PARENT))
    plan=json.loads(pin(earlier/"protocollo.json",PARENT_PLAN))
    if base["protocolSha256"]!=PARENT_PLAN or plan["referenceThroughputMjd"]!=55008:
        raise ValueError("Reference time differs")
    hist=volume/"BKL046-WFC3-filtro-terra-volo-v1"
    components=json.loads(pin(hist/"protocollo.json",plan["historicalComponentProtocol"]))
    modes=plan["variants"]
    lo,hi=plan["rangeAngstrom"]
    epochs=(55008,55738)
    spec=dict(schema="BKL046_WFC3_GRW70_EXACT_EXPOSURE_EPOCH_V1",axis="FILTER_COLOR/2",
              observedReport=PARENT,observedProtocol=PARENT_PLAN,temporalFits=PINS,anchorMjd=epochs[0],
              bracketMjd=epochs,rangeAngstrom=[lo,hi],quadratureOrders=[8,16],
              release="STScI October 2020 WFC3 UVIS tables, all named _mjd_008",
              sourceDirectory="https://ssb.stsci.edu/trds/comp/wfc3/",
              interpretation="Hold fixed the same observational apertures and the other system components. Multiply each wavelength by the exact filter time ratio.")
    freeze(root/"protocollo.json",spec)

    def cols(raw,*keys,temporal=False):
        with fits.open(BytesIO(raw)) as f:
            if temporal and (f[0].header.get("PARAMS") is not None or
                             f[1].columns["WAVELENGTH"].unit!="ANGSTROMS"):
                raise ValueError("Temporal file requires different interpolation")
            arrays=[np.asarray(f[1].data[name],dtype=float) for name in ("WAVELENGTH",*keys)]
        if not np.isfinite(arrays).all() or np.any(np.diff(arrays[0])<=0) or any(np.any(x<0) for x in arrays[1:]):
            raise ValueError("Nonphysical curve")
        return arrays

    spectrum=cols(pin(volume/"BKL046-ACS-GRW-CALSPEC-bandpass-v1"/"grw_70d5824_stiswfcnic_003.fits",
                      plan["spectralPin"]),"FLUX")
    @lru_cache
    def curve(part,ver):
        n=f"wfc3_uvis_{part}_{ver}_syn.fits"
        return cols(pin(hist/n,components["sha256"][n]),"THROUGHPUT")
    predictions={}
    checks=[]
    with ZipFile(BytesIO(pin(volume/"BKL046-WFC3-QE-peso-sistema-v1"/"UVIS.zip",plan["systemArchive"]))) as system:
        for chip in (1,2):
            for band in BANDS:
                b=band.lower()
                nominal=cols(system.read(f"wfc3_uvis{chip}_{b}.fits"),"THROUGHPUT")
                n=f"wfc3uvis{chip}_{b}_mjd_008_syn.fits"
                w,m0,m1=cols(pin(root/"source"/n,PINS[n]),*(f"MJD#{t}" for t in epochs),temporal=True)
                curves=(spectrum,nominal,curve(b,"002"),curve(b,"003"),curve(f"ccd{chip}","002"),
                        curve(f"ccd{chip}","003"),(w,m0),(w,m1))
                if any(lo<x[0] or hi>x[-1] for x,_ in curves):
                    raise ValueError("Domain not covered")
                edges=np.unique(np.concatenate(([lo,hi],*(x[(x>lo)&(x<hi)] for x,_ in curves))))
                mid=(edges[:-1]+edges[1:])/2
                half=np.diff(edges)/2
                trials=[]
                for degree in (8,16):
                    nodes,weights=leggauss(degree)
                    grid=mid[:,None]+half[:,None]*nodes
                    fl,through,f0,f1,q0,q1,t0,t1=(np.interp(grid,x,v) for x,v in curves)
                    wt=fl*through*grid*half[:,None]*weights
                    support=(f1>1e-15)&(q1>1e-15)&(t0>1e-15)
                    lost=float(wt[~support].sum()/wt.sum())
                    if lost>1e-8:
                        raise ValueError(f"Missing photon support: {n} {lost:g}")
                    rfilter=np.divide(f0,f1,out=np.ones_like(f0),where=support)
                    rqe=np.divide(q0,q1,out=np.ones_like(q0),where=support)
                    rtime=np.divide(t1,t0,out=np.ones_like(t0),where=support)
                    mode_counts={}
                    for m,(f,q) in modes.items():
                        known=wt*(rfilter if f else 1)*(rqe if q else 1)
                        mode_counts[m]=(float(known.sum()),float((known*rtime).sum()))
                    trials.append(mode_counts)
                diff=max(abs(a/b-1) for m in modes for a,b in zip(trials[0][m],trials[1][m],strict=True))
                if diff>1e-8:
                    raise ValueError("Integration convergence failed")
                checks.append(dict(chip=chip,band=band,excludedPhotonWeight=lost,maxQuadratureDifference=diff))
                predictions[chip,band]=trials[1]

    mjds={r["file"]:r["mjd"] for r in base["transforms"]}
    indexes={(name[:6],r["band"]):name for r in base["transforms"] for name in (r["file"],)}
    if len(mjds)!=len(indexes) or len(mjds)!=24:
        raise ValueError("Each visit must have three unique frames")
    rows=[]
    max_replay=0
    for r in base["cases"]:
        a,b=r["color"].split("-")
        actual={}
        original={}
        for m in modes:
            v=[]
            static=[]
            for band in (a,b):
                t=mjds[indexes[r["visit"],band]]
                alpha=(t-epochs[0])/(epochs[1]-epochs[0])
                if not 0<=alpha<=1:
                    raise ValueError("Exposure falls outside first MJD bracket")
                q0,q1=predictions[r["chip"],band][m]
                v.append((1-alpha)*q0+alpha*q1)
                static.append(q0)
            original[m]=-2500*math.log10(static[0]/static[1])
            actual[m]=-2500*math.log10(v[0]/v[1])
        max_replay=max(max_replay,max(abs(original[m]-r["predictedMmag"][m]) for m in modes))
        rows.append(dict(visit=r["visit"],chip=r["chip"],radiusPx=r["radiusPx"],color=r["color"],
                         fixedResidualMmag=r["residualMmag"],epochResidualMmag={m:r["observedMmag"]-actual[m] for m in modes},
                         predictionDeltaMmag={m:actual[m]-original[m] for m in modes}))
    if max_replay>1e-6:
        raise ValueError(f"Reference prediction replay differs: {max_replay}")
    summary={}
    for radius in (5,10):
        for color in sorted({x["color"] for x in rows}):
            band_rows=[r for r in rows if (r["radiusPx"],r["color"])==(radius,color)]
            summary[f"{radius}px/{color}"]={m:dict(fixed=median(abs(r["fixedResidualMmag"][m]) for r in band_rows),
                                                  epoch=median(abs(r["epochResidualMmag"][m]) for r in band_rows))
                                            for m in modes}
    result=dict(protocolSha256=sha((root/"protocollo.json").read_bytes()),visits=base["visits"],checks=checks,rows=rows,
                summary=summary,maxOriginalPredictionReplayMmag=max_replay,
                maxEpochPredictionDeltaMmag=max(abs(v) for r in rows for v in r["predictionDeltaMmag"].values()),
                scientificClosures=0,nativeExecutions=0)
    freeze(out,result)
    print(json.dumps({k:result[k] for k in ("maxOriginalPredictionReplayMmag","maxEpochPredictionDeltaMmag","summary","checks")},
                     sort_keys=True),flush=True)
if __name__=="__main__":
    main()
