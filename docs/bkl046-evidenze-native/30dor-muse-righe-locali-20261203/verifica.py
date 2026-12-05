"""Audit published MUSE line-fit maps against the reserved HST WCS footprint."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

runtime, archive, hst, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def checked(folder, row, name):
    path=folder/row[name]
    assert path.stat().st_size==row["bytes"]
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==row["sha256"]
    return path


def quantile(values):
    return [float(x) for x in np.quantile(values,[.05,.5,.95])]


entries=json.loads((archive/"ingressi.json").read_bytes())
files=[row for row in entries if row["name"].endswith(".fits")]
assert [row["name"].split("_")[1] for row in files]==["Ha6562.8","NII6583.45"]
maps=[]
for row in files:
    with fits.open(checked(archive,row,"name"),memmap=True) as hdus:
        assert len(hdus)==4 and hdus[0].data is None
        wcs=WCS(hdus[1].header).celestial
        assert wcs.has_celestial
        for ext in hdus[2:]:
            assert WCS(ext.header).celestial.wcs.compare(wcs.wcs, tolerance=1e-8)
        arrays=np.asarray([ext.data for ext in hdus[1:]],dtype=np.float64)
        assert arrays.shape==(3,650,650)
        meta=dict(primaryObject=hdus[0].header.get("OBJECT"),
                  firstImageObject=hdus[1].header.get("OBJECT"),allImageBunit=[h.header.get("BUNIT") for h in hdus[1:]],
                  firstImageCrval=[float(v) for v in wcs.wcs.crval])
        maps.append((wcs,arrays,meta))
wa,ha,meta_a=maps[0]
wn,ni,meta_n=maps[1]
assert wa.wcs.compare(wn.wcs,tolerance=1e-8)

rows=[]
for row in json.loads((hst/"ingressi.json").read_bytes()):
    with fits.open(checked(hst,row,"file"),memmap=True) as hdus:
        ext=next(ext for ext in hdus if ext.name=="SCI" and ext.header["CCDCHIP"]==2)
        header=ext.header
        x,y=np.meshgrid(np.linspace(.5,header["NAXIS1"]-1.5,32),np.linspace(.5,header["NAXIS2"]-1.5,32))
        sky=WCS(header,hdus).celestial.pixel_to_world(x.ravel(),y.ravel())
    mx,my=wa.world_to_pixel(sky)
    valid=np.isfinite(mx)&np.isfinite(my)
    ix,iy=np.rint(np.where(valid,mx,-1)).astype(int),np.rint(np.where(valid,my,-1)).astype(int)
    support=valid&(ix>=0)&(ix<ha.shape[2])&(iy>=0)&(iy<ha.shape[1])
    ha_roi,ni_roi=(data[:,iy[support],ix[support]] for data in (ha,ni))
    both=np.isfinite(ha_roi).all(axis=0)&np.isfinite(ni_roi).all(axis=0)
    for data in (ha_roi,ni_roi):
        both&=(data[0]>0)&(data[2]>0)
    assert both.any()
    a,n=ha_roi[:,both],ni_roi[:,both]
    rows.append(dict(hstId=row["root"],sampled=1024,insideMuseGrid=int(support.sum()),
                     bothPositiveFiniteFits=int(both.sum()),
                     haVelocityMapP05MedianP95=quantile(a[1]),n6583VelocityMapP05MedianP95=quantile(n[1]),
                     n6583ToHaIntensityPlaneRatioP05MedianP95=quantile(n[0]/a[0]),
                     n6583ToHaIfGaussianPeakTimesSigmaP05MedianP95=quantile(n[0]*n[2]/(a[0]*a[2]))))

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_MUSE_LOCAL_LINE_FITS_FOOTPRINT_V1",
         rows=rows,mapHeaders=dict(ha=meta_a,n6583=meta_n),sharedMapAcrossHstExposures=True,
         publicReleaseDocumentationUsedForHduInterpretation=True,
         fluxPlaneInterpretationConfirmed=False, velocityFrameConfirmed=False,
         noLineFitUncertaintyProvidedInTheseMaps=True, hstSciencePixelsExamined=False,
         photometricTransferQualified=False, nativeExecutions=0),
         stream,indent=2,sort_keys=True,allow_nan=False)
    stream.write("\n")

