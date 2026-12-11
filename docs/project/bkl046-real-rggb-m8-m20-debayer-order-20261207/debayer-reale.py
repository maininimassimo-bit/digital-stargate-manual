"""Compare direct and debayer-first photometry on retained real RGGB mosaics."""
import json
from hashlib import file_digest,sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits

ZIP_PIN="7285425ff3667612296a78307ab813b6d1d419aa35f73e46dd1b096a6b54b910"
INDEX_PIN="e794f06fdd0cbdf735e36acf52a45526711daa7de96c960da3965a058e8e37a1"
SIZE=48
DX=.5
LIMIT=14.
DROP=.8
HALF=DROP/2
OUT=np.arange(-LIMIT+DX/2,LIMIT,DX)
N=len(OUT)
GY,GX=np.meshgrid(OUT,OUT,indexing="ij")
R2=GX**2+GY**2
AP=R2<=6**2
RING=(R2>=9**2)&(R2<12**2)
Y,X=np.indices((SIZE,SIZE))
CFA=np.array(list("RGGB"))[2*(Y%2)+(X%2)]
WEIGHTS=np.outer([1,2,1],[1,2,1])
CHANNELS="RGB"
MODES=("directCfa","debayerFirst")
MODELED=("narrow","broad")
MODEL_WIDTH=(.95,1.8)
SUBPIXELS=(np.arange(4)+.5)/4-.5

def pinned(archive,path,expected):
    raw=archive.read(path)
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path}: wrong bytes")
    return raw

def source(x,y,width):
    dx=(x[...,None]+SUBPIXELS)/width
    dy=(y[...,None]+SUBPIXELS)/width
    return 200*np.exp(-.5*dx**2).mean(axis=-1)*np.exp(-.5*dy**2).mean(axis=-1)

def sampled_native(raw,valid,ch,mode):
    if mode=="directCfa":
        return raw,valid&(CFA==ch)
    hits=CFA==ch
    accum=np.zeros((raw.shape[0],SIZE-2,SIZE-2))
    got=np.zeros((SIZE-2,SIZE-2))
    ideal=np.zeros_like(got)
    for iy in range(3):
        for ix in range(3):
            s=(slice(iy,iy+SIZE-2),slice(ix,ix+SIZE-2))
            expected=WEIGHTS[iy,ix]*hits[s]
            take=expected*valid[s]
            ideal+=expected
            got+=take
            accum+=raw[:,s[0],s[1]]*take
    inner=np.s_[1:-1,1:-1]
    obs=hits[inner]
    ok=np.zeros_like(valid)
    ok[inner]=valid[inner]&(obs|((got>=ideal)&(got>0)))
    result=np.zeros_like(raw)
    interp=np.divide(accum,got,out=np.zeros_like(accum),where=got>0)
    result[:,1:-1,1:-1]=np.where(obs,raw[:,1:-1,1:-1],interp)
    return result,ok

def geometry(x,y):
    # Sparse overlaps of a square detector drop on the half-pixel output grid.
    x,y=x.ravel(),y.ravel()
    ix=np.floor((x-HALF+LIMIT)/DX).astype(int)
    iy=np.floor((y-HALF+LIMIT)/DX).astype(int)
    taps=[]
    for a in range(3):
        for b in range(3):
            u,v=ix+a,iy+b
            keep=(u>=0)&(u<N)&(v>=0)&(v<N)
            lu=-LIMIT+DX*u
            lv=-LIMIT+DX*v
            wx=np.maximum(0,np.minimum(x+HALF,lu+DX)-np.maximum(x-HALF,lu))
            wy=np.maximum(0,np.minimum(y+HALF,lv+DX)-np.maximum(y-HALF,lv))
            idx=np.flatnonzero(keep&(wx>0)&(wy>0))
            taps.append((idx,N*v[idx]+u[idx],wx[idx]*wy[idx]))
    return taps

def deposit(raw,valid,taps):
    validity=valid.ravel()
    count=np.zeros(N*N)
    levels=np.zeros((len(raw),N*N))
    flat=raw.reshape(len(raw),-1)
    for idx,where,w in taps:
        use=validity[idx]
        idx,where,w=idx[use],where[use],w[use]
        np.add.at(count,where,w)
        for out,plane in zip(levels,flat,strict=True):
            np.add.at(out,where,w*plane[idx])
    return np.vstack([count,levels]).reshape((-1,N,N))

def measure(values,common):
    core=AP&common
    rim=RING&common
    if core.sum()<.95*AP.sum() or rim.sum()<.95*RING.sum():
        return None
    xy=lambda take:np.column_stack([np.ones(take.sum()),GX[take],GY[take]])
    cols=xy(rim)
    parameters=np.linalg.lstsq(cols,values[:,rim].T,rcond=None)[0]
    return np.sum(values[:,core]-(xy(core)@parameters).T,axis=1)*DX**2

def read_stamp(archive,entry,files,cal):
    file=entry["files"][cal]
    with fits.open(BytesIO(pinned(archive,file,files[file])),checksum=True) as f:
        f.verify("exception")
        if f[0].verify_checksum()!=1 or f[0].verify_datasum()!=1:
            raise ValueError(f"{file}: FITS checksum differs")
        image=f[0].data.astype(float)*262144-65536
    if image.shape!=(SIZE,SIZE) or not np.isfinite(image).all():
        raise ValueError("Unexpected CFA stamp")
    valid=np.unpackbits(np.frombuffer(bytes.fromhex(entry["validMaskBitsLE"]),dtype=np.uint8),
                        bitorder="little").reshape((SIZE,SIZE)).astype(bool)
    if valid.sum()!=entry["validSamples"] or any(a%2 for a in entry["cropOriginXY"]):
        raise ValueError("Mask or RGGB phase differs")
    return image,valid

