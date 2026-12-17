from hashlib import sha256
import json
from pathlib import Path
import sys

protocol, packages = map(Path, sys.argv[1:3])
sys.path.insert(0,str(packages))
import numpy as np

raw = protocol.read_bytes()
pin = "975f1c2f2c7bd6facebdafd50b9233e19a83d0eac77195ccc7b6771e37cf46b5"
if sha256(raw).hexdigest()!=pin:
    raise ValueError("Frozen experiment protocol changed")
p=json.loads(raw)
side=p["gridSide"]
y,x=np.indices((side,side),dtype=float)-side//2
radius=np.hypot(x,y)
ap=radius<=p["apertureRadius"]
r0,r1=p["skyAnnulus"]
annulus=(radius>=r0)&(radius<=r1)
sector_cfg=p["sector"]
sector_count=sector_cfg["count"]
sectors=(np.floor((np.arctan2(y,x)+np.pi)*sector_count/(2*np.pi)).astype(int)
         %sector_count)
x0,y0=p["subpixelCentroid"]
beta=p["moffatBeta"]
alpha=p["sourceFwhmPixels"]/(2*np.sqrt(2**(1/beta)-1))
psf=(1+((x-x0)**2+(y-y0)**2)/alpha**2)**(-beta)
source=p["sourceTotalElectrons"]*psf/psf.sum()
truth=float(source[ap].sum())
a=int(ap.sum())

def mad(values):
    med=np.median(values,axis=1,keepdims=True)
    return 1.4826*np.median(np.abs(values-med),axis=1)

def design(mask):
    return np.column_stack((np.ones(mask.sum()), x[mask]/r1,y[mask]/r1))

def fit_huber(values, matrix):
    fit=values@np.linalg.pinv(matrix).T
    for _ in range(p["huber"]["iterations"]):
        residual=values-fit@matrix.T
        sigma=np.maximum(mad(residual),1e-8)
        weight=np.minimum(1,p["huber"]["k"]*sigma[:,None]/np.maximum(np.abs(residual),1e-12))
        gram=np.einsum("ni,bn,nj->bij",matrix,weight,matrix)
        rhs=(values*weight)@matrix
        fit=np.linalg.solve(gram,rhs[...,None])[...,0]
    return fit

def models(values, mask):
    matrix=design(mask)
    baseline=fit_huber(values,matrix)
    baseline_res=values-baseline@matrix.T
    sigma=np.maximum(mad(baseline_res),1e-8)
    sector_ids=sectors[mask]
    center=np.median(np.abs(baseline_res),axis=1)
    best=center.copy()
    selected=np.zeros(len(values),dtype=int)-1
    chosen=baseline.copy()
    for i in range(sector_count):
        drop=sector_ids==i
        keep=~drop
        if drop.sum()<sector_cfg["minimumPixelsPerSector"] or keep.mean()<sector_cfg["minimumRemainingFraction"]:
            continue
        if np.linalg.matrix_rank(matrix[keep])!=3:
            continue
        candidate=fit_huber(values[:,keep],matrix[keep])
        res=values-candidate@matrix.T
        score=np.median(np.abs(res),axis=1)
        accept=(np.median(res[:,drop],axis=1)>=sector_cfg["positiveResidualThresholdSigma"]*sigma
                )&(score<best-sector_cfg["minimumMedianImprovementSigma"]*sigma)
        chosen[accept]=candidate[accept]
        best[accept]=score[accept]
        selected[accept]=i
    return {"mean":a*values.mean(axis=1),"median":a*np.median(values,axis=1),
            "huberPlane":baseline@design(ap).sum(axis=0),
            "sectorGuardPlane":chosen@design(ap).sum(axis=0)}, selected

