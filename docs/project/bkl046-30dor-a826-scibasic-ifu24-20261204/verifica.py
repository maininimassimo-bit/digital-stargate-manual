"""Verify the guest TAR extent and selected products before archiving them."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import shutil
import sys
import tarfile

work, runtime, archive=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io.fits import open as open_fits

lines=(work/"boot-serial.log").read_text(encoding="utf-8")
if not re.search(r"(?m)^DSG_SCIBASIC_OK\s*$",lines) or re.search(r"(?m)^DSG_SCIBASIC_ABORT",lines):
    raise ValueError("Guest did not confirm successful output")
size_match=re.search(r"(?m)^DSG_TAR_BYTES=(\d+)$",lines)
digest_match=re.search(r"(?m)^([a-f0-9]{64})  result\.tar$",lines)
if not size_match or not digest_match:
    raise ValueError("Missing transfer proof")
size=int(size_match[1])
if not 0<size<2**30:
    raise ValueError("Unexpected transfer size")
left=size
checksum=sha256()
with (work/"output.raw").open("rb") as stream:
    while left:
        data=stream.read(min(4*1024*1024,left))
        if not data:
            raise EOFError("Guest TAR extent")
        checksum.update(data)
        left-=len(data)
if checksum.hexdigest()!=digest_match[1]:
    raise ValueError("Guest TAR hash mismatch")
expected={"PIXTABLE_SKY_0001-24.fits","SKY_RED_0001-24.fits","products.sha256",
          "recipe-help.txt","execution.log","rss-samples-kib.txt","exit-code.txt"}
with tarfile.open(work/"output.raw",mode="r:") as tar:
    entries=tar.getmembers()
    if len(entries)!=len(expected) or {e.name for e in entries}!=expected or any(
        not e.isfile() or e.size<=0 or e.offset_data+e.size>size for e in entries
    ):
        raise ValueError("TAR inventory differs")
    for e in entries:
        with tar.extractfile(e) as source, (archive/e.name).open("xb") as out:
            shutil.copyfileobj(source,out,1024*1024)

if (archive/"exit-code.txt").read_text().strip()!="0":
    raise ValueError("Nonzero recipe exit")
products={}
for line in (archive/"products.sha256").read_text().splitlines():
    digest,name=line.split("  ",1)
    if name not in expected or not name.endswith(".fits") or name in products:
        raise ValueError("Unexpected product hash name")
    path=archive/name
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=digest:
            raise ValueError(f"FITS hash mismatch: {name}")
    with open_fits(path,memmap=True) as f:
        f.verify("exception")
        products[name]={"sha256":digest,"bytes":path.stat().st_size,
                        "extensions":[{"name":h.name,"shapeFITS":[h.header[f"NAXIS{i}"] for i in range(1,h.header["NAXIS"]+1)],"type":type(h).__name__} for h in f]}
        if name.startswith("PIXTABLE"):
            columns={h.name.lower():h.data for h in f[1:] if h.data is not None}
            if "lambda" in columns:
                wave,flux,variance=(np.asarray(columns[key]).reshape(-1) for key in ("lambda","data","stat"))
                if not (wave.size==flux.size==variance.size and wave.size>0):
                    raise ValueError("Inconsistent pixtable columns")
                good=np.isfinite(wave)&np.isfinite(flux)&np.isfinite(variance)&(variance>=0)
                if not good.any():
                    raise ValueError("No valid pixel table rows")
                products[name]["finiteNonnegativeRows"]=int(good.sum())
                products[name]["wavelengthMinMaxAngstrom"]=[float(wave[good].min()),float(wave[good].max())]
if set(products)!={n for n in expected if n.endswith(".fits")}:
    raise ValueError("Missing FITS proof")
rss=[int(v) for v in (archive/"rss-samples-kib.txt").read_text().splitlines()]
report=dict(ifu=24,source="ESO historical sky exposure",muse="2.8.7",scope="sky scibasic, isolated Linux guest",
            historicalExactReplay=False,pixInsightStarted=False,candidateSkyLsf=True,
            peakSampledRssKiB=max(rss),archiveSha256=digest_match[1],archiveBytes=size,products=products)
with (archive/"riscontro.json").open("x",encoding="utf-8") as out:
    json.dump(report,out,indent=2,sort_keys=True,allow_nan=False)
print(json.dumps(report,sort_keys=True))
