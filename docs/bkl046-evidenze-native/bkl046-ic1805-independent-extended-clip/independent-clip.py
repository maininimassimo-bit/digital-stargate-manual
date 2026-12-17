
from hashlib import sha256
from pathlib import Path
import math,json,sys
from zipfile import ZipFile
source,runtime,inputs,confmaps=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
# Use the same frozen FITS and WCS implementation as the IGAPS source dossier.
import numpy as np
import astropy
from astropy.io import fits
from astropy.wcs import WCS
from io import BytesIO
import warnings
warnings.filterwarnings("ignore",category=RuntimeWarning)
assert (np.__version__,astropy.__version__)==("2.3.5","7.2.0")
def pinned(path,want):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==want,path
    return raw
raw=pinned(source,"ef90a11766d42cadeb912c20554b50dd203c7e6687b765e0a711fc4380787bf4")
with ZipFile(source) as z:
    mosaic=z.read("mosaico-igaps-diagnostico-v2.fits")
    prior=json.loads(z.read("riscontro.json"))
assert sha256(mosaic).hexdigest()==prior["fitsSha256"]
with fits.open(BytesIO(mosaic),checksum=True) as hdus:
    target=WCS(hdus[0].header,naxis=2)
yy,xx=np.mgrid[0:1024,0:1024]
world=target.pixel_to_world_values(xx,yy)
files=[
 ("2003","r373929-2.fits.fz","f79a9e3a203da91650a1009ff75ae23f7826ec55f94969fc20ff7bc26e298e1b",
  "iphas_nov2003__r_214_iphas_nov2003_cpm.fit.fz","0fb90ad65e9f32dff8e7045eee0d99e8837dff7890a8b274caf463bbd2660949"),
 ("2013","r1027138-2.fits.fz","43ce8422485034c628bdd284d22326101e6d7a2afeb451878b571dba10e928ff",
  "iphas_nov2013__r_conf.fit.fz","cf51c1b83a634f5d7247dd86dd0b2e7b6bd68bbaa8968578164d0c7dca27102a")
]
sources={}
for epoch,name,pin,conf,conf_pin in files:
    frame=pinned(inputs/name,pin)
    quality=pinned(confmaps/conf,conf_pin)
    with fits.open(BytesIO(frame),memmap=False) as image, fits.open(BytesIO(quality),memmap=False) as mask:
        science,=[h for h in image if h.is_image and h.header.get("NAXIS")==2]
        hdr=science.header
        q=mask[2]
        assert int(hdr["IMAGEID"])==2 and str(hdr["WFFBAND"]).strip()=="r" and hdr["FLUXCAL"]=="IGAPS-UNIFORM"
        assert hdr["CCDNAME"]==q.header["CCDNAME"] and science.shape==q.shape
        w=WCS(hdr,naxis=2)
        sx,sy=w.world_to_pixel_values(*world)
        h,width=science.shape
        ok=np.isfinite(sx)&np.isfinite(sy)&(sx>=1)&(sy>=1)&(sx<width-2)&(sy<h-2)
        x=np.floor(np.where(ok,sx,0)).astype(np.int32)
        y=np.floor(np.where(ok,sy,0)).astype(np.int32)
        wx=np.where(ok,sx-x,0)
        wy=np.where(ok,sy-y,0)
        value=np.zeros(ok.shape)
        for dx,dy,weight in [(0,0,(1-wx)*(1-wy)),(1,0,wx*(1-wy)),(0,1,(1-wx)*wy),(1,1,wx*wy)]:
            v=science.data[y+dy,x+dx]
            good=(q.data[y+dy,x+dx]>=80)&np.isfinite(v)&(v<.8*hdr["SATURATE"])
            ok &= good
            value+=weight*np.where(good,v,0)
        value*=10**(-.4*(hdr["PHOTZP"]-25))
        sources[epoch]=np.where(ok,value,np.nan)
base=sources["2003"]
guide0=sources["2013"]
count=np.isfinite(base)&np.isfinite(guide0)
def block_median(a):
    return np.nanmedian(a.reshape(24,4,24,4).transpose(0,2,1,3),axis=(2,3))
eligible=[]
for y in range(0,1024-96+1,96):
    for x in range(0,1024-96+1,96):
        area=np.s_[y:y+96,x:x+96]
        common=count[area]
        bin_support=common.reshape(24,4,24,4).sum(axis=(1,3))
        if (bin_support>=12).all():
            truth=block_median(np.where(common,base[area],np.nan))
            guide=block_median(np.where(common,guide0[area],np.nan))
            span=float(np.quantile(truth,.90)-np.quantile(truth,.10))
            if span>0:
                eligible.append((span,y,x,truth,guide))
