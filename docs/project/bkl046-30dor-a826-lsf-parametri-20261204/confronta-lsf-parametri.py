"""Compare the parameter-table LSF path used in A826 to the dated sky candidate."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import tarfile

root, work, runtime, output = map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

def get(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"Different content: {path.name}")
    return data

sources={}
releases={
    "1.6":"6c4715cd3e3a1a9986a319a256ccbbdb0d992931c8ada342c1de40635bed44d6",
    "1.6.2":"a4e3ad0074d4487e65631b539ae64efc950aab7a881b79f0ee8e97e6e7802a4a",
}
for ver,pin in releases.items():
    path=root/"BKL046-30Dor-A826-mappa-calibrazioni-20261204"/f"muse-kit-{ver}.tar.gz"
    with tarfile.open(fileobj=BytesIO(get(path,pin))) as outer:
        inner=outer.extractfile(f"muse-kit-{ver}/muse-{ver}.tar.gz").read()
        with tarfile.open(fileobj=BytesIO(inner)) as core:
            sources[ver]=core.extractfile(f"muse-{ver}/muse/muse_lsf_params.c").read()
if len(set(sources.values()))!=1:
    raise ValueError("Sibling implementations differ")
src=sources["1.6"].decode()
match=re.search(r"res->lambda_ref = (\d+);",src)
if not match or "aLambda - aLsfParams->lambda_ref" not in src or 'Loaded (merged) slice LSF params' not in src:
    raise ValueError("Unsupported LSF algorithm")
ref_wavelength=int(match[1])

log_pin="c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39"
log=get(root/"BKL046-30Dor-A826-origine-e-archivio-20261204"/"pipeline-A826.log",log_pin).decode()
loads=[dict(stage=block,leaf=path.rsplit("/",1)[1]) for block,path in
       re.findall(r'^\[([^]]+)\].*Loaded \(merged\) slice LSF params from "([^"]+)"',log,re.M)]
sky=[r for r in loads if r["stage"].endswith("_sky.rblog")]
science=[r for r in loads if r["stage"].endswith("_pst.rblog")]
if len(sky)!=1 or len(science)!=4 or "141201A" not in sky[0]["leaf"] or any("140901A" not in r["leaf"] for r in science):
    raise ValueError("Historical loading path changed")
pins={
    "candidate":"de485d67f8b4ea4c7aca650854b3f819513b049ed93f166f8db1a3e364e57b11",
}
parent=root/"BKL046-30Dor-A826-tabelle-effettive-ESO-20261204"
record=get(parent/"riscontro-calibrazioni.json","b049e64409a36bcbed5cdf27ad536b4b9d192d96066aa06354eaa02abc820499")
lsf,=[r for r in json.loads(record)["candidateFiles"] if r["category"]=="LSF_PROFILE"]
pins["science"]=lsf["sha256"]
archives={
    "candidate":get(work/"LSF-WFM-E-kit-1.0.fits",pins["candidate"]),
    "science":get(parent/lsf["archivedFile"],pins["science"]),
}
def table(blob):
    result={}
    with fits.open(BytesIO(blob),memmap=False) as hdus:
        for i in range(1,25):
            entries=hdus[f"CHAN{i:02}.SLICE_PARAM"].data
            expected={(i,s) for s in range(1,49)}
            found={(int(row["ifu"]),int(row["slice"])) for row in entries}
            if len(entries)!=48 or found!=expected:
                raise ValueError("IFU and slice identities differ")
            for row in entries:
                result[(i,int(row["slice"]))]=row["lsf_width"].astype(float)
    return result

calibrations={role:table(value) for role,value in archives.items()}
if set(calibrations["science"])!=set(calibrations["candidate"]):
    raise ValueError("Different slice sets")
def stats(arr):
    return dict(count=len(arr), min=float(np.min(arr)), median=float(np.median(arr)),
                medianAbsolute=float(np.median(np.abs(arr))), max=float(np.max(arr)))
rows=[]
for wave in (6568.74,7000.):
    for scope in ("all","IFU24"):
        ids=sorted(key for key in calibrations["science"] if scope=="all" or key[0]==24)
        widths={k:np.asarray([np.polynomial.polynomial.polyval(wave-ref_wavelength,traces[idx]) for idx in ids])
                for k,traces in calibrations.items()}
        if not all(np.all(np.isfinite(arr)) and np.all(arr>0) for arr in widths.values()):
            raise ValueError("Invalid LSF width")
        delta=widths["candidate"]-widths["science"]
        rows.append(dict(wavelengthAngstrom=wave,selection=scope,scienceWidth=stats(widths["science"]),
                         candidateWidth=stats(widths["candidate"]),candidateMinusScience=stats(delta),
                         relativeDifferencePercent=stats(delta/widths["science"]*100)))
report=dict(schema="BKL046_A826_SKY_LSF_PARAMETER_PATH_V1",
            archivedLogSha256=log_pin, historicalLsfLoads=loads, inputPins=pins,
            adjacentReleaseSourceSha256=sha256(sources["1.6"]).hexdigest(),
            widthReferenceWavelength=ref_wavelength, rows=rows,
            historicalInputByteIdentityProven=False,widthParameterIsFullKernelFwhm=False,
            adjacentPipelineRan=False,scientificClosures=0)
with output.open("x", encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
