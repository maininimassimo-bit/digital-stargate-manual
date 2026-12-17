"""Measure real WCS phase diversity and its sensitivity to geometry errors."""
from hashlib import file_digest,sha256
from itertools import product
import json
from pathlib import Path
import sys
import warnings

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
warnings.filterwarnings("ignore",category=FITSFixedWarning)

wfc,ztf=map(Path,sys.argv[1:3])
pins={
    "wfcInputs":"9c5dbb07b42d1b5dd916ef8335a2587ede13ea795160f289d0752b8bf3430b25",
    "ztfInputs":"89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a",
}
def load_bytes(path,expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(path.name)
    return raw

def load(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"{path.name}: wrong manifest")
    return json.loads(raw)

def verify(path,entry):
    if path.stat().st_size!=entry["bytes"]:
        raise ValueError(f"{path.name}: wrong length")
    with path.open("rb") as reader:
        if file_digest(reader,"sha256").hexdigest()!=entry["sha256"]:
            raise ValueError(f"{path.name}: wrong bytes")

wfc_manifest=load(wfc/"acquisition.json","wfcInputs")["acquisitions"]
ztf_manifest=load(ztf/"acquisizione-v3.json","ztfInputs")["inputs"]
orion={(r["referenceId"],r["role"]):r for r in ztf_manifest if r["field"]=="Orion"}
wfc_ids=tuple(row["file"].split("_")[0] for row in wfc_manifest)
ztf_ids=tuple(sorted({key[0] for key in orion}))
assert wfc_ids==("iabj01yuq","iabj01yvq","iabj01yxq","iabj01yzq") and len(ztf_ids)==4
zf_files={k:ztf/"ritagli"/v["path"] for k,v in orion.items()}
wf_files={ref:wfc/"source"/entry["file"] for ref,entry in zip(wfc_ids,wfc_manifest,strict=True)}
for entry,path in zip(wfc_manifest,wf_files.values(),strict=True):
    verify(path,entry)
for key,path in zf_files.items():
    verify(path,orion[key])

def wfc_frame(ref,chip):
    with fits.open(wf_files[ref],memmap=False) as f:
        sc,=[x for x in f if x.name=="SCI" and x.header["CCDCHIP"]==chip]
        version=sc.header["EXTVER"]
        if f[0].header["FILTER"]!="F606W" or f[0].header["PROPOSID"]!=11444:
            raise ValueError("Unexpected WFC3 visit")
        return WCS(sc.header,fobj=f).celestial,f["DQ",version].data.copy()

def ztf_frame(ref):
    with fits.open(zf_files[ref,"science"],memmap=False) as f, fits.open(zf_files[ref,"mask"],memmap=False) as m:
        h=f[0].header
        if (h["FIELDID"],h["CCDID"],h["QID"])!=(408,8,1) or abs(h["OBSJD"]-m[0].header["OBSJD"])>1e-8:
            raise ValueError("Unexpected ZTF visit")
        w=WCS(h).celestial
        mw=WCS(m[0].header).celestial
        points=np.array([[100,100],[500,1000],[1300,1600]])
        matching=np.column_stack(mw.world_to_pixel_values(*w.pixel_to_world_values(*points.T)))
        if np.max(abs(matching-points))>.01:
            raise ValueError("Mask is not on science pixel grid")
        return w,m[0].data.copy()


prior=json.loads(load_bytes(Path(sys.argv[3]),"be5af700ff21291cbdf34af38f3e13c86488c69f4d130357689cf7c6eed07380"))
pins["phaseReport"]=sha256(Path(sys.argv[3]).read_bytes()).hexdigest()
PATTERNS=("RGGB","BGGR","GRBG","GBRG")
CHANNELS="RGB"
EDGES=np.linspace(-3.,3.,13)
CENTERS=(EDGES[:-1]+EDGES[1:])*.5
GX,GY=np.meshgrid(CENTERS,CENTERS)
DROP=.8
SUBPIXELS=(np.arange(4)+.5)/4-.5
GRID=np.arange(-6,7)
def source_signal(x,y,ch):
    # Evaluate a known, native-pixel-integrated source on both sets of centers.
    shift={"R":(-.15,.12),"G":(.07,-.19),"B":(.21,.14)}[ch]
    widths={"R":(.95,1.10),"G":(1.05,1.16),"B":(.90,1.08)}[ch]
    x=x[:,None]-shift[0]+SUBPIXELS
    y=y[:,None]-shift[1]+SUBPIXELS
    return np.exp(-.5*(x/widths[0])**2).mean(axis=1)*np.exp(-.5*(y/widths[1])**2).mean(axis=1)

TRUTH={ch:source_signal(GX.ravel(),GY.ravel(),ch).reshape(GX.shape) for ch in CHANNELS}

def overlap(coords):
    return np.maximum(0,np.minimum(coords[:,None]+DROP/2,EDGES[None,1:])
                       -np.maximum(coords[:,None]-DROP/2,EDGES[None,:-1]))

def accumulate(exposures,pattern,control):
    numerator={ch:np.zeros_like(GX) for ch in CHANNELS}
    coverage={ch:np.zeros_like(GX) for ch in CHANNELS}
    for actual_x,actual_y,repeat_x,repeat_y,col,row,valid in exposures:
        x,y=(repeat_x,repeat_y) if control else (actual_x,actual_y)
        ox,oy=overlap(x),overlap(y)
        label=np.array(list(pattern))[(row%2)*2+(col%2)]
        for ch in CHANNELS:
            take=valid&(label==ch)
            axes_x,axes_y=ox[take],oy[take]
            weight=axes_y.T@axes_x
            values=source_signal(x[take],y[take],ch)
            coverage[ch]+=weight
            numerator[ch]+=axes_y.T@(axes_x*values[:,None])
    return numerator,coverage

def geometry(ref_w,frames,xy):
    sky=ref_w.pixel_to_world_values(*xy)
    entries=[]
    for w,dq in frames:
        native=w.world_to_pixel_values(*sky)
        a,b=np.rint(native).astype(int)
        yy,xx=np.meshgrid(b+GRID,a+GRID,indexing="ij")
        col,row=xx.ravel(),yy.ravel()
        inside=(col>=0)&(col<dq.shape[1])&(row>=0)&(row<dq.shape[0])
        valid=np.zeros(len(row),dtype=bool)
        valid[inside]=dq[row[inside],col[inside]]==0
        actual_x,actual_y=ref_w.world_to_pixel_values(*w.pixel_to_world_values(col,row))
        # Equalize fractional phase and local orientation, preserving the
        # detector mosaic parity and each exposure's valid-pixel mask.
        entries.append((actual_x-xy[0],actual_y-xy[1],col-a,row-b,col,row,valid))
    return entries


prior_cfa=json.loads(load_bytes(Path(sys.argv[4]),
    "abaf9ea2b0c8466383a88dc6761f2fe71b7b6ae53b530ffef64406f6a6814d01"))
pins["directBayerReport"]=sha256(Path(sys.argv[4]).read_bytes()).hexdigest()
MODES=("directCfa","strictBilinear","partialBilinear")
SIDE=len(GRID)
WEIGHTS=np.outer([1,2,1],[1,2,1])

def demosaic(exposure,pattern,channel,partial):
    x,y,_,_,col,row,valid=exposure
    label=np.array(list(pattern))[(row%2)*2+(col%2)]
    planes=source_signal(x,y,channel).reshape((SIDE,SIDE))
    sampled=(label==channel).reshape(planes.shape)
    good=valid.reshape(planes.shape)
    kernel_weight=np.zeros((SIDE-2,SIDE-2))
    recorded_weight=np.zeros_like(kernel_weight)
    value=np.zeros_like(kernel_weight)
    for iy in range(3):
        for ix in range(3):
            s=(slice(iy,iy+SIDE-2),slice(ix,ix+SIDE-2))
            ideal=WEIGHTS[iy,ix]*sampled[s]
            take=ideal*good[s]
            kernel_weight+=ideal
            recorded_weight+=take
            value+=take*planes[s]
    mid=(slice(1,-1),slice(1,-1))
    out=np.zeros_like(planes)
    found=np.zeros_like(good)
    seen=sampled[mid]
    accepted=(recorded_weight>0)&(recorded_weight>=kernel_weight*(.5 if partial else 1.))
    found[mid]=good[mid]&(seen|accepted)
    smooth=np.divide(value,recorded_weight,out=np.zeros_like(value),where=recorded_weight>0)
    out[mid]=np.where(seen,planes[mid],smooth)
    return out.ravel(),found.ravel()

def reconstruct(exposures,pattern,mode):
    if mode=="directCfa":
        return accumulate(exposures,pattern,False)
    numerator={ch:np.zeros_like(GX) for ch in CHANNELS}
    coverage={ch:np.zeros_like(GX) for ch in CHANNELS}
    for exposure in exposures:
        ox,oy=(overlap(exposure[k]) for k in (0,1))
        for ch in CHANNELS:
            value,take=demosaic(exposure,pattern,ch,partial=(mode=="partialBilinear"))
            ax,ay=ox[take],oy[take]
            coverage[ch]+=ay.T@ax
            numerator[ch]+=ay.T@(ax*value[take,None])
    return numerator,coverage


prior_debayer=json.loads(load_bytes(Path(sys.argv[5]),
    "7fb6cb153c3b007add0ccc5313e8f7972c3d73df16439aae378e6f25ef339e27"))
pins["debayerComparisonReport"]=sha256(Path(sys.argv[5]).read_bytes()).hexdigest()
MIXED_REGIMES={"readDominated":{"scaleElectrons":20.,"readElectrons":8.},
               "sourceDominated":{"scaleElectrons":800.,"readElectrons":3.}}
SUPPORTED_MODES=("directCfa","strictBilinear")
APERTURE=(GX.ravel()**2+GY.ravel()**2)<=2.5**2
ELECTRON_WEIGHTS=.25
SITE_STEP=6

def operator_raw(exposure,pattern,ch,mode):
    x,y,_,_,cols,rows,valid=exposure
    label=np.array(list(pattern))[(rows%2)*2+(cols%2)]
    ox,oy=overlap(x),overlap(y)
    drop=(oy[:,:,None]*ox[:,None,:]).reshape(len(x),GX.size).T
    sampled=label==ch
    if mode=="directCfa":
        keep=valid&sampled
        return drop*keep,drop[:,keep].sum(axis=1)
    _,keep=demosaic(exposure,pattern,ch,partial=False)
    direct=keep&sampled
    fitted=drop*direct
    center=np.flatnonzero(keep&~sampled)
    yy,xx=np.divmod(center,SIDE)
    neighbors=[]
    weights=[]
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            ids=(yy+dy)*SIDE+xx+dx
            neighbors.append(ids)
            weights.append(WEIGHTS[dy+1,dx+1]*sampled[ids]*valid[ids])
    denominator=np.sum(weights,axis=0)
    if np.any(denominator<=0):
        raise ValueError("Selected interpolated sample lacks neighbors")
    for ids,w in zip(neighbors,weights,strict=True):
        fitted[:,ids]+=drop[:,center]*(w/denominator)
    return fitted,drop[:,keep].sum(axis=1)

def normalized_operator(exposures,pattern,ch,mode):
    matrix=[]
    expected=[]
    measure=[]
    for entry in exposures:
        raw,coverage=operator_raw(entry,pattern,ch,mode)
        matrix.append(raw)
        expected.append(coverage)
        measure.append(source_signal(entry[0],entry[1],ch))
    denom=np.sum(expected,axis=0)
    valid=denom>1e-8
    full=np.concatenate(matrix,axis=1)
    full[valid]/=denom[valid,None]
    full[~valid]=0.
    if np.max(abs(full[valid].sum(axis=1)-1))>1e-10:
        raise ValueError("Output normalization differs")
    return full,valid,np.concatenate(measure)

def noise_stats(w,pixel_val,aperture,cond,simulation):
    electrons=cond["scaleElectrons"]*pixel_val
    var=electrons+cond["readElectrons"]**2
    output_var=(w*w)@var
    aperture_w=w[aperture].sum(axis=0)*ELECTRON_WEIGHTS
    formal=float((aperture_w*aperture_w)@var)
    diagonal=float(np.sum(output_var[aperture])*ELECTRON_WEIGHTS**2)
    result=dict(fullVariance=formal,diagonalVariance=diagonal,ratio=formal/diagonal)
    if simulation:
        rng=np.random.default_rng(2026120701)
        draws=rng.poisson(electrons,size=(8192,len(electrons)))-electrons
        draws+=rng.normal(0,cond["readElectrons"],size=draws.shape)
        measured=float(np.var(draws@aperture_w,ddof=1))
        if abs(measured/formal-1)>.06:
            raise ValueError("Raw Monte Carlo variance disagrees with exact propagation")
        result["monteCarloRelativeVariance"]=measured/formal
    return result

def measure_group(row,old,frames):
    ref=frames[0][0]
    points=[]
    for location,(site,control) in enumerate(zip(row["positions"],old["points"],strict=True)):
        if location%SITE_STEP:
            continue
        xy=site["pixel"]
        if xy!=control["pixel"]:
            raise ValueError("Prior support changed")
        exposures=geometry(ref,frames,xy)
        results={}
        for pattern in PATTERNS:
            comparisons={mode:reconstruct(exposures,pattern,mode) for mode in SUPPORTED_MODES}
            spectra={}
            for ch in CHANNELS:
                methods={}
                for mode in SUPPORTED_MODES:
                    operator,valid,values=normalized_operator(exposures,pattern,ch,mode)
                    num,cov=comparisons[mode]
                    signal=num[ch].ravel()[valid]/cov[ch].ravel()[valid]
                    if np.max(abs(operator[valid]@values-signal))>1e-11:
                        raise ValueError("Linear operator does not replay the noiseless signal")
                    if int(np.count_nonzero(valid))!=control["patterns"][pattern]["channels"][ch]["modes"][mode]["covered"]:
                        raise ValueError("Prior channel coverage changed")
                    methods[mode]=(operator,valid,values)
                allowed=APERTURE&np.logical_and.reduce([v[1] for v in methods.values()])
                if allowed.sum()<25:
                    raise ValueError("Insufficient common aperture support")
                by_mode={}
                for k,(operator,_,values) in methods.items():
                    by_mode[k]={name:noise_stats(operator,values,allowed,condition,
                                                 simulation=(location==0 and pattern=="RGGB" and ch=="R"
                                                             and name=="readDominated"))
                                for name,condition in MIXED_REGIMES.items()}
                spectra[ch]=dict(commonAperturePixels=int(allowed.sum()),modes=by_mode)
            results[pattern]=spectra
        points.append(dict(pixel=xy,patterns=results))
    summary={}
    for mode in SUPPORTED_MODES:
        summary[mode]={}
        for regime in MIXED_REGIMES:
            summary[mode][regime]={}
            for ch in CHANNELS:
                rows=[p["patterns"][b][ch]["modes"][mode][regime] for p in points for b in PATTERNS]
                ratios=[a["ratio"] for a in rows]
                summary[mode][regime][ch]=dict(medianVarianceRatio=float(np.median(ratios)),
                                              p90VarianceRatio=float(np.percentile(ratios,90)))
    return dict(instrumentRegion=row["instrumentRegion"],sites=len(points),summary=summary,points=points)

groups=[]
for chip in (1,2):
    label=f"WFC3/UVIS{chip}"
    row=next(g for g in prior["groups"] if g["instrumentRegion"]==label)
    old=next(g for g in prior_debayer["groups"] if g["instrumentRegion"]==label)
    groups.append(measure_group(row,old,[wfc_frame(ref,chip) for ref in wfc_ids]))
label="ZTF/Orion CCD8 q1"
row=next(g for g in prior["groups"] if g["instrumentRegion"]==label)
old=next(g for g in prior_debayer["groups"] if g["instrumentRegion"]==label)
groups.append(measure_group(row,old,[ztf_frame(ref) for ref in ztf_ids]))
print(json.dumps(dict(schema="BKL046_SYNTHETIC_CFA_NOISE_PROPAGATION_V1",pins=pins,
                      groups=groups,regimes=MIXED_REGIMES,siteStride=SITE_STEP,
                      outputScaleNativePixels=.5,aperRadiusNativePixels=2.5,
                      observedCfaData=False,nativeExecutions=0,scientificClosures=0),
                 sort_keys=True,separators=(",",":")))

