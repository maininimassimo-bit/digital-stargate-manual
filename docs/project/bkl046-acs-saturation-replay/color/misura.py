"""Compare the saturated ACS numerator against synthetic broad/narrow color."""
import ast
from collections import defaultdict
import hashlib
from pathlib import Path
import sys
import json

deps, historical, source, pam_path, bandpasses, protocol, output=map(Path,sys.argv[1:])
sys.path.insert(0,str(deps))
import numpy as np
import astropy
import astropy.units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.io.votable import parse_single_table
from astropy.wcs import WCS

assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")


def verified(path,pin):
    with path.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==pin,path
    return path


raw=protocol.read_bytes()
plan=json.loads(raw)
cfg=json.loads(verified(historical/"protocollo.json",plan["historicalProtocol"]).read_bytes())
prior=json.loads(verified(historical/"riscontro.json",plan["historicalReport"]).read_bytes())
capture=json.loads(verified(source/"riscontro.json",cfg["priorSha256"]).read_bytes())
code=verified(historical/"verifica.py",plan["historicalCode"]).read_bytes()
names={"cut","study","measurements"}
nodes=[n for n in ast.parse(code).body if isinstance(n,ast.FunctionDef) and n.name in names]
assert {n.name for n in nodes}==names
exec(compile(ast.Module(body=nodes,type_ignores=[]),"pinned_acs_three_band.py","exec"),globals())
pam=fits.getdata(verified(pam_path,cfg["pamSha256"]))
target=SkyCoord(*cfg["sourceRaDec"],unit="deg")
observations=[]
reference_rows={row["obs"]:row for row in prior["rows"]}
for rec in capture["exposures"]:
    path=verified(source/(rec["obsId"]+"_flt.fits"),rec["sha256"])
    row=study(path,rec,target,pam,cfg|{"skyPx":[35,55]})
    for key in ("centerXY","centerDQ","separationArcsec","photflam"):
        assert row[key]==reference_rows[rec["obsId"]][key]
    observations.append(row)

curves={}
for band,pin in plan["bandpass"].items():
    table=parse_single_table(str(verified(bandpasses/(band+".vot"),pin))).to_table()
    lam=np.asarray(table["Wavelength"],dtype=float)
    tr=np.asarray(table["Transmission"],dtype=float)
    assert np.all(np.diff(lam)>0) and np.all(tr>=0) and np.all(np.isfinite(tr))
    curves[band]=(lam,tr)

synthetic={}
for name,pin in plan["spectra"].items():
    with fits.open(verified(protocol.parent/name,pin),memmap=False) as stack:
        spectra=stack[1]
        lam=np.asarray(spectra.data["WAVELENGTH"],dtype=float)
        flux=np.asarray(spectra.data["FLUX"],dtype=float)
        assert spectra.columns["WAVELENGTH"].unit.lower() in ("angstrom","angstroms")
        assert spectra.columns["FLUX"].unit.lower()=="flam"
    assert np.all(np.diff(lam)>0)
    means={}
    for band,(x,t) in curves.items():
        assert lam[0]<=x[0]<=x[-1]<=lam[-1]
        combined=np.union1d(x,lam[(lam>=x[0])&(lam<=x[-1])])
        def mean(coords,response):
            signal=np.interp(coords,lam,flux)
            assert np.all(np.isfinite(signal)) and np.all(signal>0)
            return float(np.trapezoid(signal*response*coords,coords)/np.trapezoid(response*coords,coords))
        f=mean(combined,np.interp(combined,x,t))
        coarse=mean(x,t)
        means[band]=dict(meanFlam=f,responseGridDifferencePct=100*(coarse/f-1))
    synthetic[name]=means

radius=np.arange(-55,56)
r=np.hypot(radius[:,None],radius)
circle=r<=20
summary=[]
for inner,outer in ((35,48),(42,55)):
    gather=defaultdict(list)
    for row in observations:
        q=row["quality"]
        valid=row["valid"]
        sat=(q&256)!=0
        assert not ((q & 2048)!=0).any()
        assert bool(sat.any())==(row["band"]=="F606W") and not sat[~circle].any()
        retained=np.isin(q,[0,64,256,320]) & np.isfinite(row["stamp"])
        sky=valid&(r>=inner)&(r<=outer)
        assert sky.sum()>100
        level=np.median(row["stamp"][sky])
        data=row["stamp"]-level
        for label,mask in (("retainFullWell",retained),("excludeFullWell",valid)):
            rate=float(data[mask&circle].sum())/row["time"]
            e=plan["encircledEnergy20"][row["band"]]
            gather[row["band"],label].append(dict(exposure=row["obs"],rate=rate,fullWellPixels=int(sat.sum()),
                pixels=int((mask&circle).sum()),fLambda=rate*row["photflam"]/e))
    for numerator in ("F606W","F658N"):
        for mode in ("retainFullWell","excludeFullWell"):
            lhs=gather[numerator,mode]
            rhs=gather["F660N",mode]
            observed=float(np.mean([k["fLambda"] for k in lhs])/np.mean([k["fLambda"] for k in rhs]))
            predictions={k:v[numerator]["meanFlam"]/v["F660N"]["meanFlam"] for k,v in synthetic.items()}
            summary.append(dict(numerator=numerator,denominator="F660N",sky=[inner,outer],mode=mode,
                observed=observed,synthetic=predictions,deviationPct={k:100*(observed/v-1) for k,v in predictions.items()},
                numeratorRows=lhs,denominatorRows=rhs))

report=dict(schema=plan["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),
            historicalCentersVerified=len(observations),bandMeans=synthetic,summary=summary,
            scientificClosures=0,nativeExecutions=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
    f.write("\n")
print(json.dumps([{k:r[k] for k in ("numerator","sky","mode","observed","deviationPct")} for r in summary]))
