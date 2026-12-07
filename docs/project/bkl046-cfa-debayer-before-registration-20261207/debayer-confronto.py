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

def compare_site(exposures,pattern,old):
    reconstruction={mode:reconstruct(exposures,pattern,mode) for mode in MODES}
    data={}
    common={}
    for ch in CHANNELS:
        masks={k:cov[ch]>1e-8 for k,(num,cov) in reconstruction.items()}
        valid=np.logical_and.reduce(list(masks.values()))
        common[ch]=valid
        expected=old[ch]
        if int(masks["directCfa"].sum())!=expected["observedCovered"]:
            raise ValueError("Reference direct CFA coverage differs")
        direct_num,direct_cov=reconstruction["directCfa"]
        # The stored RMS used the intersection with the repeated-phase control.
        _,repeat_cov=accumulate(exposures,pattern,True)
        prior_support=masks["directCfa"]&(repeat_cov[ch]>1e-8)
        prior_delta=direct_num[ch][prior_support]/direct_cov[ch][prior_support]-TRUTH[ch][prior_support]
        if int(prior_support.sum())!=expected["common"] or abs(np.linalg.norm(prior_delta)/np.sqrt(len(prior_delta))-expected["observedRms"])>1e-12:
            raise ValueError("Reference direct-CFA RMS differs")
        if valid.sum()<36:
            raise ValueError("Insufficient common output in reconstruction comparison")
        by_mode={}
        for mode,(num,cov) in reconstruction.items():
            val=num[ch][valid]/cov[ch][valid]
            reference=TRUTH[ch][valid]
            by_mode[mode]=dict(covered=int(masks[mode].sum()),rms=float(np.sqrt(np.mean((val-reference)**2))),
                               apertureFractionalBias=float(val.sum()/reference.sum()-1))
        data[ch]=dict(common=int(valid.sum()),modes=by_mode)
    colors={}
    valid=np.logical_and.reduce(list(common.values()))
    if valid.sum()>=36:
        for color in ("R","B"):
            ref=TRUTH[color][valid]-TRUTH["G"][valid]
            comparison={}
            for mode,(num,cov) in reconstruction.items():
                via=num[color][valid]/cov[color][valid]-num["G"][valid]/cov["G"][valid]
                comparison[mode]=float(np.sqrt(np.mean((via-ref)**2)))
            colors[color+"-G"]=dict(common=int(valid.sum()),rms=comparison)
    return dict(channels=data,linearColorDifference=colors)

def measure_group(row,old,frames):
    ref=frames[0][0]
    points=[]
    for site,control in zip(row["positions"],old["points"],strict=True):
        xy=site["pixel"]
        if xy!=control["pixel"]:
            raise ValueError("Frozen site differs")
        exposures=geometry(ref,frames,xy)
        results={p:compare_site(exposures,p,control["patterns"][p]) for p in PATTERNS}
        points.append(dict(pixel=xy,patterns=results))
    if len(points)!=row["allFramesUnflagged"] or old["sites"]!=len(points):
        raise ValueError("Cohort mismatch")
    summary={}
    for pattern in PATTERNS:
        summary[pattern]={}
        for ch in CHANNELS:
            sample=[s["patterns"][pattern]["channels"][ch] for s in points]
            summary[pattern][ch]={
                mode:{key:float(np.median([s["modes"][mode][key] for s in sample]))
                      for key in ("covered","rms","apertureFractionalBias")} for mode in MODES}
        for color in ("R-G","B-G"):
            sample=[s["patterns"][pattern]["linearColorDifference"][color] for s in points
                    if color in s["patterns"][pattern]["linearColorDifference"]]
            summary[pattern][color]={mode:float(np.median([s["rms"][mode] for s in sample])) for mode in MODES}
            summary[pattern][color]["sites"]=len(sample)
    return dict(instrumentRegion=row["instrumentRegion"],sites=len(points),summary=summary,points=points)

groups=[]
for chip in (1,2):
    label=f"WFC3/UVIS{chip}"
    row=next(g for g in prior["groups"] if g["instrumentRegion"]==label)
    old=next(g for g in prior_cfa["groups"] if g["instrumentRegion"]==label)
    groups.append(measure_group(row,old,[wfc_frame(ref,chip) for ref in wfc_ids]))
label="ZTF/Orion CCD8 q1"
row=next(g for g in prior["groups"] if g["instrumentRegion"]==label)
old=next(g for g in prior_cfa["groups"] if g["instrumentRegion"]==label)
groups.append(measure_group(row,old,[ztf_frame(ref) for ref in ztf_ids]))
print(json.dumps(dict(schema="BKL046_SYNTHETIC_CFA_DEBAYER_BEFORE_REGISTRATION_V1",pins=pins,
                      groups=groups,outputScaleNativePixels=.5,dropWidthNativePixels=DROP,
                      outputPixelsPerChannel=GX.size,observedCfaData=False,priorDirectCfaReplayExact=True,
                      nativeExecutions=0,scientificClosures=0),sort_keys=True,separators=(",",":")))

