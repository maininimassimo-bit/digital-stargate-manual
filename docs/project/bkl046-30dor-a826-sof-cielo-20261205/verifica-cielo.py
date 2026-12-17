"""Read back native sky FITS products and verify convergence and input coverage."""
import argparse
from base64 import b64decode
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import tarfile

parser=argparse.ArgumentParser()
parser.add_argument("serial",type=Path)
parser.add_argument("runtime",type=Path)
parser.add_argument("archive",type=Path)
parser.add_argument("--pilot-raw",type=Path)
parser.add_argument("--sealed-manifest",type=Path)
args=parser.parse_args()
pilot=args.pilot_raw is not None
if pilot==(args.sealed_manifest is not None):
    raise ValueError("Supply the pilot block image or the sealed full manifest")
sys.path.insert(0,str(args.runtime))
import numpy as np
from astropy.io.fits import open as open_fits

lines=args.serial.read_text(encoding="utf-8").splitlines()
def unique(pattern):
    found=[m[1] for l in lines if (m:=re.fullmatch(pattern,l))]
    if len(found)!=1:
        raise ValueError(f"No unique serial marker: {pattern}")
    return found[0]

tar_digest=unique(r"([0-9a-f]{64})  result\.tar")
if pilot:
    if lines.count("DSG_SKY_PILOT_OK")!=1:
        raise ValueError("Guest did not confirm pilot transfer and recipe exit")
    length=int(unique(r"DSG_SKY_PILOT_TAR_BYTES=(\d+)"))
    if not 0<length<16*1024**2:
        raise ValueError("Pilot TAR outside the readback bounds")
    with args.pilot_raw.open("rb") as file:
        raw=file.read(length)
    generic={"packages.txt","plugin.sha256"}
    manifest=None
else:
    if lines.count("DSG_SKY_OK")!=1 or lines.count("DSG_SKY_INPUT_VERIFIED")!=1:
        raise ValueError("Guest did not confirm full execution and input hashes")
    start=lines.index("DSG_SKY_TAR_BEGIN")
    end=lines.index("DSG_SKY_TAR_END")
    if end<=start or lines.count("DSG_SKY_TAR_BEGIN")!=1 or lines.count("DSG_SKY_TAR_END")!=1:
        raise ValueError("Invalid serial frame")
    duplicate=re.compile(r"\[\s*\d+\.\d+\] cloud-init\[\d+\]: "+re.escape(tar_digest+"  result.tar"))
    pieces=[line for line in lines[start+1:end] if not duplicate.fullmatch(line)]
    if not pieces or any(re.fullmatch(r"[A-Za-z0-9+/=]{1,72}",line) is None for line in pieces):
        raise ValueError("Unexpected content in serial payload")
    with gzip.GzipFile(fileobj=io.BytesIO(b64decode("".join(pieces),validate=True))) as stream:
        raw=stream.read(16*1024**2+1)
    if not 0<len(raw)<16*1024**2:
        raise ValueError("Full TAR outside the readback bounds")
    length=len(raw)
    generic={"counters-before.txt","counters-after.txt","memory-samples.txt","fit-status.txt","packages.txt","plugin.sha256"}
    manifest_bytes=args.sealed_manifest.read_bytes()
    manifest=json.loads(manifest_bytes)
    if not (manifest["allInputsVerified"] and manifest["allScibasicStagesCompleted"]
            and manifest["verifiedIfus"]==24 and not manifest["missingIfus"]):
        raise ValueError("Incomplete sky input manifest")

if len(raw)!=length or sha256(raw).hexdigest()!=tar_digest:
    raise ValueError("TAR mismatch")
products={"SKY_IMAGE.fits","SKY_MASK.fits","SKY_SPECTRUM.fits","SKY_LINES.fits","SKY_CONTINUUM.fits"}
expected=products|generic|{"products.sha256","execution.log","exit-code.txt"}
with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as tar:
    entries=tar.getmembers()
    if {m.name for m in entries}!=expected or len(entries)!=len(expected) or any(
        not m.isfile() or not 0<m.size or m.offset_data+m.size>length for m in entries
    ):
        raise ValueError("Unexpected readback inventory")
    files={m.name:tar.extractfile(m).read() for m in entries}

if files["exit-code.txt"].strip()!=b"0":
    raise ValueError("Nonzero process exit")
plugin=files["plugin.sha256"].decode().split()[0]
if plugin!="aeb194aafc439c5c32ae86ae00b8001708f2faad4a25e4e5ee71aebd60980db4":
    raise ValueError("Guest sky recipe differs from the Debian binary audited earlier")
log=files["execution.log"].decode()
legacy=re.findall(r'Loaded \(merged\) slice LSF params from "([^"]+)"',log)
legacy_loaded=len(legacy)==1 and legacy[0].endswith("/MU_GLSP_141201A_lsf_profile_slow_wfm-e.fits")
fails=re.findall(r"Master sky fit failed with error code (\d+): ([^\r\n]+)",log)
starts=log.count("Starting master sky fit")
successes=log.count("Master sky fit finished successfully.")
if fails:
    fit="NOT_CONVERGED"
