"""Compare the OH-channel contrast on common celestial positions in the four A826 exposures."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import sys
import warnings

root,runtime,output=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS

warnings.filterwarnings("ignore",category=FITSFixedWarning)

def verify(path,expected):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=expected:
        raise ValueError(f"Different content: {path.name}")
    return content

inputs=root/"BKL046-30Dor-A826-proiezione-IFU24-20261204"
manifest_pin="8e0b180a690bb6c23cffc615c025a68b041ef84d0b18bb4050a072de77e04290"
proj_pin="0fee8aa9f97cdaf53d13e28d86b5679d877fa2c7659fc271166e3d1a5077cfa8"
manifest=json.loads(verify(inputs/"acquisizione.json",manifest_pin))
projection=json.loads(verify(inputs/"riscontro.json",proj_pin))
reference=root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits"
h_ref=fits.getheader(reference,"DATA")
if sha256(h_ref.tostring().encode("ascii")).hexdigest()!=projection["referenceDataHeaderSha256"]:
    raise ValueError("Frozen grid changed")
wref=WCS(h_ref).celestial
ny,nx=h_ref["NAXIS2"],h_ref["NAXIS1"]
yg,xg=np.indices((ny,nx))
sky=wref.pixel_to_world(xg,yg)
target=(xg>=222)&(xg<=226)&(yg>=286)&(yg<=290)
distance=np.hypot(xg-224,yg-288)*.2
sky_control=(distance>=10.)
if target.sum()!=25:
    raise ValueError("Frozen 25-spaxel patch changed")

def resample(px,py,data,var,mode):
    if mode=="nearest":
        terms=[(np.rint(px).astype(int),np.rint(py).astype(int),np.ones(px.shape))]
    else:
        x0=np.floor(px).astype(int)
        y0=np.floor(py).astype(int)
        dx,dy=px-x0,py-y0
        terms=[(x0,y0,(1-dx)*(1-dy)),(x0+1,y0,dx*(1-dy)),
               (x0,y0+1,(1-dx)*dy),(x0+1,y0+1,dx*dy)]
    valid=np.ones(px.shape,bool)
    result=np.zeros((5,*px.shape))
    for ix,iy,weight in terms:
        inside=(ix>=0)&(iy>=0)&(ix<data.shape[-1])&(iy<data.shape[-2])
        ix=np.clip(ix,0,data.shape[-1]-1)
        iy=np.clip(iy,0,data.shape[-2]-1)
        val=data[:,iy,ix]
        vari=var[:,iy,ix]
        good=inside&(np.isfinite(val)&np.isfinite(vari)&(vari>0)).all(axis=0)
        valid&=good|(weight<=1e-10)
        result+=np.where(good,val,0)*weight
    result[:,~valid]=np.nan
    return result,valid

cubes={mode:[] for mode in ("bilinear","nearest")}
grid=None
for record in manifest:
    raw=verify(inputs/record["name"],record["sha256"])
    with fits.open(BytesIO(raw),memmap=False) as file:
        h=file["DATA"].header
        hdr=file[0].header
        if hdr["PROV1"]!=record["raw"]+".fits" or hdr["ARCFILE"]!=record["id"]+".fits":
            raise ValueError("Wrong single-exposure provenance")
        data=file["DATA"].data.astype(float)
        var=file["STAT"].data.astype(float)
        waves=h["CRVAL3"]+(np.arange(len(data))+1-h["CRPIX3"])*h["CD3_3"]
        if len(waves)!=5 or h["CTYPE3"]!="AWAV" or abs(waves[2]-6568.74)>.01:
            raise ValueError("Expected five fixed air wavelength channels")
        if grid is None:
            grid=waves
        elif not np.array_equal(grid,waves):
            raise ValueError("Spectral samples differ")
        px,py=WCS(h).celestial.world_to_pixel(sky)
        for mode in cubes:
            cubes[mode].append(resample(px,py,data,var,mode))

def inner(mask,width):
    expanded=mask.copy()
    for _ in range(width):
        new=np.zeros_like(expanded)
        new[1:-1,1:-1]=(expanded[1:-1,1:-1]&expanded[:-2,1:-1]&expanded[2:,1:-1]&expanded[1:-1,:-2]&expanded[1:-1,2:])
        expanded=new
    return expanded

def summary(values):
    if not len(values):
        return dict(n=0)
    return dict(n=len(values),median=float(np.median(values)),
                q10=float(np.quantile(values,.1)),q90=float(np.quantile(values,.9)),
                negative=int(np.count_nonzero(values<0)))

def tiles(values,mask,side,offset):
    out=[]
    for y in range(offset,ny-side+1,side):
        for x in range(offset,nx-side+1,side):
            window=np.s_[y:y+side,x:x+side]
            selected=mask[window]
            if selected.sum()>=32:
                out.append(float(np.median(values[window][selected])))
    return summary(np.asarray(out))

def contrast(value,side):
    return value[2]-.5*(value[2-side]+value[2+side])

results={}
for mode, stack in cubes.items():
    images=np.array([data for data,_ in stack])
    footprint=np.array([valid for _,valid in stack])
    common=inner(footprint.all(axis=0),8)&sky_control
    # Field selection uses only side channels, excluding the OH central sample.
    mean_side=np.mean(images[:,[0,1,3,4]],axis=(0,1))
    gradient=np.maximum(abs(np.roll(mean_side,1,axis=0)-np.roll(mean_side,-1,axis=0)),
                        abs(np.roll(mean_side,1,axis=1)-np.roll(mean_side,-1,axis=1)))
    controls={}
    for q in (.25,.5):
        limit_s=float(np.quantile(mean_side[common],q))
        limit_g=float(np.quantile(gradient[common],q))
        mask=common&(mean_side<=limit_s)&(gradient<=limit_g)
        if mask.sum()<1000:
            raise ValueError("Too few independently selected field controls")
        controls[str(q)]=(mask,limit_s,limit_g)
    pairs=[]
    for i,j in combinations(range(4),2):
        difference=images[j]-images[i]
        matched_target=target&footprint[i]&footprint[j]
        comparison={}
        for side in (1,2):
            v=contrast(difference,side)
            comparison[str(side)]=dict(
                target=summary(v[matched_target]),
                controls={q:dict(pixel=summary(v[mask]),tile16=tiles(v,mask,16,0),
                                    tile16Shift8=tiles(v,mask,16,8),
                                    sideBrightnessCeiling=b,sideGradientCeiling=g)
                          for q,(mask,b,g) in controls.items()})
        pairs.append(dict(first=i+1,second=j+1,rawFirst=manifest[i]["raw"],rawSecond=manifest[j]["raw"],
                          contrast= comparison))
    results[mode]=dict(fullCommonGuardedFieldCount=int(common.sum()),pairs=pairs,
                       targetSupportByExposure=[int((target&f).sum()) for f in footprint])

report=dict(schema="BKL046_30DOR_A826_OH_REGISTERED_EXPOSURE_CONTRAST_V1",
            acquisitionSha256=manifest_pin,nominalProjectionSha256=proj_pin,
            airWavelengthSamples=grid.tolist(),referenceDataHeaderSha256=projection["referenceDataHeaderSha256"],
            definition="second minus first, central channel minus mean of symmetric side channels",
            targetCoordinatesZeroBased=[222,226,286,290],fieldDistanceArcsecMin=10.,
            fieldCenterExcludedFromSelection=True,matchedResults=results,
            signalCommonToAllExposuresIdentifiable=False,psfHomogenized=False,scienceCauseEstablished=False)
with output.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
