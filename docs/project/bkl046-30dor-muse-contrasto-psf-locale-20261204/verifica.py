"""Replay the frozen 25-spaxel H-alpha patch with observed Gaussian width differences."""
from hashlib import sha256
import json
from math import sqrt, log
from pathlib import Path
import sys

out, root, runtime, support=map(Path,sys.argv[1:])
sys.path[:0]=[str(runtime),str(support)]
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
from scipy.ndimage import gaussian_filter

pins={
"channels":"3d27fd2459ea2d82e3454b83b1213cf292d2a80e3cf93cc38b61b99250966846",
"short":"959be66f1a98c24d8bd3db059aa582e6ccf1827bf7d2cacc6007bfd72e3273d2",
"acquisition":"a515b5849f63efe30c099d5742453e6d931dcd6e0c16628b11c80bf98efd9e1a",
"widths":"c7e8c4c1158d5dd4b10762a79df02dac29764cf8a6e7fcac465c0c092b25f486",
}
def read(path,key):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return json.loads(data)

short_dir=root/"BKL046-30Dor-MUSE-ritagli-replica-20261203"
history=read(root/"BKL046-30Dor-MUSE-canali-Halpha-20261203"/"riscontro.json","channels")
target,=[r for r in history["rows"] if r["pixel"]==[224,288]]
original=read(short_dir/"riscontro.json","short")
manifest=read(short_dir/"acquisizione.json","acquisition")
pair,=[r for r in read(root/"BKL046-30Dor-MUSE-PSF-trasferimento-spettrale-20261204"/"riscontro.json","widths")["observations"]
       if r["labels"]==["A818","A785"]]
a826=root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits"
h_ref=fits.getheader(a826,"DATA")
header_pin=sha256(h_ref.tostring().encode("ascii")).hexdigest()
wcs_ref=WCS(h_ref).celestial
gx,gy=np.meshgrid(np.arange(222,227),np.arange(286,291))
sky=wcs_ref.pixel_to_world(gx.ravel(),gy.ravel())
reference_wave=np.asarray(target["wavelength"])
line_center=6562.80*(1+target["n6583VelocityKmS"]/299792.458)
dc=int(np.argmin(abs(reference_wave-6568.74)))

def open_cube(label):
    metadata,=[r for r in manifest if r["label"]==label]
    path=short_dir/metadata["leaf"]
    raw=path.read_bytes()
    if len(raw)!=metadata["bytes"] or sha256(raw).hexdigest()!=metadata["sha256"]:
        raise ValueError("Pinned cube differs")
    with fits.open(path,memmap=True) as hdus:
        image=hdus["DATA"]
        h=image.header
        w=WCS(h).celestial
        step=h["CD3_3"]
        wave=h["CRVAL3"]+(np.arange(image.shape[0])+1-h["CRPIX3"])*step
        channels=abs(wave-line_center)<=10
        z=image.data[channels].astype(float)
        var=hdus["STAT"].data[channels]
        keep=np.isfinite(z)&np.isfinite(var)&(var>0)
        x,y=np.rint(w.world_to_pixel(sky)).astype(int)
        if (len(set(zip(x,y)))!=25 or not np.allclose(reference_wave,wave[channels],rtol=0,atol=.015)
                or np.min(x)<0 or np.min(y)<0 or np.max(x)>=z.shape[2] or np.max(y)>=z.shape[1]):
            raise ValueError("Pinned grid cannot be replayed")
        pix=float(np.sqrt(np.prod(proj_plane_pixel_scales(w)))*3600)
        return z,keep,x,y,wave[channels],step,pix

def measure(cube,sigma=0.):
    z,keep,x,y,wavelength,step,_=cube
    if sigma>0:
        k=gaussian_filter(keep.astype(float),(0,sigma,sigma),mode="constant")
        v=gaussian_filter(np.where(keep,z,0.),(0,sigma,sigma),mode="constant")
        if float(np.min(k[:,y,x]))<.995:
            raise ValueError("Incomplete Gaussian support in the frozen patch")
        sample=v[:,y,x]/k[:,y,x]
        support=float(np.min(k[:,y,x]))
    else:
        if not keep[:,y,x].all():
            raise ValueError("Missing original spaxel")
        sample=z[:,y,x]
        support=1.
    dx=wavelength-line_center
    side=(abs(dx)>=6)&(abs(dx)<=10)
    basis=np.column_stack([np.ones(len(dx)),dx])
    residual=sample-basis@np.linalg.lstsq(basis[side],sample[side],rcond=None)[0]
    totals=residual.sum(axis=1)
    masks=(abs(dx)<=1.25, (abs(dx)>1.25)&(abs(dx)<=3.75))
    return dict(summedResidual=totals.tolist(),negativeAt6568_74=int((residual[dc]<0).sum()),
                coreWingIntegral=[float(totals[m].sum()*step) for m in masks],minimumSupport=support)

cubes={label:open_cube(label) for label in pair["labels"]}
base={label:measure(cube) for label,cube in cubes.items()}
for label,values in base.items():
    expected,=[r for r in original["rows"] if r["label"]==label]
    if (expected["distinctSpaxels"]!=25 or
            not np.allclose(values["summedResidual"],expected["summedResidual"],rtol=1e-10,atol=1e-6)
            or values["negativeAt6568_74"]!=expected["negativeAt6568_74"]):
        raise ValueError("Original H-alpha spectral replay differs")

def acceptable(m):
    return m["status"]=="accepted" and m["peakOverOuterMAD"]>=8

samples=[]
for row in pair["measurements"]:
    if row["focusDistanceArcsec"]>13 or not all(acceptable(row["estimates"][label][origin][band])
          for label in pair["labels"] for origin in ("0","1") for band in ("qc","mean")):
        continue
    for origin in ("0","1"):
        broad,narrow=(row["estimates"][label][origin]["mean"]["coreFwhmArcsec"] for label in pair["labels"])
        if broad<=narrow:
            raise ValueError("Expected Gaussian broadening changes direction")
        kernel=sqrt(broad*broad-narrow*narrow)
        sigma=kernel/(sqrt(8*log(2))*cubes["A785"][-1])
        values=measure(cubes["A785"],sigma)
        samples.append(dict(sourceQcIndex=row["indices"],pixelOrigin=origin,continuumWidthsArcsec=[broad,narrow],
                            kernelFwhmArcsec=kernel,sigmaSpaxels=sigma,**values))
if len(samples)!=6:
    raise ValueError("Expected three local continuum controls at both origins")
result=dict(schema="BKL046_30DOR_MUSE_HALPHA_LOCAL_PSF_SENSITIVITY_V1",pins=pins,
            referenceDataHeaderSha256=header_pin,verifiedUnsmoothedReplay=True,spaxels=25,base=base,
            scenarios=samples,gaussianContinuumWidthsUsedForSensitivityOnly=True,
            commonLinePSFQualified=False,scientificClosures=0,nativeExecutions=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
