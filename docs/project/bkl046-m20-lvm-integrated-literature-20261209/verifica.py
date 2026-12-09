from hashlib import file_digest
import json,runpy,sys
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
p=Path(sys.argv[1])
rest=(4861.36,6562.85,6583.45,6716.44,6730.82)
names=("Hbeta","Halpha","NII6583","SII6717","SII6731")
def ratios(f):
    b,a,n,s,t=f
    return dict(nitrogenToHalpha=float(n/a),sulfurToHalpha=float((s+t)/a),halphaToHbeta=float(a/b))
with fits.open(p/'dap-mirror.fits',memmap=True) as hdus:
    table=hdus["PM_KEL"].data
    pt=hdus["PT"].data
    ids=pt["fiberid"]
    pos=SkyCoord(pt["ra"],pt["dec"],unit="deg")
    columns=[]
    for wl in rest:
        q=table[(table["model"]=="eline")&np.isclose(table["wl"],wl,rtol=0,atol=.025)]
        assert len(q)==len(pt) and np.array_equal(q["id"],pt["id"]),wl
        columns.append(np.column_stack([q["flux"],q["e_flux"]]))
    a=np.stack(columns,axis=1)
center=SkyCoord(270.675,-22.971666666666668,unit="deg")
x,y=[v.arcmin for v in center.spherical_offsets_to(pos)]
rho=center.separation(pos).arcmin
quality=(np.isfinite(a).all(axis=(1,2)))&(a[:,:,1]>0).all(axis=1)
sel=(a[:,:,0]>=10*a[:,:,1]).all(axis=1)
dap={}
for geom,within in (("square15arcmin",(abs(x)<=7.5)&(abs(y)<=7.5)),("circle10arcmin",rho<=10),("fullTile",rho>=0)):
    dap[geom]={}
    for arm,q in (("allFinite",quality),("jointSnr10",quality&sel)):
        keep=within&q
        total=a[keep,:,0].sum(axis=0)
        dap[geom][arm]=dict(fibers=int(keep.sum()),ratios=ratios(total))
local=runpy.run_path(str(p/'misura.py'))["local"]
with fits.open(p/'lvm15922.fits',memmap=True) as hdus:
    wave,flux,ivar,mask=(hdus[key].data for key in ("WAVE","FLUX","IVAR","MASK"))
    sl=hdus["SLITMAP"].data
    fitids={int(row["fiberid"]):j for j,row in enumerate(sl)}
    windows=[np.flatnonzero(abs(wave-wl)<=8) for wl in rest]
    direct=[]
    for fiber in ids:
        j=fitids[int(fiber)]
        estimates=[local(wave[k],flux[j,k],ivar[j,k],mask[j,k],wl,2.5) for wl,k in zip(rest,windows,strict=True)]
        direct.append([v["flux"] for v in estimates] if all(v is not None for v in estimates) else [np.nan]*len(rest))
direct=np.asarray(direct)
both=quality&np.isfinite(direct).all(axis=1)
paper=ratios((100,397.338,145.697,49.362,36.813))
pins={}
for name in ("dap-mirror.fits","lvm15922.fits","misura.py"):
    with (p/name).open("rb") as stream:
        pins[name]=file_digest(stream,"sha256").hexdigest()
assert len(ids)==1754 and both.sum()==1630
print(json.dumps({"inputSha256":pins,"nativeExecutions":0,"scientificClosures":0,"deliveredFibers":len(ids),"paperObservedFullPointing":paper,"dr20":dap,
                  "dr20MatchedDirectAndDap":{"fibers":int(both.sum()),"direct":ratios(direct[both].sum(axis=0)),
                                            "pmkel":ratios(a[both,:,0].sum(axis=0))},
                  "exactFootprintMatchVerified":False,"absoluteFluxQualified":False}))