assert len(eligible)>=4,len(eligible)
ordered=sorted(eligible,key=lambda a:a[:3])
chosen=[ordered[i] for i in np.rint(np.linspace(0,len(ordered)-1,min(len(ordered),8))).astype(int)]
yy,xx=np.mgrid[0:24,0:24]
interior=(xx>=2)&(xx<22)&(yy>=2)&(yy<22)
train=((xx//4+yy//4)%2)==0
def expand(mask):
    return mask|np.roll(mask,1,0)|np.roll(mask,-1,0)|np.roll(mask,1,1)|np.roll(mask,-1,1)
def shift(image,x_shift):
    return image*(1-x_shift)+np.roll(image,1,1)*x_shift
def score(out,truth,mask,span):
    error=out-truth
    gx=np.diff(error,axis=1)
    gy=np.diff(error,axis=0)
    # Differences across the known boundary. Both ends must be scored pixels.
    bx=(mask[:,1:]!=mask[:,:-1])&interior[:,1:]&interior[:,:-1]
    by=(mask[1:]!=mask[:-1])&interior[1:]&interior[:-1]
    edge=np.r_[gx[bx],gy[by]]
    return dict(patchRmsRelativeToSpan=float(np.sqrt(np.mean(error[interior]**2))/span),
                clippedRmsRelativeToSpan=float(np.sqrt(np.mean(error[mask]**2))/span),
                boundaryGradientRmsRelativeToSpan=float(np.sqrt(np.mean(edge**2))/span),
                sumErrorClippedRelativeToSpan=float(error[mask].mean()/span))
out=[]
for span,y,x,first,second in chosen:
 for epoch,truth,alternative in (("2003",first,second),("2013",second,first)):
    span=float(np.quantile(truth,.90)-np.quantile(truth,.10))
    assert span>0
    for quantile in (.80,.95):
        cap=float(np.quantile(truth[interior],quantile))
        mask=(truth>cap)&interior
        assert np.any(mask)
        clipped=np.where(mask,cap,truth)
        for displacement in (0.,.25,.75):
            shifted=shift(alternative,displacement)
            allowed=interior&train&~expand(mask)
            assert np.count_nonzero(allowed)>40
            matrix=np.column_stack([np.ones(allowed.sum()),shifted[allowed]])
            beta,*_=np.linalg.lstsq(matrix,truth[allowed],rcond=None)
            match=beta[0]+beta[1]*shifted
            hard=np.where(mask,match,clipped)
            boundary=mask&expand(~mask)
            feather=np.where(boundary,.5*(match+clipped),hard)
            out.append(dict(targetEpoch=epoch,originYX=[y,x],capQuantile=quantile,guideShiftBinnedPixels=displacement,
                            affected=int(mask.sum()),trainingPixels=int(allowed.sum()),
                            methods={name:score(data,truth,mask,span) for name,data in
                                     (("clippedOnly",clipped),("hard",hard),("featherOne",feather))}))
summary={}
for displacement in (0.,.25,.75):
    rows=[row for row in out if row["guideShiftBinnedPixels"]==displacement]
    summary[str(displacement)]={name:{metric:float(np.median([r["methods"][name][metric] for r in rows]))
                                     for metric in rows[0]["methods"][name]} for name in rows[0]["methods"]}
per_direction={}
for epoch in ("2003","2013"):
    comparisons=[r for r in out if r["targetEpoch"]==epoch and r["guideShiftBinnedPixels"]==0]
    per_direction[epoch]=dict(scored=len(comparisons),hardImprovesBoundary=sum(
        r["methods"]["hard"]["boundaryGradientRmsRelativeToSpan"]<r["methods"]["clippedOnly"]["boundaryGradientRmsRelativeToSpan"]
        for r in comparisons),featherImprovesBoundary=sum(
        r["methods"]["featherOne"]["boundaryGradientRmsRelativeToSpan"]<r["methods"]["clippedOnly"]["boundaryGradientRmsRelativeToSpan"]
        for r in comparisons))
report=dict(schema="BKL046_IC1805_INDEPENDENT_R_BAND_EXTENDED_CLIP_V1",mosaicSha256=sha256(mosaic).hexdigest(),
            eligibleTiles=len(eligible),scoredTiles=len(chosen),summary=summary,rows=out,perTargetDirection=per_direction,inputFrames=[row[1:3] for row in files],confidenceMaps=[row[3:] for row in files],
            extendedSignalScale="Median over 4x4 with at least twelve common samples",guideIndependent=True,
            rawDetectorSaturationModeled=False,nativeRun=False,scientificClosures=0)
print(json.dumps(report,sort_keys=True,separators=(",",":")))

