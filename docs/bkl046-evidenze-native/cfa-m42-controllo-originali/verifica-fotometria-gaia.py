"""Measure relative repeatability on the two native Bayer green sublattices."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
from zipfile import ZipFile

root, decoder, dependencies, vc = map(Path, sys.argv[1:])


def require_pin(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return data


protocol_pin = "b72b1492415d0aa42c229f105bceccc6fca659a074117c787e745734c966b995"
protocol = json.loads(require_pin(root / "protocollo-fotometria-gaia.json", protocol_pin))
manifest = json.loads(require_pin(root / "acquisizione.json", protocol["manifestSha256"]))
gaia = json.loads(require_pin(root / "riscontro-gaia-dr3-avanzato.json", protocol["gaiaMatchesSha256"]))
wheel_pin = "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562"
wheel = decoder / "rawpy-0.25.1-cp312-cp312-win_amd64.whl"
require_pin(wheel, wheel_pin)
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

radii = np.array(protocol["radiiSensorPixels"], dtype=float)
sky_lo, sky_hi = protocol["skyAnnulusSensorPixels"]
exposure = {row["name"]: row for row in manifest["originals"]}
darks = [r for r in exposure.values() if "/darks/" in r["member"]]
if len(darks) != 6 or any((r["iso"], r["exposureFraction"]) != (1600, "30/1") for r in darks):
    raise ValueError("The fixed dark census changed")


def load(row):
    path = root / row["name"]
    require_pin(path, row["sha256"])
    with rawpy.imread(str(path)) as raw:
        visible = raw.raw_image_visible.copy()
        green = raw.raw_colors_visible[:2,:2]
        channels = "".join(chr(raw.color_desc[int(index)]) for index in green.flat)
        if visible.shape != (2602,3908) or channels != "RGGB":
            raise ValueError(f"Unexpected Bayer geometry: {row['name']}")
        return visible, int(raw.white_level)


def cut(visible, master, wx, wy, white):
    x0, x1 = int(np.floor(wx-sky_hi)), int(np.ceil(wx+sky_hi))+1
    y0, y1 = int(np.floor(wy-sky_hi)), int(np.ceil(wy+sky_hi))+1
    if not (x0>=0 and y0>=0 and x1<=visible.shape[1] and y1<=visible.shape[0]):
        return None, "outside"
    x,y = np.meshgrid(np.arange(x0,x1),np.arange(y0,y1))
    dist2 = (x-wx)**2+(y-wy)**2
    raw = visible[y0:y1,x0:x1].astype(float)
    inputs = (raw, raw-master[y0:y1,x0:x1])
    sky = (dist2>=sky_lo**2)&(dist2<=sky_hi**2)
    if np.any(raw[dist2<=max(radii)**2]>=white-16):
        return None, "saturated"
    measurement=np.empty((2,len(radii),2),dtype=float)
    for k, image in enumerate(inputs):
        for phase in (0,1):
            parity = ((y%2)==phase)&((x%2)==1-phase)
            bg = image[sky & parity]
            if len(bg)<35:
                return None, "annulus"
            center = np.median(bg)
            sigma = max(1.0,1.4826*np.median(np.abs(bg-center)))
            for n, radius in enumerate(radii):
                ap = image[(dist2<=radius**2)&parity]
                signal = float((ap-center).sum())
                if signal/(sigma*np.sqrt(len(ap))) < protocol["minPhaseApertureSNRProxy"]:
                    return None, "belowSNRProxy"
                measurement[k,n,phase]=signal
    return measurement, None


# A symmetric synthetic aperture has equal green flux, including after a constant dark.
yy,xx=np.meshgrid(np.arange(64),np.arange(64),indexing="ij")
synthetic=np.full((64,64),1000,dtype=np.uint16)
synthetic[(xx-31.5)**2+(yy-31.5)**2<=4]+=160
check,error=cut(synthetic,np.full(synthetic.shape,123.),31.5,31.5,12000)
if error or not np.all(check==check[0,0,0]) or check[0,0,0]<=0:
    raise ValueError("Synthetic green aperture control failed")

# Median is computed only once. The original sensor pixels remain untouched.
dark_stack=np.stack([load(row)[0] for row in darks],axis=0)
master=np.median(dark_stack,axis=0).astype(np.float32)
del dark_stack

series=gaia["results"]
ids=sorted(set.intersection(*(set(m["sourceId"] for m in r["matches"]) for r in series)))
if len(ids)!=187 or len(series)!=16:
    raise ValueError("The fixed source census changed")
index={sid:i for i,sid in enumerate(ids)}
cube=np.full((len(ids),len(series),2,len(radii),2),np.nan)
reasons=Counter()
rejected_sources=Counter()
for f, frame in enumerate(series):
    row=exposure[frame["name"]]
    if (row["iso"],row["exposureFraction"])!=(1600,"30/1"):
        raise ValueError("Exposure does not match the dark group")
    raw,white=load(row)
    coords=np.array([match["xyGreen"] for match in frame["matches"]])*2+.5
    for j, match in enumerate(frame["matches"]):
        sid=match["sourceId"]
        if sid not in index:
            continue
        x,y=coords[j]
        separations=np.linalg.norm(coords-coords[j],axis=1)
        separations[j]=np.inf
        if separations.min()<protocol["knownNeighborMinSensorPixels"]:
            error="nearGaiaNeighbor"
        else:
            flux,error=cut(raw,master,x,y,white)
            if error is None:
                cube[index[sid],f]=flux
                continue
        reasons[error]+=1
        rejected_sources[sid]+=1

keep=np.isfinite(cube).all(axis=(1,2,3,4))
kept=[sid for sid,k in zip(ids,keep) if k]
measurements=cube[keep]
train=np.array([sha256(sid.encode("ascii")).digest()[0]%2==0 for sid in kept],dtype=bool)
test=~train
if train.sum()<protocol["minimumTrainingSources"] or test.sum()<protocol["minimumTestSources"]:
    raise ValueError(f"Insufficient paired census: {train.sum()} train, {test.sum()} test")

summed=measurements.sum(axis=-1)
baseline=np.median(summed,axis=1,keepdims=True)
relative=summed/baseline
throughput=np.median(relative[train],axis=0)
response=relative[test]/throughput
phase_ratio=measurements[test,:,:,:,0]/measurements[test,:,:,:,1]
phase_relative=phase_ratio/np.median(phase_ratio,axis=1,keepdims=True)
dark_change=(summed[test,:,1,:]/summed[test,:,0,:]-1)*100


def quantiles(x):
    return [float(v) for v in np.percentile(x,[10,50,90,95,100])]


summary=[]
for n,radius in enumerate(radii):
    for k,variant in enumerate(("raw","medianDark")):
        summary.append(dict(
            variant=variant,radiusSensorPixels=int(radius),
            testAbsoluteRelativeErrorPercent=quantiles(np.abs(response[:,:,k,n]-1)*100),
            testAbsolutePhaseRatioErrorPercent=quantiles(np.abs(phase_relative[:,:,k,n]-1)*100),
            testPerSourcePeakToPeakPercent=quantiles(np.ptp(response[:,:,k,n],axis=1)*100),
            trainingGainRangePercent=[float(100*(throughput[:,k,n].min()-1)),
                                      float(100*(throughput[:,k,n].max()-1))],
            pairedDarkChangePercent=quantiles(dark_change[:,:,n]) if k==1 else None
        ))

report=dict(
    schema="BKL046_M42_GAIA_CFA_RELATIVE_PHOTOMETRY_V1",
    protocolSha256=protocol_pin,decoderWheelSha256=wheel_pin,numpy=np.__version__,
    startingCommonGaia=len(ids),frames=len(series),kept=len(kept),
    train=int(train.sum()),test=int(test.sum()),exclusionEvents=dict(reasons),
    syntheticExpectedPhaseFlux=float(check[0,0,0]),
    quantileOrder=[10,50,90,95,100],measurementsCompared=summary
)
with (root/"riscontro-fotometria-gaia.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True),file=out)
audit=dict(
    sourceIds=kept,trainingMask=train.tolist(),frames=[r["name"] for r in series],
    excludedSources=dict(rejected_sources),darkFrames=[r["name"] for r in darks],
    axes=["source","frame","rawOrDark","radius","greenPhase"],fluxNativeADU=measurements.tolist()
)
with (root/"dettaglio-fotometria-gaia.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(audit,separators=(",",":"),sort_keys=True),file=out)
print(json.dumps(report))