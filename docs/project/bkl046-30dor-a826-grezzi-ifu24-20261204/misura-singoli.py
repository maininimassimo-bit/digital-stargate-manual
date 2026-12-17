"""Compare the frozen H-alpha patch in the four individual A826 datacubes."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

out, root, runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord,SkyOffsetFrame
from astropy.io import fits
from astropy.wcs import WCS

d=Path(__file__).parent
prior=root/"BKL046-30Dor-A826-origine-e-archivio-20261204"
parent=root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits"
pins={
   "detectorManifest":"3c2f34e1c4465b6d75f3b1ebde34932946fffc910320ba882c8488ee72b19406",
   "cubeManifest":"bf05d22e45f44461575c825dafc42e71c0ee66ed999c7809fc7e374155aa9b76",
   "historicalChannels":"3d27fd2459ea2d82e3454b83b1213cf292d2a80e3cf93cc38b61b99250966846",
   "pipeline":"c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39",
   "warningReport":"1ad1c9f83516c40831c067310ba06b50cadc6e2049c4617c1862ef5d0f0fe113",
}
def read(path,key):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return content

log=read(prior/"pipeline-A826.log","pipeline").decode()
warnings=json.loads(read(prior/"riscontro.json","warningReport"))["records"]["A826"]["warnings"]
detectors=json.loads(read(d/"acquisizione.json","detectorManifest"))["detectorFiles"]
manifest=json.loads(read(d/"cubi-singoli"/"acquisizione.json","cubeManifest"))
history=json.loads(read(root/"BKL046-30Dor-MUSE-canali-Halpha-20261203"/"riscontro.json","historicalChannels"))
target,=[r for r in history["rows"] if r["pixel"]==[224,288]]
reported={e["raw"]:e["pixels"] for e in warnings}
measured={r["expectedRaw"] for r in manifest}
if len(measured)!=4 or measured!={r["id"] for r in detectors} or len(reported)!=3:
    raise ValueError("Science exposure roster changed")

h=fits.getheader(parent,"DATA")
h0=fits.getheader(parent)
grid_x,grid_y=np.meshgrid(np.arange(222,227),np.arange(286,291))
points=WCS(h).celestial.pixel_to_world(grid_x.ravel(),grid_y.ravel())
anchor=SkyCoord(84.64284925734249,-69.10196717518609,unit="deg")
frame=SkyOffsetFrame(origin=anchor)
offsets=points.transform_to(frame)
center=6562.80*(1+target["n6583VelocityKmS"]/299792.458)
ref_wave=np.asarray(target["wavelength"])
channel=int(np.argmin(np.abs(ref_wave-6568.74)))
shifts=((0.,0.),(.08,0.),(-.08,0.),(0.,.08),(0.,-.08))

def measure(path):
    with fits.open(path,memmap=True) as f:
        h=f["DATA"].header
        if h["CTYPE3"]!="AWAV" or h["CUNIT3"].casefold()!="angstrom":
            raise ValueError("Unexpected spectral axis")
        zz,vv=f["DATA"].data,f["STAT"].data
        step=h["CD3_3"]
        wave=h["CRVAL3"]+(np.arange(zz.shape[0])+1-h["CRPIX3"])*step
        mask=abs(wave-center)<=10
        if not np.allclose(wave[mask],ref_wave,rtol=0,atol=.015):
            raise ValueError("Spectral samples differ")
        w=WCS(h).celestial
        results=[]
        for a,b in shifts:
            sky=SkyCoord(lon=offsets.lon.arcsec+a,lat=offsets.lat.arcsec+b,
                         frame=frame,unit="arcsec")
            ix,iy=np.rint(w.world_to_pixel(sky)).astype(int)
            if np.min(ix)<0 or np.min(iy)<0 or np.max(ix)>=zz.shape[2] or np.max(iy)>=zz.shape[1]:
                raise ValueError("Patch falls outside individual cube")
            science,variance=zz[mask][:,iy,ix],vv[mask][:,iy,ix]
            usable=(np.isfinite(science)&np.isfinite(variance)&(variance>0)).all(axis=0)
            _,unique=np.unique(np.column_stack([ix,iy]),axis=0,return_index=True)
            selected=np.sort(unique[usable[unique]])
            if not selected.size:
                results.append(dict(shiftArcsec=[a,b],distinctValidSpaxels=0,negativeAt6568_74=None,
                                    medianResidualAt6568_74=None,summedResidual=None))
                continue
            science=science[:,selected]
            dx=wave[mask]-center
            side=(abs(dx)>=6)&(abs(dx)<=10)
            basis=np.column_stack([np.ones(len(dx)),dx])
            residual=science-basis@np.linalg.lstsq(basis[side],science[side],rcond=None)[0]
            levels=residual[channel]
            results.append(dict(shiftArcsec=[a,b],distinctValidSpaxels=int(selected.size),negativeAt6568_74=int((levels<0).sum()),
                                medianResidualAt6568_74=float(np.median(levels)),
                                summedResidual=residual.sum(axis=1).tolist()))
        return results

combined=measure(parent)
if not np.allclose(combined[0]["summedResidual"],target["summedResidual"],rtol=1e-10,atol=1e-6):
    raise ValueError("Combined cube frozen patch replay differs")
rows=[]
for i,row in enumerate(manifest,1):
    raw=row["expectedRaw"]
    path=d/"cubi-singoli"/row["name"]
    data=path.read_bytes()
    if len(data)!=row["bytes"] or sha256(data).hexdigest()!=row["sha256"] or h0[f"DCARC{i}"]!=row["id"]:
        raise ValueError("Pinned individual cube differs")
    match=re.findall(r"\["+re.escape(raw)+r"_pst\.rblog\][^\n]*Correcting data for barycentric radial velocity of ([-0-9.]+) km/s",log)
    if len(match)!=1:
        raise ValueError("Individual barycentric correction missing from pinned log")
    results=measure(path)
    rows.append(dict(cube=row["id"],raw=raw,barycentricCorrectionKmS=float(match[0]),
                     qcSaturationWarningPixels=reported.get(raw),measures=results))
result=dict(schema="BKL046_30DOR_A826_INDIVIDUAL_CUBES_V1",pins=pins,spaxels=25,wavelengthAngstrom=float(ref_wave[channel]),
            individualRows=rows,combined=combined,ifuToVoxelMappingEstablished=False,
            saturationCauseEstablished=False,nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)


