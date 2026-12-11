from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

root=Path(__file__).parent
raw=(root/"riscontro.json").read_bytes()
assert sha256(raw).hexdigest()=="b12df1694e5b85fddad6de75be9cb16fe57786c756825d2e9d64a43b4e07dcf5"
candidates=json.loads(raw)["grids"]["64"]["candidateAdditionalNights"][:3]
assert len(candidates)==3
prefix="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/"


def acquire(row):
    stamp,field,ccd,q=row["rfid"].split("/")
    assert stamp.isdecimal() and len(stamp)==14 and stamp.startswith("2025") and (field,ccd,q)==("282","8","1")
    path=root/f"ztf_{stamp}_{int(field):06d}_zr_c{int(ccd):02d}_o_q{int(q)}_mskimg.fits"
    url=f"{prefix}{stamp[:4]}/{stamp[4:8]}/{stamp[8:]}/{path.name}"
    cut=f"{url}?center={row['ra']},{row['dec']}&size=3600arcsec&gzip=false"
    trials=[]
    for suffix, link in (("full",url),("cut",cut)):
        part=path.with_suffix("."+suffix+".part")
        if part.exists() or path.exists():
            raise ValueError(f"{path.name}: destination exists")
        proc=subprocess.run(["curl.exe","--fail","--silent","--show-error","--max-time","85",
                             "--output",str(part),link],capture_output=True,timeout=90)
        if proc.returncode:
            trials.append(dict(url=link,code=proc.returncode,diagnostic=proc.stderr.decode("utf8","replace").strip()))
            continue
        assert part.stat().st_size>2880
        with part.open("rb") as stream:
            assert stream.read(8)==b"SIMPLE  "
        part.rename(path)
        return dict(rfid=row["rfid"],file=path.name,url=link,bytes=path.stat().st_size,
                    sha256=sha256(path.read_bytes()).hexdigest(),trials=trials)
    return dict(rfid=row["rfid"],file=path.name,trials=trials)


with ThreadPoolExecutor(max_workers=3) as pool:
    result=list(pool.map(acquire,candidates))
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
    out.write("\n")
print(sum("sha256" in row for row in result), "archives read",flush=True)
