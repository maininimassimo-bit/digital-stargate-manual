"""Archive the two public EFOSC2 spectra and retain orientation metadata."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import urllib.parse
import urllib.request

root,runtime,out=map(Path,sys.argv[1:4])
sys.path.insert(0,str(runtime))
from astropy.io import fits

ids=["EFOSC.2004-12-17T03:59:23.787","EFOSC.2004-12-18T02:12:43.935"]
def acquire(id):
    filename=id.replace(":","_")+".fits"
    path=root/filename
    url="https://dataportal.eso.org/dataPortal/file/"+urllib.parse.quote(id,safe=".")
    with urllib.request.urlopen(url,timeout=30) as f:
        blob=f.read(32*1024**2+1)
    if len(blob)>32*1024**2:
        raise ValueError(f"{id}: oversized payload")
    transfer=hashlib.sha256(blob).hexdigest()
    if blob.startswith(b"\x1f\x9d"):
        blob=subprocess.run([r"C:\Program Files\Git\usr\bin\gzip.exe","-dc"],input=blob,capture_output=True,check=True,timeout=25).stdout
    if len(blob)>40*1024**2 or not blob.startswith(b"SIMPLE  ="):
        raise ValueError(f"{id}: invalid FITS")
    with fits.open(BytesIO(blob),memmap=False) as ff:
        primary=ff[0].header
        if not primary["ARCFILE"].startswith(id):
            raise ValueError("Unexpected archive identity")
        keys={k:primary[k] for k in primary
              if k in {"RA","DEC","OBJECT","INSTRUME","MJD-OBS","CRVAL1","CRVAL2","CDELT1","CDELT2","CROTA2",
                       "CTYPE1","CTYPE2","CD1_1","CD1_2","CD2_1","CD2_2"}
              or any(x in k for x in ("ROT","POSANG","INS SLIT","INS GRIS","TEL TARG","TEL POS"))}
    if not path.exists():
        with path.open("xb") as f:
            f.write(blob)
    digest=hashlib.sha256(blob).hexdigest()
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Readback mismatch")
    return {"id":id,"file":filename,"sha256":digest,"transferSha256":transfer,"url":url,"orientationHeaders":keys}

with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(acquire,ids))
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(records,f,indent=2,sort_keys=True)
    f.write("\n")
print(json.dumps(records))