elif starts==successes==1 and log.index("Starting master sky fit")<log.index("Master sky fit finished successfully."):
    fit="CONVERGED_IN_RECIPE_LOG"
else:
    fit="NO_UNAMBIGUOUS_RESULT"
if not pilot and (files["fit-status.txt"].decode().strip()!=fit or unique(r"DSG_SKY_FIT_STATE=(\w+)")!=fit):
    raise ValueError("Guest fit label differs from archived log")
channels=re.findall(r'Loading pixel table "[^"\r\n]*/PIXTABLE_SKY_0001-(\d{2})\.fits"',log)
expected_channels={23,24} if pilot else set(range(1,25))
if len(channels)!=len(expected_channels) or {int(n) for n in channels}!=expected_channels:
    raise ValueError("Recipe loaded a different set of IFUs")
declared={}
for line in files["products.sha256"].decode().splitlines():
    digest,name=line.split("  ",1)
    if name not in products or name in declared or sha256(files[name]).hexdigest()!=digest:
        raise ValueError(f"Product digest mismatch: {name}")
    declared[name]=digest
if declared.keys()!=products:
    raise ValueError("Missing hashes")

def filtered_table(hdus):
    tables=[h.data for h in hdus if h.data is not None and h.data.dtype.names
            and "lambda" in h.data.dtype.names]
    if len(tables)!=1:
        raise ValueError("No unique wavelength table")
    return tables[0]

metrics={}
for name,digest in sorted(declared.items()):
    with open_fits(io.BytesIO(files[name]),memmap=False) as hdus:
        hdus.verify("exception")
        values=dict(sha256=digest,bytes=len(files[name]))
        if name in {"SKY_IMAGE.fits","SKY_MASK.fits"}:
            data=np.asarray(hdus["DATA"].data if name=="SKY_IMAGE.fits" else hdus[0].data)
            if data.ndim!=2 or not data.size:
                raise ValueError(f"Missing image extent: {name}")
            values["shapeYX"]=list(data.shape)
            if name=="SKY_MASK.fits":
                keys,counts=np.unique(data,return_counts=True)
                values["histogram"]={str(int(k)):int(n) for k,n in zip(keys,counts,strict=True)}
                if not set(keys).issubset({0,1}) or not {0,1}<=set(keys):
                    raise ValueError("Sky mask must include selected and excluded pixels")
        else:
            table=filtered_table(hdus)
            wavelength=np.asarray(table["lambda"])
            if not wavelength.size or not np.isfinite(wavelength).all() or (
                name!="SKY_LINES.fits" and not np.all(np.diff(wavelength)>0)
            ):
                raise ValueError(f"Invalid wavelength values: {name}")
            column="data" if name=="SKY_SPECTRUM.fits" else "flux"
            levels=np.asarray(table[column])
            good=np.isfinite(levels)
            if column=="data":
                variance=np.asarray(table["stat"])
                good&=np.isfinite(variance)&(variance>=0)
            if "dq" in table.dtype.names:
                good&=np.asarray(table["dq"])==0
            values.update(rows=int(levels.size),finiteAcceptableRows=int(good.sum()),
                          wavelengthMinMaxAngstrom=[float(wavelength.min()),float(wavelength.max())])
            if not good.any():
                raise ValueError(f"No usable numeric samples: {name}")
        metrics[name]=values
if metrics["SKY_IMAGE.fits"]["shapeYX"]!=metrics["SKY_MASK.fits"]["shapeYX"]:
    raise ValueError("Mask shape does not match sky image")
candidate=not pilot and fit=="CONVERGED_IN_RECIPE_LOG" and legacy_loaded
result=dict(scope="two real calibrated IFUs, restricted band" if pilot else "all 24 IFUs, complete band",
            processExitCode=0,fitState=fit,fitErrors=[{"code":int(code),"message":msg} for code,msg in fails],
            recipeSha256=plugin,legacyLsfFallbackObserved=legacy_loaded,usedIfus=sorted(expected_channels),
            tarSha256=tar_digest,tarBytes=length,metrics=metrics,
            fullManifestSha256=None if pilot else sha256(manifest_bytes).hexdigest(),
            readyForControlledDownstreamComparison=candidate,
            historicalLsfIdentityProved=False,scientificEquivalenceVerified=False)
args.archive.mkdir(exist_ok=True)
for name,data in files.items():
    path=args.archive/name
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Archived member differs: {name}")
    else:
        with path.open("xb") as file:
            file.write(data)
with (args.archive/"verifica-cielo.json").open("x",encoding="utf-8") as file:
    json.dump(result,file,indent=2,sort_keys=True)
print(json.dumps(result,sort_keys=True))
