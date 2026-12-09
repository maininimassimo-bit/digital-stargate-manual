from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(__file__).parent
catalog=Path(sys.argv[1])
with catalog.open("rb") as stream:
    assert file_digest(stream,"sha256").hexdigest()=="d4033c40d659ef50deaac6d20c2109832a09d998acafc2662fe9403074b09d55"
with catalog.open(newline="") as stream:
    rows={r["filefracday"]:r for r in csv.DictReader(stream)}
choices=("20250716273877","20250810210637","20250804301400","20250821261389")
prefix="https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/"


def acquire(item):
    stamp, kind=item
    row=rows[stamp]
    parent=f"{stamp[:4]}/{stamp[4:8]}/{stamp[8:]}/"
    name=f'ztf_{stamp}_{int(row["field"]):06d}_zr_c{int(row["ccdid"]):02d}_o_q{row["qid"]}_{kind}.fits'
    errors=[]
    with tempfile.TemporaryDirectory(dir=root) as scratch:
        for size in (1200, 1100):
            url=f"{prefix}{parent}{name}?center=270.675,-22.9716666667&size={size}arcsec&gzip=false"
            path=Path(scratch)/name
            result=subprocess.run(["curl.exe","--silent","--show-error","--fail","--max-time","24","--output",str(path),url],
                                  capture_output=True,timeout=30)
            if result.returncode:
                errors.append(dict(size=size,code=result.returncode,diagnostic=result.stderr.decode("utf8","replace").strip()))
                continue
            with path.open("rb") as stream:
                assert stream.read(8)==b"SIMPLE  "
                stream.seek(0)
                digest=file_digest(stream,"sha256").hexdigest()
            complete=root/f"{size}-{name}"
            path.rename(complete)
            return dict(stamp=stamp,kind=kind,file=complete.name,url=url,sha256=digest,bytes=complete.stat().st_size,trials=errors)
    return dict(stamp=stamp,kind=kind,trials=errors)


if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(acquire,((s,k) for s in choices for k in ("sciimg","mskimg"))))
    with (root/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(results,out,indent=2,sort_keys=True)
        out.write("\n")
    print(sum("sha256" in row for row in results), "products retrieved",flush=True)

