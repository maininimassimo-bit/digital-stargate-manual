"""Replay the MUSE raw saturation rule and map flagged CHAN24 pixels to wavelength."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import sys

out, root, runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

raw_dir=root/"BKL046-30Dor-A826-grezzi-IFU24-20261204"
cal_dir=root/"BKL046-30Dor-A826-mappa-calibrazioni-20261204"
log_dir=root/"BKL046-30Dor-A826-origine-e-archivio-20261204"
pins={
    "raw":"3c2f34e1c4465b6d75f3b1ebde34932946fffc910320ba882c8488ee72b19406",
    "cal":"3025f88bfc3a35f1007b79944d546cc7638c9a3ef65358cc48f27d5da8ed294e",
    "warnings":"1ad1c9f83516c40831c067310ba06b50cadc6e2049c4617c1862ef5d0f0fe113",
}
def checked(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return content

ref=cal_dir/"recipe-reference"
provenance={}
for leaf in ("muse_instrument.h","muse_quality.c","muse_basicproc.c","muse_quadrants.c",
             "muse_tracing.h","muse_wavecalib.c","muse_pixtable.c"):
    first=(ref/"1.6"/leaf).read_bytes()
    if first!=(ref/"1.6.2"/leaf).read_bytes():
        raise ValueError(f"Adjacent recipe sources differ: {leaf}")
    provenance[leaf]=sha256(first).hexdigest()
instrument=(ref/"1.6"/"muse_instrument.h").read_text()
quality=(ref/"1.6"/"muse_quality.c").read_text()
match=re.search(r"kMuseSaturationLimit\s*=\s*(\d+\.)",instrument)
if not match or "> kMuseSaturationLimit" not in quality or "< FLT_EPSILON" not in quality:
    raise ValueError("Detector rule differs")
threshold=float(match[1])

raw=json.loads(checked(raw_dir/"acquisizione.json",pins["raw"]))
cal=json.loads(checked(cal_dir/"riscontro.json",pins["cal"]))["archiveSuggested"]
warnings=json.loads(checked(log_dir/"riscontro.json",pins["warnings"]))["records"]["A826"]["warnings"]
expected={row["raw"]:row["pixels"] for row in warnings}
def table(name):
    record=cal[name]
    with fits.open(cal_dir/f"{name}-calselector.fits",memmap=False) as file:
        checked(cal_dir/f"{name}-calselector.fits",record["sha256"])
        data=file["CHAN24"].data.copy()
        ids=list(data["SliceNo"])
        if sorted(ids)!=list(range(1,49)):
            raise ValueError("Calibration slice set differs")
        return {int(row["SliceNo"]):row for row in data},data.dtype.names

trace, _ = table("TRACE_TABLE")
wave, cols = table("WAVECAL_TABLE")
terms={tuple(map(int,k[3:])):k for k in cols if re.fullmatch(r"wlc\d{2}",k)}
if set(terms)!={(i,j) for i in range(3) for j in range(7)}:
    raise ValueError("Unexpected wavelength polynomial")
bands={"near6568_74":(6568.74-.625,6568.74+.625),
       "lineWindow":(6563.,6574.),"shortCubeSpan":(6535.,6610.),
       "blueContinuum":(6554.,6560.),"redContinuum":(6575.,6581.)}
def measure_one(label,path):
    with fits.open(path,memmap=True) as f:
        if sum(h.name=="CHAN24" for h in f)!=1:
            raise ValueError("Raw IFU identity differs")
        ext=f["CHAN24"]
        raw_image=ext.data
        h=ext.header
        if raw_image.shape!=(4240,4224) or raw_image.dtype.kind!="u":
            raise ValueError("Raw detector geometry differs")
        ny,nx=raw_image.shape
        data=np.empty((4112,4096),dtype=raw_image.dtype)
        if [(h[f"ESO DET OUT{i} X"],h[f"ESO DET OUT{i} Y"]) for i in range(1,5)]!=[(1,1),(4096,1),(4096,4112),(1,4112)]:
            raise ValueError("Quadrant layout differs")
        for i in range(1,5):
            prefix=f"ESO DET OUT{i} "
            qx,qy,px,py=(h[prefix+tag] for tag in ("NX","NY","PRSCX","PRSCY"))
            if (qx,qy,px,py)!=(2048,2056,32,32):
                raise ValueError("Quadrant dimensions differ")
            right=h[prefix+"X"]>1
            top=h[prefix+"Y"]>1
            sx=nx-px-qx if right else px
            sy=ny-py-qy if top else py
            dx,dy=(qx if right else 0),(qy if top else 0)
            data[dy:dy+qy,dx:dx+qx]=raw_image[sy:sy+qy,sx:sx+qx]
        raw_high=int(np.count_nonzero(raw_image>threshold))
        raw_zero=int(np.count_nonzero(raw_image==0))
        yy,xx=np.where((data>threshold)|(data==0))
        values=data[yy,xx]
    x,y=xx.astype(float)+1,yy.astype(float)+1
    lambdas=np.full(len(x),np.nan)
    slice_no=np.zeros(len(x),dtype=np.int16)
    for i in range(1,49):
        row=trace[i]
        left=[float(row[f"tc1_{j:02}"]) for j in range(6)]
        right=[float(row[f"tc2_{j:02}"]) for j in range(6)]
        ys=np.arange(1,4113,dtype=float)
        xl,xr=(np.polynomial.polynomial.polyval(ys,c) for c in (left,right))
        invalid=np.flatnonzero((xl<1)|(xr>4096)|(xl>xr)|(~np.isfinite(xl))|(~np.isfinite(xr)))
        valid_rows=int(invalid[0]) if len(invalid) else 4112
        seen=(yy<valid_rows)&(x>=xl[yy])&(x<=xr[yy])
        if np.any(slice_no[seen]!=0):
            raise ValueError("Marked detector pixels assigned to two slices")
        c=np.zeros((3,7))
        for (u,v),key in terms.items():
            c[u,v]=wave[i][key]
        wavelength=np.polynomial.polynomial.polyval2d(x[seen],y[seen],c)
        if not np.all(np.isfinite(wavelength)):
            raise ValueError("Invalid wavelength evaluation")
        idx=np.flatnonzero(seen)[(wavelength>=3000)&(wavelength<=11000)]
        lambdas[idx]=wavelength[(wavelength>=3000)&(wavelength<=11000)]
        slice_no[idx]=i
    def counts(mask):
        return dict(total=int(mask.sum()),aboveLimit=int(np.count_nonzero(mask&(values>threshold))),
                    zero=int(np.count_nonzero(mask&(values==0))))
    in_band={key:counts((lambdas>=lo)&(lambdas<hi)) for key,(lo,hi) in bands.items()}
    if expected.get(label) is not None and raw_high+raw_zero!=expected[label]:
        raise ValueError("Reconstructed rule does not reproduce the pipeline warning count")
    return dict(raw=label,rawHigh=raw_high,rawZero=raw_zero,reconstructedRawFlags=raw_high+raw_zero,
                warningPixels=expected.get(label),trimmed=counts(np.ones(len(x),bool)),
                mapped=counts(np.isfinite(lambdas)),byWavelength=in_band)

rows=[]
for item in raw["detectorFiles"]:
    path=raw_dir/item["name"]
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=item["sha256"]:
            raise ValueError("Pinned detector input differs")
    rows.append(measure_one(item["id"],path))
result=dict(schema="BKL046_30DOR_IFU24_DETECTOR_WAVELENGTH_V1",pins=pins,adjacentRecipeHelperSha256=provenance,
            strictRawUpperThresholdAdu=threshold,wavelengthBandsAngstrom=bands,records=rows,
            skyProjectionVerified=False,inputPixelWeightsVerified=False,
            saturationCauseEstablished=False,nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
