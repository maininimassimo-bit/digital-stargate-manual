from hashlib import sha256
from itertools import combinations
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json,math,sys

ARCHIVE="573fa11667da5501801d2d4cd92f3a7686e8069b4a37bd8c80acc759dc792e8e"
PRIOR="189c81558830fef860ed69339a1ee5abdc01811d2a0f5851a16c94abc351ea17"
REPORT="95f2a8a67a125f194eb1d85b71973f23c5e9f25fb6fe96044409836983b0ac0b"
MODES={"baseline":(False,False),"filterOnly":(True,False),"qeOnly":(False,True),"both":(True,True)}
URL="https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/wfc3/performance/throughputs/_documents/UVIS.zip"

def freeze(path,obj):
    content=(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=content:
            raise ValueError(f"Replay differs: {path.name}")
    else:
        with path.open("xb") as out:
            out.write(content)

def pin(path,expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"Fingerprint differs: {path.name}")
    return data

def main():
    root,previous,deps,out=map(Path,sys.argv[1:])
    sys.path.insert(0,str(deps))
    import numpy as np
    from astropy.io import fits
    from numpy.polynomial.legendre import leggauss

    def load(raw,field):
        with fits.open(BytesIO(raw),memmap=False) as f:
            table=f[1].data
            wave,val=(np.asarray(table[key],dtype=float) for key in ("WAVELENGTH",field))
            units=(f[1].columns["WAVELENGTH"].unit,f[1].columns[field].unit)
        if not np.isfinite([wave,val]).all() or np.any(np.diff(wave)<=0) or np.any(val<0):
            raise ValueError(f"Invalid {field} data")
        return (wave,val),units

    setup=json.loads(pin(previous/"protocollo.json",PRIOR))
    prior=json.loads(pin(previous/"riscontro.json",REPORT))
    if prior["protocolSha256"]!=PRIOR:
        raise ValueError("Historical report protocol differs")
    curves={}
    for name,digest in setup["sha256"].items():
        field="THROUGHPUT" if name.startswith("wfc3_") else "FLUX"
        curve,units=load(pin(previous/name,digest),field)
        expected=("ANGSTROMS","TRANSMISSION" if field=="THROUGHPUT" else "FLAM")
        if tuple(str(s).upper() for s in units)!=expected:
            raise ValueError(f"Historical units differ: {name}")
        curves[name]=curve
    members={}
    with ZipFile(BytesIO(pin(root/"UVIS.zip",ARCHIVE))) as archive:
        for chip in (1,2):
            for band in setup["filters"]:
                leaf=f"wfc3_uvis{chip}_{band}.fits"
                if archive.namelist().count(leaf)!=1:
                    raise ValueError(f"System band appears more than once: {leaf}")
                data=archive.read(leaf)
                curve,units=load(data,"THROUGHPUT")
                members[leaf]=sha256(data).hexdigest()
                curves[leaf]=curve
    lo,hi=setup["rangeAngstrom"]
    protocol=dict(schema="BKL046_WFC3_HISTORICAL_DELTAS_SYSTEM_WEIGHT_V1",axis="FILTER_COLOR/2",
                  officialSystemArchive=ARCHIVE,download=URL,referenceDate="2009-06-26",historicalProtocol=PRIOR,
                  historicalReport=REPORT,selectedFits=members,rangeAngstrom=[lo,hi],
                  quadratureOrders=[8,16],maximumRatioReplayDifference=1.e-8,
                  method="Fixed published system throughput times historical old/new filter and QE ratios. No identification of historical absolute system response.",
                  support="All factorial comparisons use identical support with positive 003 filter and QE. Report lost nominal photon weight.")
    freeze(root/"protocollo.json",protocol)

    def integrate(sed,system,f0,f1,q0,q1,degree):
        tables=(sed,system,f0,f1,q0,q1)
        if any(lo<x[0] or hi>x[-1] for x,_ in tables):
            raise ValueError("Domain is outside calibrated sampling")
        knots=np.unique(np.concatenate(([lo,hi],*[x[(x>lo)&(x<hi)] for x,y in tables])))
        dx=np.diff(knots)/2
        mid=(knots[1:]+knots[:-1])/2
        nodes,weights=leggauss(degree)
        grid=mid[:,None]+dx[:,None]*nodes
        values=[np.interp(grid,x,y) for x,y in tables]
        spectrum,response,f_old,f_new,q_old,q_new=values
        supported=(f_new>1e-15)&(q_new>1e-15)
        weight=grid*spectrum*response*dx[:,None]*weights
        def area(v):
            return float(np.sum(v))
        nominal=area(weight)
        use=np.where(supported,weight,0)
        ratios=[np.divide(a,b,out=np.zeros_like(a),where=supported) for a,b in ((f_old,f_new),(q_old,q_new))]
        exact={k:area(use*(1 if f else ratios[0])*(1 if q else ratios[1])) for k,(f,q) in MODES.items()}
        if min(exact.values())<=0 or nominal<=0:
            raise ValueError("Nonpositive photon integral")
        support_loss=area(np.where(supported,0,weight))/nominal
        return {k:v/exact["baseline"] for k,v in exact.items()},support_loss

    history={(x["sed"],x["detector"],x["color"]):x["shiftMillimag"] for x in prior["colors"]}
    modes={"filterOnly":"filterZeroPointOnly","qeOnly":"groundQeRecalibrationOnly","both":"bothRevisions"}
    rows=[]
    checks=[]
    for detector in setup["detectors"]:
        chip=int(detector[-1])
        for name in setup["spectra"]:
            by_band={}
            for band in setup["filters"]:
                curves_for_band=[curves[name],curves[f"wfc3_uvis{chip}_{band}.fits"]]
                curves_for_band.extend(curves[f"wfc3_uvis_{k}_{v}_syn.fits"] for k in (band,detector) for v in ("002","003"))
                a,mask_loss=integrate(*curves_for_band,8)
                b,replayed_loss=integrate(*curves_for_band,16)
                delta=max(abs(a[k]-b[k]) for k in MODES)
                if delta>protocol["maximumRatioReplayDifference"] or abs(mask_loss-replayed_loss)>1e-10:
                    raise ValueError("Quadrature convergence failed")
                by_band[band]=b
                checks.append(dict(detector=detector,spectrum=name,band=band,excludedPhotonFraction=mask_loss,
                                   maxQuadratureRelativeDifference=delta))
            for blue,red in combinations(setup["filters"],2):
                key=f"{blue}/{red}"
                current={m:-2500*math.log10(by_band[blue][m]/by_band[red][m]) for m in modes}
                old={m:history[name,detector,key][h] for m,h in modes.items()}
                rows.append(dict(detector=detector,spectrum=name,color=key,systemWeightedMmag=current,
                                 filterAndQeOnlyMmag=old,
                                 differenceMmag={m:current[m]-old[m] for m in modes}))
    summary={}
    for color in sorted({r["color"] for r in rows}):
        selected=[row for row in rows if row["color"]==color]
        summary[color]={}
        for m in modes:
            summary[color][m]={
                k:[min(r[k][m] for r in selected),max(r[k][m] for r in selected)]
                for k in ("systemWeightedMmag","differenceMmag")}
    result=dict(protocolSha256=sha256((root/"protocollo.json").read_bytes()).hexdigest(),
                summary=summary,rows=rows,checks=checks,
                maxExcludedPhotonFraction=max(r["excludedPhotonFraction"] for r in checks),
                maxQuadratureDifference=max(r["maxQuadratureRelativeDifference"] for r in checks),
                scientificClosures=0,nativeExecutions=0)
    freeze(out,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ("rows","checks")},sort_keys=True),flush=True)
if __name__=="__main__":
    main()
