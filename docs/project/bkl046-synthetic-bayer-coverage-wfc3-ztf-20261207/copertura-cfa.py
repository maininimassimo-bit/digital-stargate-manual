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

def measure_group(row,frames):
    ref_w=frames[0][0]
    output=[]
    for site in row["positions"]:
        xy=site["pixel"]
        exposures=geometry(ref_w,frames,xy)
        results={}
        for pattern in PATTERNS:
            spectra=[accumulate(exposures,pattern,control) for control in (False,True)]
            by_channel={}
            for ch in CHANNELS:
                a,b=(d[ch]>1e-8 for _,d in spectra)
                shared=a&b
                x,y=[n[ch][shared]/d[ch][shared] for n,d in spectra]
                truth=TRUTH[ch][shared]
                by_channel[ch]=dict(observedCovered=int(a.sum()),repeatedCovered=int(b.sum()),
                    common=int(shared.sum()),
                    observedRms=float(np.sqrt(np.mean((x-truth)**2))) if len(x) else None,
                    repeatedRms=float(np.sqrt(np.mean((y-truth)**2))) if len(y) else None)
            results[pattern]=by_channel
        output.append(dict(pixel=xy,patterns=results))
    if len(output)!=row["allFramesUnflagged"]:
        raise ValueError("Phase source support differs")
    aggregate={}
    for pattern in PATTERNS:
        aggregate[pattern]={}
        for ch in CHANNELS:
            a=[site["patterns"][pattern][ch] for site in output]
            aggregate[pattern][ch]={
                key:float(np.median([s[key] for s in a if s[key] is not None]))
                for key in ("observedCovered","repeatedCovered","common","observedRms","repeatedRms")}
    return dict(instrumentRegion=row["instrumentRegion"],sites=len(output),summary=aggregate,points=output)

groups=[]
for chip in (1,2):
    row=next(g for g in prior["groups"] if g["instrumentRegion"]==f"WFC3/UVIS{chip}")
    if tuple(row["frames"])!=wfc_ids:
        raise ValueError("WFC3 geometry changed")
    groups.append(measure_group(row,[wfc_frame(ref,chip) for ref in wfc_ids]))
orion_row=next(g for g in prior["groups"] if g["instrumentRegion"]=="ZTF/Orion CCD8 q1")
if tuple(orion_row["frames"])!=ztf_ids:
    raise ValueError("ZTF geometry changed")
groups.append(measure_group(orion_row,[ztf_frame(ref) for ref in ztf_ids]))
print(json.dumps(dict(schema="BKL046_SYNTHETIC_CFA_DROPLET_COVERAGE_ARCHIVE_GEOMETRY_V1",pins=pins,
                      groups=groups,outputScaleNativePixels=.5,dropWidthNativePixels=DROP,
                      outputPixelsPerChannel=GX.size,observedCfaData=False,physicalSourcePixelIntegration=True,
                      nativeExecutions=0,scientificClosures=0),sort_keys=True,indent=2))

