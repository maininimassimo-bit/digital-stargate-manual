"""Verify the guest TAR, FITS products and the actual LSF loading branch."""
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import re
import sys
import tarfile

work,runtime,archive=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io.fits import open as open_fits

lines=(work/"serial.log").read_text(encoding="utf-8").splitlines()
if lines.count("DSG_SKY_PILOT_TRANSFERRED")!=1:
    raise ValueError("Guest did not confirm the transfer")
size_lines=[line.split("=",1)[1] for line in lines if line.startswith("DSG_SKY_PILOT_TAR_BYTES=")]
digests=[line.split()[0] for line in lines if re.fullmatch(r"[a-f0-9]{64}  result\.tar",line)]
if len(size_lines)!=1 or len(digests)!=1:
    raise ValueError("Ambiguous transfer metadata")
size=int(size_lines[0])
if not 0<size<64*1024**2:
    raise ValueError("Output outside the guest disk bound")
with (work/"output.raw").open("rb") as file:
    payload=file.read(size)
if len(payload)!=size or sha256(payload).hexdigest()!=digests[0]:
    raise ValueError("Guest result bytes differ from serial hash")

common={"products.sha256","execution.log","packages.txt","plugin.sha256","exit-code.txt"}
products={"SKY_IMAGE.fits","SKY_MASK.fits","SKY_SPECTRUM.fits","SKY_LINES.fits","SKY_CONTINUUM.fits"}
with tarfile.open(fileobj=io.BytesIO(payload),mode="r:") as tar:
    entries=tar.getmembers()
    names={e.name for e in entries}
    if names not in (common,common|products) or len(names)!=len(entries) or any(
        not e.isfile() or e.size<0 or e.offset_data+e.size>size for e in entries
    ):
        raise ValueError("Unexpected guest result members")
    for e in entries:
        path=archive/e.name
        with tar.extractfile(e) as source:
            data=source.read()
        if path.exists():
            if path.read_bytes()!=data:
                raise ValueError(f"Existing archive member differs: {e.name}")
        else:
            with path.open("xb") as target:
                target.write(data)

log=(archive/"execution.log").read_text()
result=int((archive/"exit-code.txt").read_text().strip())
plugin=(archive/"plugin.sha256").read_text().split()[0]
if plugin!="aeb194aafc439c5c32ae86ae00b8001708f2faad4a25e4e5ee71aebd60980db4":
    raise ValueError("Guest recipe binary differs from the accepted package")
legacy=re.findall(r'Loaded \(merged\) slice LSF params from "([^"]+)"',log)
expected="/mnt/dsg-sky-pilot/MU_GLSP_141201A_lsf_profile_slow_wfm-e.fits"
fallback=(legacy==[expected])
numerical_errors=[{"code":int(code),"message":message} for code,message in
                  re.findall(r"Master sky fit failed with error code (\d+): ([^\r\n]+)",log)]
stats={}
if result==0:
    if lines.count("DSG_SKY_PILOT_OK")!=1 or names!=common|products or not fallback:
        raise ValueError("Recipe completion or legacy LSF fallback lacks evidence")
    declared={}
    for line in (archive/"products.sha256").read_text().splitlines():
        digest,name=line.split("  ",1)
        if name not in products or name in declared:
            raise ValueError("Unexpected product hash")
        declared[name]=digest
    if declared.keys()!=products:
        raise ValueError("Incomplete product hashes")
    for leaf,pin in declared.items():
        path=archive/leaf
        with path.open("rb") as file:
            if file_digest(file,"sha256").hexdigest()!=pin:
                raise ValueError(f"Different product: {leaf}")
        with open_fits(path,memmap=True) as hdus:
            hdus.verify("exception")
            stats[leaf]=dict(
                sha256=pin,bytes=path.stat().st_size,
                extensions=[{"name":h.name,"naxis":h.header["NAXIS"],
                             "shapeFITS":[h.header[f"NAXIS{axis}"] for axis in range(1,h.header["NAXIS"]+1)]} for h in hdus],
            )
            if leaf=="SKY_MASK.fits":
                mask_arrays=[np.asarray(h.data) for h in hdus if h.data is not None and h.data.ndim==2]
                if not mask_arrays:
                    raise ValueError("Sky mask has no image extent")
                histogram={int(key):int(count) for key,count in zip(*np.unique(mask_arrays[0],return_counts=True),strict=True)}
                stats[leaf]["maskValues"]=histogram
            if leaf=="SKY_SPECTRUM.fits":
                tables=[h.data for h in hdus if h.data is not None and getattr(h.data.dtype,"names",None)]
                table=next(table for table in tables if "lambda" in table.dtype.names)
                wavelength=np.asarray(table["lambda"])
                if not len(wavelength) or not np.isfinite(wavelength).all():
                    raise ValueError("Invalid wavelength scale")
                stats[leaf]["wavelengthMinMaxAngstrom"]=[float(wavelength.min()),float(wavelength.max())]
                stats[leaf]["wavelengthRows"]=int(wavelength.size)
report=dict(ifu=[23,24],requestedWavelengthAngstrom=[6535,6605],processExitCode=result,
            legacyLsfFallbackObserved=fallback,verifiedDebianRecipeSha256=plugin,
            candidateLsfHistoricalIdentityProved=False,fullSkyModelProved=False,
            reportedNumericalErrors=numerical_errors, readBackTarSha256=digests[0],readBackTarBytes=size,products=stats)
with (archive/"riscontro.json").open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps(report,sort_keys=True))
