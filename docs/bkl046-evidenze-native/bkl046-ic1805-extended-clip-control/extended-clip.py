
from hashlib import sha256
from pathlib import Path
import math,json,sys
from zipfile import ZipFile
import numpy as np

source=Path(sys.argv[1])
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="ef90a11766d42cadeb912c20554b50dd203c7e6687b765e0a711fc4380787bf4"
with ZipFile(source) as z:
    mosaic=z.read("mosaico-igaps-diagnostico-v2.fits")
    prior=json.loads(z.read("riscontro.json"))
assert sha256(mosaic).hexdigest()==prior["fitsSha256"]
def images(fits):
    i=0
    data={}
    while i<len(fits):
        cards={}
        end=False
        while not end:
            block=fits[i:i+2880]
            assert len(block)==2880
            i+=2880
            for offset in range(0,2880,80):
                card=block[offset:offset+80].decode("ascii"); key=card[:8].strip()
                if key=="END":
                    end=True
                    break
                if card[8:10]=="= ":
                    value=card[10:].strip()
                    cards[key]=value.split("'",2)[1].strip() if value.startswith("'") else value.split("/",1)[0].strip()
        assert cards["NAXIS"]=="2" and (cards["NAXIS1"],cards["NAXIS2"])==("1024","1024")
        assert int(cards.get("PCOUNT",0))==0 and int(cards.get("GCOUNT",1))==1
        fmt={"-32":">f4","8":">u1","16":">i2","32":">i4"}[cards["BITPIX"]]
        values=np.frombuffer(fits,dtype=fmt,count=1024**2,offset=i)
        scaled=values.reshape(1024,1024).astype(float)*float(cards.get("BSCALE",1))+float(cards.get("BZERO",0))
        data[cards.get("EXTNAME","PRIMARY")]=scaled
        i+=(values.nbytes+2879)//2880*2880
    return data
data=images(mosaic)
base=data["PRIMARY"]
guide0=data["OFFSET_TEST"]
count=data["SUPPORT"]
assert np.array_equal(np.isfinite(base),count>0) and np.array_equal(np.isfinite(guide0),count>0)
def block_median(a):
    return np.median(a.reshape(24,4,24,4).transpose(0,2,1,3),axis=(2,3))
eligible=[]
for y in range(0,1024-96+1,96):
    for x in range(0,1024-96+1,96):
        area=np.s_[y:y+96,x:x+96]
        if (count[area]>=3).all():
            truth=block_median(base[area])
            guide=block_median(guide0[area])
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
for span,y,x,truth,alternative in chosen:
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
            out.append(dict(originYX=[y,x],capQuantile=quantile,guideShiftBinnedPixels=displacement,
                            affected=int(mask.sum()),trainingPixels=int(allowed.sum()),
                            methods={name:score(data,truth,mask,span) for name,data in
                                     (("clippedOnly",clipped),("hard",hard),("featherOne",feather))}))
summary={}
for displacement in (0.,.25,.75):
    rows=[row for row in out if row["guideShiftBinnedPixels"]==displacement]
    summary[str(displacement)]={name:{metric:float(np.median([r["methods"][name][metric] for r in rows]))
                                     for metric in rows[0]["methods"][name]} for name in rows[0]["methods"]}
report=dict(schema="BKL046_IC1805_EXTENDED_CLIP_CONTROL_V1",mosaicSha256=sha256(mosaic).hexdigest(),
            eligibleTiles=len(eligible),scoredTiles=len(chosen),summary=summary,rows=out,
            extendedSignalScale="Median over 4x4 mosaic samples",guideIndependent=False,
            rawDetectorSaturationModeled=False,nativeRun=False,scientificClosures=0)
print(json.dumps(report,sort_keys=True,separators=(",",":")))

