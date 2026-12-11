"""Transfer a detector lag-covariance estimate to held-out TV4 apertures."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PROTOCOL = "01676f08672918c8ce44988e48c0dec3abc53e2e73df448fecaaa576cb89e56a"


def exact(raw, digest):
    if sha256(raw).hexdigest() != digest:
        raise ValueError("source digest mismatch")
    return raw


def read_contrasts(np, parent, design):
    source=parent/"TV4-MRI-source.zip"
    exact(source.read_bytes(),design["sourceZipSha256"])
    legacy=parent/"paired_variance.py"
    reader={"__name__":"verified_tv4_reader","__file__":str(legacy)}
    exec(compile(exact(legacy.read_bytes(),design["sourceReaderSha256"]),str(legacy),"exec"),reader)
    original=json.loads(exact((parent/"protocollo.json").read_bytes(),design["parentProtocolSha256"]))
    frames=[]
    with ZipFile(source) as archive:
        capture=json.loads(exact(archive.read("capture.json"),reader["CAPTURE"]))
        pins={r["file"]:r for r in capture}
        if len(pins)!=16 or set(archive.namelist()) != set(pins)|{"capture.json"}:
            raise ValueError("archive member scope changed")
        def load(name):
            raw=exact(archive.read(name),pins[name]["sha256"])
            if len(raw)!=pins[name]["bytes"]:
                raise ValueError("member length mismatch")
            return raw
        for name in sorted(n for n in pins if n.endswith(".fit")):
            pixels=np.frombuffer(reader["fits"](load(name)),dtype=">i2").reshape(1024,1024)
            label=load(name[:-4]+".lbl").decode("ascii")
            expected={"INSTRUMENT_ID":"MRI","INSTRUMENT_MODE_ID":"1",
                      "DEEPIMPACT:COMMANDED_EXPOSURE_DURATION":"0.000 <ms>",
                      "DEEPIMPACT:MINIMUM_EXPOSURE_DURATION":"3.500 <ms>"}
            if any(reader["meta"](label,k)!=v for k,v in expected.items()):
                raise ValueError("detector settings differ")
            time=reader["meta"](label,"START_TIME")
            frames.append((time,name,pixels))
    frames.sort(key=lambda r:r[0])
    if len(frames)!=8 or len({row[0] for row in frames})!=8:
        raise ValueError("not the expected eight ordered acquisitions")
    groups={}
    for region,(x0,y0,x1,y1) in original["nasaRegions"].items():
        raw=[r[2][y0:y1,x0:x1].astype(np.float64) for r in frames]
        groups[region]=[(raw[i]-raw[i+1])/np.sqrt(2) for i in range(0,8,2)]
    return [[r[1],r[0]] for r in frames],groups


def autocovariance(np, data, lag):
    centered=data-data.mean()
    h,w=data.shape
    shape=(2*h,2*w)
    spectrum=np.fft.rfft2(centered,s=shape,axes=(0,1))
    raw=np.fft.irfft2(spectrum.real**2+spectrum.imag**2,s=shape,axes=(0,1))
    coords=np.arange(-lag,lag+1)
    counts=(h-np.abs(coords[:,None]))*(w-np.abs(coords[None,:]))
    estimate=raw[np.ix_(coords%shape[0],coords%shape[1])]/counts
    if not np.isclose(estimate[lag,lag],centered.var(),atol=1e-12,rtol=2e-14):
        raise ValueError("covariance normalization mismatch")
    for y,x in [(1,0),(0,1),(1,1),(1,-1)]:
        a=centered[max(0,-y):min(h,h-y),max(0,-x):min(w,w-x)]
        b=centered[max(0,y):min(h,h+y),max(0,x):min(w,w+x)]
        if not np.isclose(estimate[lag+y,lag+x],np.mean(a*b),atol=1e-12,rtol=2e-14):
            raise ValueError("lag orientation mismatch")
    return estimate


def effective(np, height, width, taps):
    reach_y=max(y for y,_,_ in taps)
    reach_x=max(x for _,x,_ in taps)
    kernel=np.zeros((height+reach_y,width+reach_x))
    for y,x,weight in taps:
        kernel[y:y+height,x:x+width]+=weight
    return kernel


def predicted(np, covariance, kernel, lag):
    y,x=np.indices(kernel.shape)
    y,x,w=y.ravel(),x.ravel(),kernel.ravel()
    c=covariance[(y[:,None]-y[None,:])+lag,(x[:,None]-x[None,:])+lag]
    return float(w@c@w)


def measure(np, data, aperture, taps, effective_weights):
    height,width=aperture
    hy,hx=effective_weights.shape
    n_y,n_x=data.shape[0]//hy,data.shape[1]//hx
    blocks=data[:n_y*hy,:n_x*hx].reshape(n_y,hy,n_x,hx).transpose(0,2,1,3)
    combined=np.zeros((n_y,n_x,height,width))
    for y,x,weight in taps:
        combined+=weight*blocks[:,:,y:y+height,x:x+width]
    sums=combined.sum(axis=(2,3))
    direct=np.sum(blocks*effective_weights,axis=(2,3))
    if not np.allclose(sums,direct,rtol=1e-13,atol=1e-12):
        raise ValueError("resampling and exact effective weights disagree")
    return int(sums.size),float(sums.var(ddof=1))


def main(parent, protocol, output):
    import numpy as np
    if np.__version__!="2.3.5":
        raise ValueError("unexpected NumPy version")
    freeze=exact(protocol.read_bytes(),PROTOCOL)
    design=json.loads(freeze)
    frames,rois=read_contrasts(np,parent,design)
    training,heldout=(design["pairs"][kind] for kind in ("training","heldout"))
    if set(training)&set(heldout) or sorted(training+heldout)!=list(range(4)):
        raise ValueError("prediction uses held-out frames")
    lag=max(max(a) for a in design["aperturesYX"])
    rows=[]
    source_covariances={}
    for region,contrasts in rois.items():
        covariance=np.mean([autocovariance(np,contrasts[i],lag) for i in training],axis=0)
        white=float(covariance[lag,lag])
        source_covariances[region]=dict(variance=white,
            lagX=float(covariance[lag,lag+1]),lagY=float(covariance[lag+1,lag]),lag2D=covariance.tolist())
        for name,taps in design["kernels"].items():
            output_pixel_variance=predicted(np,covariance,effective(np,1,1,taps),lag)
            for height,width in design["aperturesYX"]:
                response=effective(np,height,width,taps)
                forecasts=dict(independentOutput=output_pixel_variance*height*width,
                               whiteWithOverlap=white*float((response**2).sum()),
                               fullCovariance=predicted(np,covariance,response,lag))
                for i in heldout:
                    count,observed=measure(np,contrasts[i],(height,width),taps,response)
                    if not all(np.isfinite(v) and v>0 for v in [observed,*forecasts.values()]):
                        raise ValueError("invalid variance")
                    errors={k:abs(v/observed-1) for k,v in forecasts.items()}
                    rows.append(dict(region=region,heldoutContrast=i,kernel=name,apertureYX=[height,width],
                                     disjointInputBlockCount=count,observedVariance=observed,
                                     predictedVariance=forecasts,relativeError=errors))
    summaries=[]
    for kernel in design["kernels"]:
        for shape in design["aperturesYX"]:
            selected=[r for r in rows if r["kernel"]==kernel and r["apertureYX"]==shape]
            errors={m:dict(median=float(np.median([r["relativeError"][m] for r in selected])),
                           worst=max(r["relativeError"][m] for r in selected))
                    for m in selected[0]["relativeError"]}
            summaries.append(dict(kernel=kernel,apertureYX=shape,cases=len(selected),errors=errors,
                                  fullCovarianceMedianWithin15Percent=errors["fullCovariance"]["median"]<=.15))
    contrast={}
    for kernel in design["kernels"]:
        by={(r["region"],r["heldoutContrast"],tuple(r["apertureYX"])):r for r in rows if r["kernel"]==kernel}
        ratios=[by[(reg,i,(4,16))]["observedVariance"]/by[(reg,i,(16,4))]["observedVariance"]
                for reg in rois for i in heldout]
        contrast[kernel]=dict(min=min(ratios),median=float(np.median(ratios)),max=max(ratios))
    report=dict(schema="BKL046_TV4_APERTURE_COVARIANCE_TRANSFER_RECEIPT_V1",protocolSha256=PROTOCOL,
                sourceZipSha256=design["sourceZipSha256"],programSha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                frames=frames,trainingContrasts=training,heldoutContrasts=heldout,
                numpy=np.__version__,covarianceByRegion=source_covariances,
                orientationVarianceRatio4x16Over16x4=contrast,summaries=summaries,
                nativeExecutions=0,scientificClosures=0,rows=rows)
    with output.open("xb") as f:
        f.write((json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    print(json.dumps(dict(orientation=contrast,summaries=summaries),sort_keys=True))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