def field(cfg):
    background=p["backgroundElectrons"]+cfg["dx"]*x+cfg["dy"]*y+cfg["curvature"]*(x*x+y*y)
    sky=annulus if cfg["sky"]=="full" else annulus&(x<0)
    contam=np.zeros_like(x)
    c=p["contamination"]
    mode=cfg["contamination"]
    if mode=="point":
        px,py=c["pointXY"]
        contam=c["pointPeak"]*np.exp(-.5*((x-px)**2+(y-py)**2)/c["pointSigmaPixels"]**2)*annulus
    elif mode in ("one_arc","two_arcs"):
        low,high=c["arcRadialSpan"]
        arc=sectors==c["arcSector"]
        if mode=="two_arcs":
            arc=arc|(sectors==c["oppositeSector"])
        contam=c["arcElectrons"]*(arc&(radius>=low)&(radius<=high))
    scene=background+source+contam
    if np.min(scene)<=0 or (contam[ap]!=0).any():
        raise ValueError("Unphysical scene or source truth contaminated")
    return sky, scene, contam

def summarize(matrix, nominal):
    mean=matrix.mean(axis=1)
    half=p["t7"]*matrix.std(axis=1,ddof=1)/np.sqrt(matrix.shape[1])
    err=mean-truth
    bias=float(err.mean())
    cov=float(np.mean(abs(err)<=half))
    return dict(biasElectrons=bias,rmseElectrons=float(np.sqrt(np.mean(err**2))),
                coverage=cov,covered=int(np.sum(abs(err)<=half)),medianHalfWidth=float(np.median(half)),
                noiselessFluxElectrons=float(nominal),passesDiagnostic=abs(bias)<=p["absoluteBiasLimitElectrons"] and
                cov>=p["minimumCoverage"]), err

result=[]
d,f=p["datasetsPerRegime"],p["framesPerDataset"]
for i,cfg in enumerate(p["regimes"]):
    sky,scene,contam=field(cfg)
    generator=np.random.Generator(np.random.PCG64DXSM(np.random.SeedSequence(p["seed"],spawn_key=(i,))))
    frames=generator.poisson(scene,size=(d*f,side,side)).astype(float)
    frames+=generator.normal(0,p["readNoiseElectrons"],size=frames.shape)
    frames+=generator.normal(0,p["commonModeSigmaElectrons"],size=(d*f,1,1))
    value=frames[:,sky]
    sky_methods, pick=models(value,sky)
    # A scalar offset must not change any recovered flux or any sector choice.
    check, pick_shift=models(value[:32]+17.,sky)
    if not np.array_equal(pick[:32],pick_shift):
        raise ValueError("Sector choice breaks constant-offset invariance")
    for name in sky_methods:
        np.testing.assert_allclose(check[name]-sky_methods[name][:32],17*a,rtol=0,atol=1e-6)
    noiseless,_=models(scene[None,sky],sky)
    measures={}
    err_map={}
    for name,est in sky_methods.items():
        measures[name],err_map[name]=summarize((frames[:,ap].sum(axis=1)-est).reshape(d,f),
                                              scene[ap].sum()-noiseless[name][0])
    draws=generator.integers(0,d,size=(10000,d))
    for name in ("median","huberPlane","sectorGuardPlane"):
        loss=abs(err_map[name])-abs(err_map["mean"])
        measures[name]["pairedMeanAbsErrorDeltaVsMean"]=float(loss.mean())
        measures[name]["pairedBootstrap95VsMean"]=np.quantile(loss[draws].mean(axis=1),[.025,.975]).tolist()
    result.append(dict(regime=cfg["id"],skyPixels=int(sky.sum()),positiveContaminatedPixels=int(np.sum(contam[sky]>0)),
                       selectedFramesBySector={str(j):int(np.sum(pick==j)) for j in range(sector_count) if np.any(pick==j)},
                       unmodifiedFrames=int(np.sum(pick<0)),methods=measures))
print(json.dumps(dict(schema="BKL046_SKY_SECTOR_MOFFAT_RESULTS_V1",protocolSha256=pin,
                      numpyVersion=np.__version__,knownApertureFluxElectrons=truth,
                      datasetsPerRegime=d,framesPerDataset=f,newSyntheticFrames=d*f*len(result),
                      regimes=result,constantOffsetControlPassed=True,
                      observedFrames=0,nativeExecutions=0,scientificClosures=0),indent=2,allow_nan=False))
