from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

source, out = map(Path, sys.argv[1:])
manifest = json.loads(source.read_bytes())
keepers = {"j6ko02jfq","j6ko02jgq","j6ko02hwq","j6ko02hxq"}
rows = [r for r in manifest["exposures"] if r["root"] in keepers]
if {r["root"] for r in rows} != keepers or len(rows) != len(keepers):
    raise ValueError("Incomplete pinned selection")

def download(row):
    root, url = row["root"], row["url"]
    target = out / f"{root}_flt.fits"
    scratch = target.with_suffix(".partial")
    total = 0
    digest = sha256()
    with urlopen(Request(url, headers={"Accept-Encoding":"identity"}), timeout=45) as response:
        length = int(response.headers["Content-Length"])
        if response.status != 200 or response.url != url or not 1_000_000 < length <= 200_000_000:
            raise ValueError((root, response.status, length))
        prefix = response.read(28800)
        if sha256(prefix).hexdigest() != row["sha256"]:
            raise ValueError(f"{root} differs from pinned FITS prefix")
        with scratch.open("xb") as file:
            file.write(prefix)
            total += len(prefix)
            digest.update(prefix)
            while chunk := response.read(2**20):
                total += len(chunk)
                if total > length:
                    raise ValueError(f"{root} exceeds Content-Length")
                digest.update(chunk)
                file.write(chunk)
        if total != length or total % 2880:
            raise ValueError(f"{root} incomplete")
        etag = response.headers.get("ETag")
    with scratch.open("rb") as file:
        check = sha256()
        while chunk := file.read(2**20):
            check.update(chunk)
    if check.digest() != digest.digest():
        raise ValueError(f"{root} reread differs")
    if target.exists():
        raise FileExistsError(target)
    scratch.rename(target)
    return {"root":root,"url":url,"file":target.name,"bytes":total,"sha256":digest.hexdigest(),
            "prefixSha256":row["sha256"],"etag":etag}

with ThreadPoolExecutor(max_workers=4) as pool:
    records=list(pool.map(download, rows))
(out/"fits-manifest.json").write_text(json.dumps(records,indent=2),encoding="utf-8")
print(json.dumps({"files":len(records),"bytes":sum(r["bytes"] for r in records)}))