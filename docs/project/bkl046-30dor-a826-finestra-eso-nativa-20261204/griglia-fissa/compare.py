"""Read back native results and compare fixed-grid core voxels."""
import gzip
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

log, inputs, runtime, archive = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io.fits import open as open_fits

lines=log.read_text(encoding="utf-8",errors="strict")
if not re.search(r"(?m)^DSG_WINDOW_OK\s*$",lines) or re.search(r"(?m)^DSG_WINDOW_ABORT",lines):
    raise ValueError("Guest did not confirm all jobs")
if "Non-unique FITS key" in lines:
    raise ValueError("Guest reported non-unique FITS keys")
setup=json.loads(inputs.read_text())
core=setup["corePlanesZeroBased"]
shape=tuple(setup["gridShapeZYX"])
all_cases={}
wcs_reference=None
reference=None
for name in ("reference","kernel","complete","unpadded"):
    block=re.search(fr"(?s)DSG_CUBE_BEGIN {name}\n(.*?)DSG_CUBE_END {name}",lines)
    printed=re.search(fr"(?m)^([a-f0-9]{{64}})  {name}/DATACUBE_FINAL\.fits$",lines)
    if not block or not printed:
        raise ValueError(f"Missing guest output: {name}")
    echo = re.compile(r"\[\s*\d+\.\d+\] cloud-init\[\d+\]: "
                      + re.escape(f"{printed[1]}  {name}/DATACUBE_FINAL.fits"))
    payload = "".join(line for line in block[1].splitlines() if not echo.fullmatch(line))
    raw = gzip.decompress(b64decode(payload, validate=True))
    digest=sha256(raw).hexdigest()
    if digest!=printed[1]:
        raise ValueError(f"Serial transfer differs: {name}")
    path=archive/f"{name}.fits"
    with path.open("xb") as file:
        file.write(raw)
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f"Archive readback differs: {name}")
    with open_fits(path,memmap=True) as hdus:
        hdus.verify("exception")
        data,stat=(hdus[key] for key in ("DATA","STAT"))
        if data.data.shape!=shape or stat.data.shape!=shape:
            raise ValueError(f"Different output shape: {name}: {data.data.shape}")
        wcs_keys=[f"{prefix}{i}" for prefix in ("CRPIX","CRVAL","CTYPE","CUNIT")
                  for i in range(1,4)]
        wcs_keys+=[f"CD{i}_{j}" for i in range(1,4) for j in range(1,4)]
        for part in (data,stat):
            if any(part.header.count(key)!=1 for key in wcs_keys):
                raise ValueError(f"Non-unique WCS keys: {name}")
        wcs={key:data.header[key] for key in wcs_keys}
        if any(stat.header[key]!=val for key,val in wcs.items()):
            raise ValueError(f"DATA and STAT WCS differ: {name}")
        if (wcs["CRVAL3"],wcs["CRPIX3"],wcs["CD3_3"])!=(6563.73876953125,4.0,1.25):
            raise ValueError(f"Unexpected spectral target: {name}")
        if wcs_reference is None:
            wcs_reference=wcs
        elif wcs!=wcs_reference:
            raise ValueError(f"Different output WCS: {name}")
        plane_data,plane_stat=(part.data[core].copy() for part in (data,stat))
        mask=np.isfinite(plane_data)&np.isfinite(plane_stat)
        dq=hdus["DQ"].data[core].copy() if "DQ" in hdus else None
    if reference is None:
        reference=(plane_data,plane_stat,mask,dq)
        if not 0<mask.sum()<mask.size:
            raise ValueError("Reference support degenerate")
    ref_data,ref_stat,ref_mask,ref_dq=reference
    common=mask&ref_mask
    if (dq is None)!=(ref_dq is None):
        raise ValueError(f"Different DQ representation: {name}")
    all_cases[name]=dict(
        sha256=digest, outputBytes=len(raw), dataSupported=int(mask.sum()),
        maskDifferent=int(np.count_nonzero(mask!=ref_mask)),
        fluxDifferentOnCommon=int(np.count_nonzero(plane_data[common]!=ref_data[common])),
        varianceDifferentOnCommon=int(np.count_nonzero(plane_stat[common]!=ref_stat[common])),
        dqDifferent=None if dq is None else int(np.count_nonzero(dq!=ref_dq)),
        maxAbsoluteFluxDifference=float(np.max(np.abs(plane_data[common]-ref_data[common]))))
report=dict(nativeEsoRex="3.13.6",nativeMuse="2.8.7",inputs=setup,verifiedWcs=wcs_reference,
            gridVoxels=int(np.prod(shape)),coreVoxels=int(np.prod(shape[1:])*len(core)),cases=all_cases,
            originalA826PixelTablesUsed=False,measuredHistorical161=False)
with (archive/"riscontro.json").open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps(all_cases,sort_keys=True))
