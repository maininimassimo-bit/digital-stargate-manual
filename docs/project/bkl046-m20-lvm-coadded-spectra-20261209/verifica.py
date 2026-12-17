from hashlib import file_digest
import json,runpy,sys
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits

root=Path(sys.argv[1])
rest=(4861.36,6562.85,6583.45,6716.44,6730.82)
names=("Hbeta","Halpha","NII6583","SII6717","SII6731")
def ratios(f):
    b,a,n,s,t=f
    return dict(nitrogenToHalpha=float(n/a),sulfurToHalpha=float((s+t)/a),halphaToHbeta=float(a/b))
measure=runpy.run_path(str(root/'misura.py'))["local"]
with fits.open(root/'dap-mirror.fits',memmap=True) as hdus:
    table=hdus["PM_KEL"].data
    pt=hdus["PT"].data
    sky=SkyCoord(pt["ra"],pt["dec"],unit="deg")
    ids=np.asarray(pt["fiberid"]).copy()
    dap=[]
    for wl in rest:
        q=table[(table["model"]=="eline")&np.isclose(table["wl"],wl,rtol=0,atol=.025)]
        assert len(q)==len(pt) and np.array_equal(q["id"],pt["id"]),wl
        dap.append(np.column_stack([q["flux"],q["e_flux"]]))
    dap=np.stack(dap,axis=1)
    dap_valid=np.isfinite(dap).all(axis=(1,2))&(dap[:,:,1]>0).all(axis=1)
center=SkyCoord(270.675,-22.971666666666668,unit="deg")
x,y=[v.arcmin for v in center.spherical_offsets_to(sky)]
square=(np.abs(x)<=7.5)&(np.abs(y)<=7.5)
all_arms={}
with fits.open(root/'lvm15922.fits',memmap=True) as hdus:
    wave,flux,ivar,mask=(hdus[key].data for key in ("WAVE","FLUX","IVAR","MASK"))
    lookup={int(row["fiberid"]):j for j,row in enumerate(hdus["SLITMAP"].data)}
    order=np.array([lookup[int(fiber)] for fiber in ids])
    arms=[]
    valid_by_width=[]
    widths=(2.0,2.5,3.0)
    for wl in rest:
        k=np.flatnonzero(abs(wave-wl)<=8)
        f=np.asarray(flux[np.ix_(order,k)],dtype=float)
        iv=np.asarray(ivar[np.ix_(order,k)],dtype=float)
        m=mask[np.ix_(order,k)]
        delta=np.abs(wave[k]-wl)
        valid=np.isfinite(f)&np.isfinite(iv)&(iv>0)&(m==0)
        side=(delta>=4.5)&(delta<=7.5)
        subsets=[(side|(delta<=width)) for width in widths]
        valid_by_width.append([valid[:,use].all(axis=1) for use in subsets])
        arms.append((wave[k],f,iv,m,subsets))
    scores=np.array(valid_by_width).all(axis=0)
    for geom,scope in (("full",dap_valid),("square15arcmin",dap_valid&square)):
        all_arms[geom]={}
        common=scope&scores.all(axis=0)
        for width_index,width in enumerate(widths):
            sums_a,sums_b=[],[]
            for wl,(w,f,iv,m,support) in zip(rest,arms,strict=True):
                use=support[width_index]
                mp=np.ones(len(w),dtype=int)
                mp[use]=0
                total=np.zeros(len(w)); inv=np.zeros(len(w))
                total[use]=f[common][:,use].sum(axis=0)
                inv[use]=1/(1/iv[common][:,use]).sum(axis=0)
                coadd=measure(w,total,inv,mp,wl,width)
                assert coadd is not None
                sum_local=sum(measure(w,l,v,k,wl,width)["flux"]
                              for l,v,k in zip(f[common],iv[common],m[common],strict=True))
                sums_a.append(sum_local); sums_b.append(coadd["flux"])
            all_arms[geom][str(width)]=dict(fibers=int(common.sum()),sumOfFiberLines=ratios(sums_a),
                                            linesOnCoaddedSpectra=ratios(sums_b),pmKel=ratios(dap[common,:,0].sum(axis=0)))
assert all(row["fibers"]==1620 for row in all_arms["full"].values())
assert all(row["fibers"]==620 for row in all_arms["square15arcmin"].values())
pins={}
for name in ("dap-mirror.fits","lvm15922.fits","misura.py"):
    with (root/name).open("rb") as stream:
        pins[name]=file_digest(stream,"sha256").hexdigest()
print(json.dumps({"inputSha256":pins,"results":all_arms,"paperObservedFullPointing":ratios((100,397.338,145.697,49.362,36.813)),
                  "identicalFiberSetAcrossWidths":True,"absoluteFluxQualified":False,"exactFootprintMatchVerified":False,
                  "spectralCovarianceModeled":False,"nativeExecutions":0,"scientificClosures":0}))
