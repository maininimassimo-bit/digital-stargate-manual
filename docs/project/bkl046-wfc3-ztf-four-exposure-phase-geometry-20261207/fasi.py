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

wfc,ztf=map(Path,sys.argv[1:])
pins={
    "wfcInputs":"9c5dbb07b42d1b5dd916ef8335a2587ede13ea795160f289d0752b8bf3430b25",
    "ztfInputs":"89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a",
}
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

def ratio(phases):
    aliases=np.array([[0,0],[1,0],[0,1],[1,1]])
    design=np.exp(2j*np.pi*(phases@aliases.T))
    sv=np.linalg.svd(design,compute_uv=False)
    return sv[...,-1]/sv[...,0]

ideal=np.array([[0,0],[.5,0],[0,.5],[.5,.5]])
repeated=np.zeros((4,2))
corners=np.array(list(product((-1,1),repeat=2)))
perturb=np.zeros((64,4,2))
perturb[:,1:,:]=np.array(list(product(corners,repeat=3)))
assert abs(ratio(ideal)-1)<1e-12 and ratio(repeated)<1e-12

def measure_group(label,refs,load_frame):
    initial,first_dq=load_frame(refs[0])
    xc=np.rint(np.linspace(.20,.80,11)*(first_dq.shape[1]-1)).astype(int)
    yc=np.rint(np.linspace(.20,.80,9)*(first_dq.shape[0]-1)).astype(int)
    yy,xx=np.meshgrid(yc,xc,indexing="ij")
    reference=np.column_stack((xx.ravel(),yy.ravel()))
    world=initial.pixel_to_world_values(*reference.T)
    offsets=[]
    availability=[]
    unflagged=[]
    for ref in refs:
        w,dq=(initial,first_dq) if ref==refs[0] else load_frame(ref)
        xy=np.column_stack(w.world_to_pixel_values(*world))
        finite=np.isfinite(xy).all(axis=1)
        ix,iy=np.rint(np.where(np.isfinite(xy),xy,-1000)).astype(int).T
        possible=finite&(ix>=1)&(iy>=1)&(ix<dq.shape[1]-1)&(iy<dq.shape[0]-1)
        good=np.zeros(len(reference),dtype=bool)
        if possible.any():
            good[possible]=np.logical_and.reduce([dq[iy[possible]+dy,ix[possible]+dx]==0
                                                  for dx,dy in product((-1,0,1),repeat=2)])
        px,py=ix[possible],iy[possible]
        back=np.column_stack(initial.world_to_pixel_values(*w.pixel_to_world_values(px,py)))
        phases=np.full(reference.shape,np.nan)
        phases[possible]=(back-reference[possible]+.5)%1-.5
        offsets.append(phases)
        availability.append(possible)
        unflagged.append(good)
    all_seen=np.logical_and.reduce(availability)
    all_good=np.logical_and.reduce(unflagged)
    if np.count_nonzero(all_good)<10:
        raise ValueError(f"{label}: too few unflagged common positions")
    values=np.stack(offsets,axis=1)[all_good]
    exact=ratio(values)
    stress={}
    for radius in (.05,.10):
        worst=np.min(ratio(values[:,None]+radius*perturb[None,:]),axis=1)
        stress[str(radius)]=dict(allCornerStressAtLeastPointOne=int(np.count_nonzero(worst>=.10)),
                                  medianWorstRatio=float(np.median(worst)))
    return dict(instrumentRegion=label,frames=refs,candidatePositions=len(reference),
                allFramesInBounds=int(np.count_nonzero(all_seen)),allFramesUnflagged=int(np.count_nonzero(all_good)),
                phaseQualityAtLeastPointOne=int(np.count_nonzero(exact>=.10)),medianQuality=float(np.median(exact)),
                minimumQuality=float(np.min(exact)),stress=stress,
                positions=[dict(pixel=xy.tolist(),phaseOffsets=p.tolist(),singularRatio=float(s))
                           for xy,p,s in zip(reference[all_good],values,exact,strict=True)])

groups=[measure_group(f"WFC3/UVIS{chip}",wfc_ids,lambda ref:wfc_frame(ref,chip)) for chip in (1,2)]
groups.append(measure_group("ZTF/Orion CCD8 q1",ztf_ids,ztf_frame))
print(json.dumps(dict(schema="BKL046_WFC3_ZTF_NATIVE_PHASE_GEOMETRY_V1",pins=pins,groups=groups,
                      repeatedPhaseControl=float(ratio(repeated)),idealHalfPixelControl=float(ratio(ideal)),
                      inputSupport="all four frames, 3x3 DQ=0",conditioningThresholdRatio=.1,
                      cornerTestsAreNotGuaranteedBounds=True,nativeExecutions=0,scientificClosures=0),
                 sort_keys=True,indent=2))

