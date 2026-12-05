"""Compare two disjoint M42 flat groups on previously frozen star trajectories."""
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
from zipfile import ZipFile

root, decoder, dependencies, vc = map(Path, sys.argv[1:])


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


protocol_pin = "00f1b7e22c42db62e0b8df410bbf4fd371acde42e9bfee7fa34721c131e39fa5"
protocol = json.loads(pinned(root / "protocollo-flat-gaia.json", protocol_pin))
manifest = json.loads(pinned(root / "acquisizione.json", protocol["manifestSha256"]))
gaia = json.loads(pinned(root / "riscontro-gaia-dr3-avanzato.json", protocol["gaiaMatchesSha256"]))
prior = json.loads(pinned(root / "dettaglio-fotometria-gaia.json", protocol["photometryDetailsSha256"]))
wheel_pin = "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562"
wheel = decoder / "rawpy-0.25.1-cp312-cp312-win_amd64.whl"
pinned(wheel, wheel_pin)
packages = decoder / "rawpy-wheel"
with ZipFile(wheel) as archive:
    for name in archive.namelist():
        if name.startswith("rawpy/") and not name.endswith("/"):
            if archive.read(name) != (packages / name).read_bytes():
                raise ValueError(f"Wrong decoder member: {name}")
handles = [os.add_dll_directory(str(d)) for d in (packages / "rawpy", vc)]
sys.path[:0] = [str(packages), str(dependencies)]
import numpy as np
import rawpy

by_name = {row["name"]: row for row in manifest["originals"]}
flats = sorted((r for r in by_name.values() if "/flats/" in r["member"]),
               key=lambda r:(r["originalLocalTime"],r["name"]))
if len(flats)!=5 or any((r["iso"],r["exposureFraction"])!=(100,"25/10") for r in flats):
    raise ValueError("Flat census differs")
if sorted(sum(protocol["flatGroupsByChronologicalIndex"],[]))!=list(range(len(flats))):
    raise ValueError("Disjoint flat groups are required")
shape = tuple(protocol["shape"])
offsets = ((0,1),(1,0))
guard = protocol["saturationGuardSensorADU"]
radius = protocol["apertureRadiusSensorPx"]
sky_lo,sky_hi = protocol["skyAnnulusSensorPx"]


def load(row):
    p=root/row["name"]
    pinned(p,row["sha256"])
    with rawpy.imread(str(p)) as raw:
        visible=raw.raw_image_visible.copy()
        grid=raw.raw_colors_visible[:2,:2].copy()
        label="".join(chr(raw.color_desc[int(i)]) for i in grid.flat)
        if visible.shape!=shape or label!=protocol["cfa"]:
            raise ValueError(f"Bayer geometry differs: {p.name}")
        black=[raw.black_level_per_channel[int(grid[y,x])] for y,x in offsets]
        return visible,black,raw.white_level


def flat_planes(row):
    raw,black,white=load(row)
    result=[]
    for phase,(dy,dx) in enumerate(offsets):
        v=raw[dy::2,dx::2]
        data=v.astype(np.float32)-black[phase]
        ok=(v<white-guard)&(data>0)
        level=float(np.median(data[ok]))
        data/=level
        data[~ok]=np.nan
        result.append(data)
    return result


masters=[]
group_summary=[]
for group in protocol["flatGroupsByChronologicalIndex"]:
    members=[flats[i] for i in group]
    values=np.asarray([flat_planes(row) for row in members],dtype=np.float32)
    masters.append(np.median(values,axis=0))
    group_summary.append([r["name"] for r in members])
    del values

dark=np.median(np.stack([load(by_name[n])[0] for n in prior["darkFrames"]]),axis=0).astype(np.float32)
ids=prior["sourceIds"]
train=np.asarray(prior["trainingMask"],dtype=bool)
gaia_rows=gaia["results"]
if [r["name"] for r in gaia_rows]!=prior["frames"]:
    raise ValueError("Pose order differs")
if len(ids)!=len(train) or len(ids)!=len(set(ids)):
    raise ValueError("Previous source census differs")
flux_matrix=np.empty((len(ids),len(gaia_rows),3,2),dtype=float)
response=np.empty((len(ids),len(gaia_rows),2,2),dtype=float)
flat_min=float("inf")
flat_max=0.


def photometer(data, aperture, sky):
    return float((data[aperture]-np.median(data[sky])).sum())


test_data=np.array([100.,100.,1.,1.])
test_ap=np.array([True,True,False,False])
test_sky=~test_ap
if photometer(test_data/.8,test_ap,test_sky)!=247.5:
    raise ValueError("Uniform flat division control failed")