def experiment(archive,manifest,entries):
    inverse=[np.linalg.inv(np.asarray(row["referenceToFrameAffine"]["mosaic"])) for row in entries]
    reference_xy=[(m@[*row["centerXY"],1])[:2] for m,row in zip(inverse,entries,strict=True)]
    center=np.median(reference_xy,axis=0)
    sums={(cal,half,ch,mode):np.zeros((4,N,N)) for cal in "AB" for half in (0,1)
          for ch in CHANNELS for mode in MODES}
    for i,(entry,m) in enumerate(zip(entries,inverse,strict=True)):
        c=m@np.stack([X.ravel(),Y.ravel(),np.ones(SIZE**2)])
        x,y=(c[:2].reshape((2,SIZE,SIZE))-center[:,None,None])
        taps=geometry(x,y)
        injection=[source(x,y,width) for width in MODEL_WIDTH]
        for cal in "AB":
            data,valid=read_stamp(archive,entry,manifest["files"],cal)
            raw=np.stack([data,*injection])
            for ch in CHANNELS:
                for mode in MODES:
                    active,mask=sampled_native(raw,valid,ch,mode)
                    sums[cal,entry["half"],ch,mode]+=deposit(active,mask,taps)
    report={}
    for cal in "AB":
        report[cal]={}
        for ch in CHANNELS:
            packed={(half,mode):sums[cal,half,ch,mode] for half in (0,1) for mode in MODES}
            common=np.logical_and.reduce([stack[0]>1e-8 for stack in packed.values()])
            values={}
            model_ideal=measure(np.stack([source(GX,GY,w) for w in MODEL_WIDTH]),common)
            if model_ideal is None:
                report[cal][ch]=dict(state="INSUFFICIENT_SHARED_APERTURE")
                continue
            for (half,mode),planes in packed.items():
                out=np.divide(planes[1:],planes[:1],out=np.zeros_like(planes[1:]),where=planes[:1]>1e-8)
                real,*transfer=measure(out,common)
                values.setdefault(mode,[]).append(dict(half=half,measuredFlux=float(real),
                    injectionRecovery={key:float(v/t) for key,v,t in zip(MODELED,transfer,model_ideal,strict=True)}))
            for mode,data in values.items():
                a,b=(d["measuredFlux"] for d in data)
                if min(a,b)<=0:
                    raise ValueError("Nonpositive stellar flux on retained support")
            report[cal][ch]=dict(state="MEASURED",commonPixels=int(common.sum()),modes=values)
    return report

path=Path(sys.argv[1])
with path.open("rb") as reader:
    if file_digest(reader,"sha256").hexdigest()!=ZIP_PIN:
        raise ValueError("Changed real calibrated mosaic archive")
with ZipFile(path) as archive:
    manifest=json.loads(pinned(archive,"manifest.json",INDEX_PIN))
    assert manifest["colorPattern"]=="RGGB" and len(manifest["frames"])==14
    frames=[json.loads(pinned(archive,v["manifest"],manifest["files"][v["manifest"]]))
            for v in manifest["frames"]]
    if [row["ordinal"] for row in frames]!=list(range(1,15)) or sum(row["half"] for row in frames)!=7:
        raise ValueError("Exposure split differs")
    maps=[{row["star"]:{**row,"half":frame["half"]} for row in frame["stamps"]} for frame in frames]
    ids=sorted(set.intersection(*(set(m) for m in maps)))
    if len(ids)!=53 or any(len(m)!=53 for m in maps):
        raise ValueError("Unexpected cohort")
    output={key:experiment(archive,manifest,[m[key] for m in maps]) for key in ids}
summary={}
for cal in "AB":
    summary[cal]={}
    for ch in CHANNELS:
        matched=[item[cal][ch] for item in output.values() if item[cal][ch]["state"]=="MEASURED"]
        summary[cal][ch]={}
        for mode in MODES:
            pairs=[i["modes"][mode] for i in matched]
            differences=[abs(200*(p[1]["measuredFlux"]-p[0]["measuredFlux"])/(p[1]["measuredFlux"]+p[0]["measuredFlux"]))
                         for p in pairs]
            summary[cal][ch][mode]=dict(measuredStars=len(matched),p90HalfFluxDifferencePercent=float(np.percentile(differences,90)),
                recoveryPercentiles={k:(100*np.percentile([r["injectionRecovery"][k] for pair in pairs for r in pair],[5,50,95])).tolist()
                                     for k in MODELED})
print(json.dumps(dict(schema="BKL046_REAL_RGGB_DEBAYER_ORDER_M8_M20_V1",archiveSha256=ZIP_PIN,indexSha256=INDEX_PIN,
                      stars=53,frames=14,outputScaleNativePixels=DX,dropWidthNativePixels=DROP,
                      masksAndDebayerSupportFixedAcrossInjections=True,calibratedRawDataObserved=True,
                      nativeExecutions=0,scientificClosures=0,summary=summary,rows=output),
                 sort_keys=True,separators=(",",":")))

