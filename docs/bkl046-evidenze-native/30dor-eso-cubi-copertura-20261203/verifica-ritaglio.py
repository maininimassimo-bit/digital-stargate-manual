from hashlib import sha256
import json
from pathlib import Path
import sys
root,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units as u
from astropy.io import fits
from astropy.wcs import WCS

expected="7c13cc61bf11da7f17a5e29cde4841b17c8f9e96e2c95c2e8b1a9297941730de"
file=root/"C450-cutout.fits"
if sha256(file.read_bytes()).hexdigest()!=expected:
    raise ValueError("Different materialized cutout")
center=SkyCoord(ra=84.64284925734249*u.deg,dec=-69.10196717518609*u.deg)
axis=np.arange(-8,8.125,.25)
x,y=[v.ravel() for v in np.meshgrid(axis,axis)]
rad=np.hypot(x,y)
sky=SkyCoord(lon=x*u.arcsec,lat=y*u.arcsec,frame=center.skyoffset_frame()).icrs
with fits.open(file,checksum=True) as hdus:
    data,stat=hdus["DATA"],hdus["STAT"]
    p,h=hdus[0].header,data.header
    if (p["INSTRUME"],p["PROG_ID"],p["SPECSYS"],h["CTYPE3"],h["CUNIT3"])!=("MUSE","60.A-9351(A)","BARYCENT","AWAV","Angstrom") or data.shape!=stat.shape:
        raise ValueError("Wrong ESO product")
    wavelength=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*h["CD3_3"]
    include=(wavelength>=6540)&(wavelength<=6600)
    if wavelength.min()>6540 or wavelength.max()<6600 or not np.any(include):
        raise ValueError("Wrong spectral cutout range")
    px,py=WCS(h).celestial.world_to_pixel(sky)
    finite=np.isfinite(px)&np.isfinite(py)
    ix=np.rint(np.where(finite,px,-1)).astype(int)
    iy=np.rint(np.where(finite,py,-1)).astype(int)
    index=np.flatnonzero(finite&(ix>=0)&(iy>=0)&(ix<data.shape[2])&(iy<data.shape[1]))
    science=data.data[include][:,iy[index],ix[index]]
    variance=stat.data[include][:,iy[index],ix[index]]
    local=(np.isfinite(science)&np.isfinite(variance)&(variance>0)).all(axis=0)
    coverage=np.zeros(len(rad),dtype=bool)
    coverage[index[local]]=True
    result=dict(schema="BKL046_30DOR_C450_VERIFIED_CUTOUT_V1",cutoutSha256=expected,shape=list(data.shape),
                minimumWavelengthAngstrom=float(wavelength.min()),maximumWavelengthAngstrom=float(wavelength.max()),
                coverage=[float((coverage&m).sum()/m.sum()) for m in (rad<=3,rad<=5,(rad>=6)&(rad<=8))],
                commonMaskWithPriorA826Applied=False,nativeExecutions=0)
(root/"cutout-verificato.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print(json.dumps(result))