for t,frame in enumerate(gaia_rows):
    raw,_,_=load(by_name[frame["name"]])
    match={m["sourceId"]:m["xyGreen"] for m in frame["matches"]}
    for i,sid in enumerate(ids):
        x,y=np.array(match[sid])*2+.5
        yy,xx=np.meshgrid(np.arange(int(np.floor(y-sky_hi)),int(np.ceil(y+sky_hi))+1),
                          np.arange(int(np.floor(x-sky_hi)),int(np.ceil(x+sky_hi))+1),indexing="ij")
        rr=(xx-x)**2+(yy-y)**2
        data=raw[yy,xx].astype(float)-dark[yy,xx]
        for k,(dy,dx) in enumerate(offsets):
            phase=(yy%2==dy)&(xx%2==dx)
            ap=(rr[phase]<=radius**2)
            sky=(rr[phase]>=sky_lo**2)&(rr[phase]<=sky_hi**2)
            native=data[phase]
            flux_matrix[i,t,0,k]=photometer(native,ap,sky)
            for split,master in enumerate(masters):
                factors=master[k,yy[phase]//2,xx[phase]//2]
                support=factors[ap|sky]
                flat_min=min(flat_min,float(support.min()))
                flat_max=max(flat_max,float(support.max()))
                if not np.all(np.isfinite(support)) or np.any(support<=0):
                    raise ValueError("Nonpositive flat response in a sampled aperture or sky")
                flux_matrix[i,t,split+1,k]=photometer(native/factors,ap,sky)
                response[i,t,split,k]=float(np.median(factors[ap]))

previous=np.asarray(prior["fluxNativeADU"])[:,:,1,1,:]
replay_error=float(np.max(np.abs(previous-flux_matrix[:,:,0,:])))
if replay_error>1e-8 or not np.all(flux_matrix>0):
    raise ValueError(f"Unchanged baseline differs: {replay_error}")
if (~train).sum()<protocol["minimumCompleteHoldout"]:
    raise ValueError("Insufficient independent stars")

combined=flux_matrix.sum(axis=-1)
ratio=combined/np.median(combined,axis=1,keepdims=True)
relative=ratio/np.median(ratio[train],axis=0,keepdims=True)
phase=flux_matrix[:,:,:,0]/flux_matrix[:,:,:,1]
phase/=np.median(phase,axis=1,keepdims=True)


def quantiles(x):
    return [float(v) for v in np.percentile(x,[50,90,95,100])]


holdout=~train
rows=[]
for i,name in enumerate(("darkOnly","flatGroupA","flatGroupB")):
    rows.append(dict(
        variant=name,
        relativeErrorPct=quantiles(100*np.abs(relative[holdout,:,i]-1)),
        greenRatioErrorPct=quantiles(100*np.abs(phase[holdout,:,i]-1)),
        pairedChangeInRelativePct=quantiles(100*np.abs(relative[holdout,:,i]-relative[holdout,:,0])),
    ))

ao=response[holdout,:,0,:]
bo=response[holdout,:,1,:]
track_a=ao/np.median(ao,axis=1,keepdims=True)
track_b=bo/np.median(bo,axis=1,keepdims=True)
report=dict(
    schema="BKL046_M42_GAIA_CFA_FLAT_SPLIT_SENSITIVITY_V1",
    protocolSha256=protocol_pin,
    groupMembers=group_summary,
    unflattenedReplayMaxADU=replay_error,
    flatFactorsInSampledAperturesAndSky=[flat_min,flat_max],
    sources=len(ids),normalizationSources=int(train.sum()),holdoutSources=int(holdout.sum()),
    frames=len(gaia_rows),percentileOrder=[50,90,95,100],
    perPhaseFlatSplitDisagreementPct=quantiles(np.abs(ao/bo-1)*100),
    perPhaseFlatTrackVariationAPct=quantiles(np.abs(track_a-1)*100),
    perPhaseFlatTrackVariationBPct=quantiles(np.abs(track_b-1)*100),
    results=rows,
)
detail=dict(
    sourceIds=ids,trainingMask=train.tolist(),frames=prior["frames"],
    fluxNativeADU=flux_matrix.tolist(),sampledFlatFactors=response.tolist(),
)
for name,value in (("riscontro-flat-gaia-supporto.json",report),("dettaglio-flat-gaia-supporto.json",detail)):
    with (root/name).open("x",encoding="utf-8",newline="\n") as out:
        print(json.dumps(value,indent=2,sort_keys=True),file=out)
print(json.dumps(report))