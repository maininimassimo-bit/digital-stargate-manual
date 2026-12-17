"""Measure the raw sky excess at the preselected OH pair with independent IFUs."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import sys

root, work, runtime, output=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

cat=root/"BKL046-30Dor-A826-mappa-calibrazioni-20261204"
record=(cat/"riscontro.json").read_bytes()
if sha256(record).hexdigest()!="3025f88bfc3a35f1007b79944d546cc7638c9a3ef65358cc48f27d5da8ed294e":
    raise ValueError("Calibration inventory changed")
cal=json.loads(record)["archiveSuggested"]
sources={}
for name in ("TRACE_TABLE","WAVECAL_TABLE"):
    path=cat/f"{name}-calselector.fits"
    if sha256(path.read_bytes()).hexdigest()!=cal[name]["sha256"]:
        raise ValueError(f"{name} changed")
    sources[name]=path
acq=(work/"riscontro.json").read_bytes()
sky,=[r for r in json.loads(acq)["records"] if r["role"]=="SKY"]
path=work/sky["file"]
with path.open("rb") as stream:
    if file_digest(stream,"sha256").hexdigest()!=sky["sha256"]:
        raise ValueError("Raw sky changed")

pair_center=(6568.774+6568.786)/2
positions=np.arange(1,4113,dtype=float)
controls=(-8.,-4.,4.,8.)
tests=(0.,*controls)
def trim(ext):
    image=ext.data
    header=ext.header
    if image.shape!=(4240,4224) or image.dtype.kind!="u":
        raise ValueError("Raw detector dimensions differ")
    expected=[(1,1),(4096,1),(4096,4112),(1,4112)]
    if [(header[f"ESO DET OUT{i} X"],header[f"ESO DET OUT{i} Y"]) for i in range(1,5)]!=expected:
        raise ValueError("Raw quadrant orientations differ")
    trimmed=np.empty((4112,4096),dtype=image.dtype)
    for i,(dx,dy) in enumerate(expected,1):
        p=f"ESO DET OUT{i} "
        if tuple(header[p+k] for k in ("NX","NY","PRSCX","PRSCY"))!=(2048,2056,32,32):
            raise ValueError("Quadrant geometry differs")
        right=dx>1
        top=dy>1
        sx=4224-32-2048 if right else 32
        sy=4240-32-2056 if top else 32
        x,y=(2048 if right else 0),(2056 if top else 0)
        trimmed[y:y+2056,x:x+2048]=image[sy:sy+2056,sx:sx+2048]
    return trimmed

def extract_table(table, sibling, img):
    s=int(table["SliceNo"])
    if s!=int(sibling["SliceNo"]):
        raise ValueError("Trace and wavelength slice identities differ")
    left,right=[np.polynomial.polynomial.polyval(positions,[table[f"tc{side}_{j:02}"] for j in range(6)])
                for side in (1,2)]
    bad=np.flatnonzero((left<1)|(right>4096)|(left>=right)|(~np.isfinite(left))|(~np.isfinite(right)))
    last=bad[0] if len(bad) else len(positions)
    y=positions[:last]
    center=(left[:last]+right[:last])/2
    coeff=np.zeros((3,7))
    for k in sibling.array.names:
        if re.fullmatch(r"wlc\d{2}",k):
            i,j=map(int,k[3:])
            coeff[i,j]=sibling[k]
    # The full valid rows with a generous wavelength guard account for the field tilt.
    estimate=np.polynomial.polynomial.polyval2d(center,y,coeff)
    use=abs(estimate-pair_center)<80.
    yy=y[use].astype(int)
    # Use the central 70% of each trace to reduce edge and inter-slice contamination.
    half=(right[yy-1]-left[yy-1])*.35
    c=center[yy-1]
    seeds=np.floor(c).astype(int)[:,None]+np.arange(-60,61)[None,:]
    central=(abs(seeds-c[:,None])<=half[:,None])&(seeds>=1)&(seeds<=4096)
    rows,cols=np.where(central)
    x=seeds[rows,cols]
    y=yy[rows]
    wavelengths=np.polynomial.polynomial.polyval2d(x,y,coeff)
    counts=img[y-1,x-1].astype(float)
    okay=np.isfinite(wavelengths)&(counts>0)&(counts<=65500)
    wavelengths,counts=wavelengths[okay],counts[okay]
    values={}
    for shift in tests:
        distance=wavelengths-(pair_center+shift)
        core=abs(distance)<=.625
        blue=(distance>=-2.5)&(distance<=-1.25)
        red=(distance>=1.25)&(distance<=2.5)
        if min(core.sum(),blue.sum(),red.sum())<8:
            raise ValueError(f"Insufficient raw sampling for slice {s}")
        difference=np.median(counts[core])-.5*(np.median(counts[blue])+np.median(counts[red]))
        values[str(shift)]=dict(deltaAdu=float(difference),support=[int(core.sum()),int(blue.sum()),int(red.sum())])
    return dict(slice=s,values=values)

results=[]
with fits.open(path,memmap=True) as raw:
    for ifu in (1,24):
        name=f"CHAN{ifu:02}"
        with fits.open(sources["TRACE_TABLE"],memmap=False) as t, fits.open(sources["WAVECAL_TABLE"],memmap=False) as w:
            traces={int(row["SliceNo"]):row for row in t[name].data}
            waves={int(row["SliceNo"]):row for row in w[name].data}
            if set(traces)!=set(waves) or set(waves)!=set(range(1,49)):
                raise ValueError("Incomplete calibrated slice set")
            image=trim(raw[name])
            rows=[extract_table(traces[i],waves[i],image) for i in range(1,49)]
        aggregate={}
        for shift in tests:
            values=np.array([r["values"][str(shift)]["deltaAdu"] for r in rows])
            aggregate[str(shift)]=dict(medianAdu=float(np.median(values)),positive=int((values>0).sum()),
                                        q10Adu=float(np.quantile(values,.1)),q90Adu=float(np.quantile(values,.9)))
        results.append(dict(channel=name,aggregate=aggregate,slices=rows))
report=dict(schema="BKL046_A826_RAW_SKY_OH_DIAGNOSTIC_V1",acquisitionReportSha256=sha256(acq).hexdigest(),
            skySha256=sky["sha256"],centerAirAngstrom=pair_center,fixedControlOffsetsAngstrom=controls,
            rows=results,processedWithHistoricalSkyRecipe=False,residualCauseEstablished=False)
with output.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
