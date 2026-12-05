from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor

root, output = map(Path, sys.argv[1:])
manifest = root / "BKL046-F656N-HH24-M76-NGC6888-20261205/products.json"
raw = manifest.read_bytes()
pin = "28bc27d2ebcee2b8c3bfe76b95f75f27a11c813f8496c2557c9e4e632f3b1266"
assert sha256(raw).hexdigest() == pin
exposures = ("ifiv01leq","ifiv01lmq","ifiv01lqq","ifiv02ifq","ifiv02iiq")
names = {f"{key}_{kind}.fits" for key in ("ifiv01040","ifiv02020") for kind in ("jif","jit")}
names.update(f"{exposure}_trl.fits" for exposure in exposures)
catalogue = {r["filename"]:r for r in json.loads(raw)["products"] if r["filename"] in names and r["access"]=="PUBLIC"}
assert set(catalogue)==names

def download(filename):
    row = catalogue[filename]
    key = filename.split("_")[0]
    urls = (f"https://stpubdata.s3.amazonaws.com/hst/public/ifiv/{key}/{filename}",
            "https://mast.stsci.edu/api/v0.1/Download/file?"+urllib.parse.urlencode(dict(uri=row["jdaviz_uri"])))
    for url in urls:
        try:
            with urllib.request.urlopen(url,timeout=25) as response:
                limit = int(row["size"]) + (65536 if filename.endswith("_trl.fits") else 0)
                payload = response.read(limit+1)
        except HTTPError as exc:
            if exc.code!=404:
                raise
            continue
        assert payload[:8]==b"SIMPLE  " and len(payload)%2880==0 and 0<len(payload)<=limit
        if not filename.endswith("_trl.fits"):
            assert len(payload)==row["size"]
        path=output/filename
        if path.exists():
            assert path.read_bytes()==payload
        else:
            with path.open("xb") as stream:
                stream.write(payload)
        return {"filename":filename,"dataset":row["dataset"],"url":url,"size":len(payload),
                "catalogueSize":row["size"],"sha256":sha256(payload).hexdigest()}
    raise FileNotFoundError(filename)

with ThreadPoolExecutor(max_workers=4) as pool:
    records=list(pool.map(download,sorted(catalogue)))
with (output/"ingressi.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps({"productResponseSha256":pin,"files":records},indent=2,sort_keys=True),file=out)