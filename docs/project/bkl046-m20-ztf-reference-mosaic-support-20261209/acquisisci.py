from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

root=Path(__file__).parent
manifest=root/"singole-riscontro.json"
assert sha256(manifest.read_bytes()).hexdigest()=="78683a6e2f77d0aaacc610a7e2b42f645c07b23bfa1fddc0403c60cd0f681107"
rows=json.loads(manifest.read_bytes())["coverage"]["64"]["allNightUnion"]["contributors"]
base="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/"
sources=[]
for row in rows:
    stamp,field,ccd,q=row["rfid"].split("/")
    assert stamp.isdecimal() and len(stamp)==14 and stamp.startswith("2025")
    label=f"ztf_{stamp}_{int(field):06d}_zr_c{int(ccd):02d}_o_q{int(q)}"
    prefix=f"{base}{stamp[:4]}/{stamp[4:8]}/{stamp[8:]}/"
    sources.extend((label+"_"+suffix,prefix+label+"_"+suffix) for suffix in ("sciimg.fits","mskimg.fits"))
assert len(set(sources))==len(sources)==8


def fetch(pair):
    leaf,url=pair
    path=root/leaf
    part=path.with_suffix(".open")
    if part.exists() or path.exists():
        raise ValueError(f"{leaf}: destination exists")
    call=subprocess.run([shutil.which("curl.exe"),"--fail","--silent","--show-error",
                         "--retry","1","--retry-delay","1","--max-time","60",
                         "--output",str(part),url],capture_output=True,timeout=125)
    if call.returncode:
        return dict(file=leaf,url=url,exitCode=call.returncode,diagnostic=call.stderr.decode("utf8","replace").strip())
    assert part.stat().st_size>2880
    with part.open("rb") as stream:
        assert stream.read(8)==b"SIMPLE  "
    part.rename(path)
    return dict(file=leaf,url=url,bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())


with ThreadPoolExecutor(max_workers=4) as pool:
    report=list(pool.map(fetch,sources))
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")
print(sum("sha256" in row for row in report), "of",len(report),"products read",flush=True)
