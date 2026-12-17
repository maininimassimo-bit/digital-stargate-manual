"""Retrieve bounded public GIRAFFE LR6 frames and verify their fibre tables."""
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import subprocess
import urllib.parse
import urllib.request

root,runtime,out=map(Path,sys.argv[1:4])
sys.path.insert(0,str(runtime))
from astropy.io import fits

from datetime import datetime
giraffe=list(csv.DictReader((root/"eso-giraffe-configurazioni-valide.csv").open(newline="",encoding="utf-8-sig")))
uves=list(csv.DictReader((root/"eso-uves-configurazioni-valide.csv").open(newline="",encoding="utf-8-sig")))
fibre=[r for r in uves if r["ins_mode"]=="FIBRE" and r["grat_wlen"]=="580.0"]
if len(fibre)!=24:
    raise ValueError(f"Unexpected UVES fibre census: {len(fibre)}")
def instant(row):
    return datetime.fromisoformat(row["date_obs"].replace("Z","+00:00"))
candidates=[]
for obs in fibre:
    choices=[]
    for rec in giraffe:
        if rec["prog_id"]==obs["prog_id"] and rec["target"]==obs["target"] and rec["ins_mode"]=="MED":
            delta=abs((instant(rec)-instant(obs)).total_seconds())
            if delta<=120:
                choices.append((delta,rec))
    if len(choices)!=1:
        raise ValueError(f"{obs['dp_id']}: expected one simultaneous GIRAFFE frame, got {len(choices)}")
    delay,rec=choices[0]
    candidates.append({**rec,"pairedUves":obs["dp_id"],"pairTimestampSeparationSeconds":delay})
if len({r["dp_id"] for r in candidates})!=len(fibre):
    raise ValueError("Nonunique GIRAFFE/UVES pairing")
def work(rec):
    key=rec["dp_id"]
    if re.fullmatch(r"GIRAF\.\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+",key) is None:
        raise ValueError(f"Invalid candidate ID: {key}")
    local=key.replace(":","_")+".fits"
    dest=root/local
    url="https://dataportal.eso.org/dataPortal/file/"+urllib.parse.quote(key,safe=".")
    try:
        local_reuse=dest.exists()
        if local_reuse:
            content=dest.read_bytes()
        else:
            with urllib.request.urlopen(url,timeout=40) as response:
                content=response.read(40*1024**2+1)
        transfer_sha=None if local_reuse else hashlib.sha256(content).hexdigest()
        if content.startswith(b"\x1f\x9d"):
            unpack=subprocess.run([r"C:\Program Files\Git\usr\bin\gzip.exe","-dc"],input=content,
                                  capture_output=True,timeout=25,check=True)
            content=unpack.stdout
        if len(content)>40*1024**2 or not (content.startswith(b"SIMPLE  =") or content.startswith(b"\x1f\x8b")):
            raise ValueError(f"No bounded FITS from archive: {len(content)} bytes")
        with fits.open(BytesIO(content),memmap=False) as ff:
            hd=ff[0].header
            if hd.get("ARCFILE","").removesuffix(".fits.Z").removesuffix(".fits")!=key or abs(hd["HIERARCH ESO INS GRAT WLEN"]-float(rec["ins_grat_wlen"]))>.3:
                raise ValueError(f"Instrument header differs: {hd.get('ARCFILE')}, {hd.get('HIERARCH ESO INS GRAT WLEN')}")
            fibre=[]
            for e in ff:
                if isinstance(e,fits.BinTableHDU):
                    fibre.append({"name":e.name,"rows":len(e.data),"columns":[{"name":col.name,"unit":col.unit} for col in e.columns]})
            if not fibre:
                raise ValueError("Missing fibre table")
            if not dest.exists():
                with dest.open("xb") as f:
                    f.write(content)
            r={"id":key,"url":url,"file":local,"sha256":hashlib.sha256(content).hexdigest(),
               "bytes":len(content),"transferSha256":transfer_sha,"program":rec["prog_id"],"slit":rec["ins_slit_name"],"pairedUves":rec["pairedUves"],"pairTimestampSeparationSeconds":rec["pairTimestampSeparationSeconds"],"fitsTables":fibre}
            print(key,rec["ins_slit_name"],len(content),[(x["name"],x["rows"]) for x in fibre],flush=True)
            return r
    except (OSError,ValueError,subprocess.SubprocessError) as err:
        print(key,"ERROR",str(err),flush=True)
        return {"id":key,"url":url,"program":rec["prog_id"],"slit":rec["ins_slit_name"],"pairedUves":rec["pairedUves"],"pairTimestampSeparationSeconds":rec["pairTimestampSeparationSeconds"],"error":str(err)}

with ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(work,candidates))
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(results,f,indent=2,sort_keys=True)
    f.write("\n")




