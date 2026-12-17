"""Measure paired contrast changes after a shared, nominal angular smoothing."""
from hashlib import sha256
import json
from pathlib import Path
import sys

runtime, archive, muse, hst, decam, gaia, output = map(Path, sys.argv[1:])

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw

src=archive/"verifica.py"
raw=pinned(src,"21a50e6574b61bf4e45b4a8268f1191af8f22ad9b0331019222e9db80c067571").decode()
prior=json.loads(pinned(archive/"riscontro.json",
                        "e6e8b7b4adb354a36df73c595b61f77a7f0519d2aa0b9aa41f6ea2412c3c97e0"))
head, a, remaining=raw.partition("\nhst_values={}")
loader, b, _=remaining.partition("\nrows=[]")
assert a and b
scope={"__file__":str(src)}
exec(compile(head,str(src),"exec"),scope)
np,u,SkyCoord=(scope[k] for k in ("np","u","SkyCoord"))
from scipy.ndimage import gaussian_filter
p=scope["p"]
step=p["gridArcsec"]
start,end=p["skyAnnulusArcsec"]
widths=(0,1.5,2.5,3.5)
axis=np.arange(-16,16+step/2,step)
xx,yy=np.meshgrid(axis,axis)
rad=np.hypot(xx,yy)
assert 16-end > max(widths)*4/np.sqrt(8*np.log(2))
sky=[]
clear=[]
for patch in scope["patches"]:
    center=SkyCoord(ra=patch["ra"]*u.deg,dec=patch["dec"]*u.deg)
    points=SkyCoord(lon=xx.ravel()*u.arcsec,lat=yy.ravel()*u.arcsec,
                    frame=center.skyoffset_frame()).icrs
    near=scope["gaia_coords"][scope["gaia_coords"].separation(center)<24*u.arcsec]
    assert len(near)
    _,sep,_=points.match_to_catalog_sky(near)
    sky.append(points)
    clear.append((sep.arcsec>=p["gaiaExclusionArcsec"]).reshape(rad.shape))
scope["sky_coords"]=sky
exec(compile(a+loader,str(src),"exec"),scope)
images={**scope["hst_values"],**scope["decam_values"]}

def smooth(image, valid, fwhm):
    if fwhm==0:
        return np.where(valid,image,np.nan)
    sigma=fwhm/(step*np.sqrt(8*np.log(2)))
    denominator=gaussian_filter(valid.astype(float),sigma,mode="constant")
    numerator=gaussian_filter(np.where(valid,image,0.),sigma,mode="constant")
    out=np.full(image.shape,np.nan)
    # A missing kernel contribution remains missing unless at least 75% of its mass is measured.
    interior=valid & (denominator>=.75)
    out[interior]=numerator[interior]/denominator[interior]
    return out

rows=[]
for i,patch in enumerate(scope["patches"]):
    maps={key:value[i].reshape(rad.shape) for key,value in images.items()}
    for fwhm in widths:
        blurred={key:smooth(value,clear[i]&np.isfinite(value),fwhm) for key,value in maps.items()}
        common=np.logical_and.reduce([np.isfinite(value) for value in blurred.values()])
        for r in p["radiiArcsec"]:
            ref=next(row for row in prior["rows"] if row["musePixel"]==patch["musePixel"] and row["radiusArcsec"]==r)
            ap,ring=rad<=r,(rad>=start)&(rad<=end)
            a,b=ap&common,ring&common
            support=[float(a.sum()/ap.sum()),float(b.sum()/ring.sum())]
            row=dict(pixel=patch["musePixel"],radius=r,nominalSmoothingFwhm=fwhm,support=support)
            rows.append(row)
            if fwhm==0:
                assert support==[ref["commonSignalFraction"],ref["commonAnnulusFraction"]]
            if min(support)<p["minimumCommonFraction"]:
                row["state"]="INSUFFICIENT_COMMON_SUPPORT"
                continue
            row["state"]="EVALUATED"
            for name,group in (("smoothed",blurred),("unblurredSameSupport",maps)):
                flux={key:float(np.mean(value[a])-np.median(value[b])) for key,value in group.items()}
                row[name]=flux
            if fwhm==0:
                assert row["smoothed"]==ref["backgroundSubtractedMean"]

with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_RESOLUTION_SENSITIVITY_V1",rows=rows,
                   baselineExactlyReplayed=True,minimumKernelSupport=.75,
                   psfMatchingPerformed=False,nativeExecutions=0),
              stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
