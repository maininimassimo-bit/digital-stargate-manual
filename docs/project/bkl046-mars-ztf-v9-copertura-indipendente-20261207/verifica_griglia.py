"""Compare the continuous field bound with an independent WCSLIB grid."""
import json
from hashlib import sha256
from pathlib import Path
import sys

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import astropy
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import astropy.units as u
import numpy as np
from verifica_copertura import STATIC,STATIC_SHA

static=STATIC.read_bytes()
assert sha256(static).hexdigest()==STATIC_SHA
records=json.loads(static)["fields"]
previous=json.loads((HERE/"riscontro.json").read_bytes())
data={}
for field in ("M20","Orion"):
    item=records[field]
    comparison=previous["fields"][field]
    raw=Path(item["inputFits"]).read_bytes()
    assert sha256(raw).hexdigest()==comparison["inputSha256"]
    from io import BytesIO
    with fits.open(BytesIO(raw),memmap=False) as image:
        header=image[0].header
        wcs=WCS(header)
        axis_x=np.linspace(.5,header["NAXIS1"]+.5,129)
        axis_y=np.linspace(.5,header["NAXIS2"]+.5,129)
        x,y=np.meshgrid(axis_x,axis_y)
        points=wcs.all_pix2world(np.column_stack((x.ravel(),y.ravel())),1)
    center=SkyCoord(*comparison["targetCenterDeg"],unit=u.deg,frame="icrs")
    observed=float(center.separation(SkyCoord(points[:,0],points[:,1],unit=u.deg,frame="icrs")).deg.max())
    assert len(points)==16641 and observed<comparison["fieldBoundDeg"]
    data[field]={"sampleCount":len(points),"maximumGridRadiusDeg":observed,
                 "continuousRadiusBoundDeg":comparison["fieldBoundDeg"]}
print(json.dumps(dict(astropyVersion=astropy.__version__,fields=data,nativeConsoleObserved=False,
    pixInsightStarted=False,admissionRequested=False)))
