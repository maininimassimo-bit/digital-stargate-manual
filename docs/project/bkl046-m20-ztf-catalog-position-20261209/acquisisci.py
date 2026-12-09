from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

root=Path(__file__).parent
raw=(root/"riscontro.json").read_bytes()
assert sha256(raw).hexdigest()=="e1495216f7e8c58b22e1e56c4cdaa71eb0b812e53d201b2353c95d1874401108"
rows=json.loads(raw)["topIndependentNights"]
assert len(rows)==3
prefix="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/"
sources=[]
for row in rows:
    stamp=row["filefracday"]
    assert stamp.isdecimal() and len(stamp)==14 and stamp.startswith("2025")
    label=f'ztf_{stamp}_{row["field"]:06d}_zr_c{row["ccd"]:02d}_o_q{row["quadrant"]}'
    parent=f"{prefix}{stamp[:4]}/{stamp[4:8]}/{stamp[8:]}/"
    sources.extend((label+"_"+suffix,parent+label+"_"+suffix,stamp) for suffix in ("sciimg.fits","mskimg.fits"))
assert len(set(sources))==len(sources)==6


def acquire(item):
    filename,url,stamp=item
    trials=[]
    for size in (1800,900):
        leaf=f"{size}-{filename}"
        path=root/leaf
        part=path.with_suffix(".part")
        if part.exists() or path.exists():
            raise ValueError(f"{leaf}: destination exists")
        query=f"{url}?center=270.675,-22.9716666667&size={size}arcsec&gzip=false"
        proc=subprocess.run(["curl.exe","--fail","--silent","--show-error","--max-time","40",
                             "--output",str(part),query],capture_output=True,timeout=45)
        if proc.returncode:
            trials.append(dict(url=query,code=proc.returncode,diagnostic=proc.stderr.decode("utf8","replace").strip()))
            continue
        assert part.stat().st_size>2880
        with part.open("rb") as stream:
            assert stream.read(8)==b"SIMPLE  "
        part.rename(path)
        return dict(stamp=stamp,product=filename,file=leaf,url=query,requestedSizeArcsec=size,
                    bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest(),trials=trials)
    return dict(stamp=stamp,product=filename,trials=trials)


with ThreadPoolExecutor(max_workers=4) as pool:
    result=list(pool.map(acquire,sources))
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
    out.write("\n")
print(sum("sha256" in row for row in result), "archives read",flush=True)
