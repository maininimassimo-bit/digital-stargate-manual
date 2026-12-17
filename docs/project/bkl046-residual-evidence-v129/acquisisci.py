"""Acquire exact public HST 11444 FLCs for a frozen dither preflight."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import file_digest, sha256
import io
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

root = Path(sys.argv[1])
pin = sys.argv[2]
data = (root/"legacy-11444.csv").read_bytes()
assert sha256(data).hexdigest() == pin
rows = [r for r in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))) if r["Proposal ID"]=="11444"]
assert len(rows)==30
choices = sorted((r for r in rows if r["Target Name"]=="NGC104" and r["Filters/Gratings"]=="F606W"
                  and float(r["Exp Time"])==350.), key=lambda r:r["Start Time"])
assert len(choices)==24
pick = choices[:4]
ids = [r["Dataset"].lower() for r in pick]
assert ids == ["iabj01yuq","iabj01yvq","iabj01yxq","iabj01yzq"]
(root/"source").mkdir(exist_ok=True)
plan = dict(schema="BKL046_47TUC_GO11444_DITHER_ACQUISITION_V1", catalogSha256=pin,
            selection="first four chronological 350s F606W exposures of NGC104 among all 24 exact GO-11444 rows",
            selected=pick)
with (root/"acquisition-plan.json").open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(plan,stream,sort_keys=True,indent=2)
    stream.write("\n")


def fetch(rootname):
    assert re.fullmatch(r"iabj01[a-z0-9]{2}q",rootname)
    name = f"{rootname}_flc.fits"
    url = "https://mast.stsci.edu/api/v0.1/Download/file?" + urlencode({"uri":f"mast:HST/product/{name}"})
    path = root/"source"/name
    pending = path.with_suffix(".part")
    total = 0
    with urlopen(url,timeout=50) as response,pending.open("xb") as output:
        assert response.status==200
        while chunk := response.read(1_048_576):
            assert total or chunk.startswith(b"SIMPLE  =")
            total += len(chunk)
            assert total <= 268_435_456
            output.write(chunk)
        assert total>0 and total%2880==0
        length = response.headers.get("Content-Length")
        if length:
            assert total==int(length)
    assert not path.exists()
    pending.rename(path)
    with path.open("rb") as saved:
        digest=file_digest(saved,"sha256").hexdigest()
    print(name,total,digest,flush=True)
    return dict(file=name,url=url,bytes=total,sha256=digest)


with ThreadPoolExecutor(max_workers=4) as pool:
    outputs=list(pool.map(fetch,ids))
raw=(json.dumps(dict(acquisitions=outputs,planSha256=sha256((root/"acquisition-plan.json").read_bytes()).hexdigest()),
                sort_keys=True,indent=2)+"\n").encode()
with (root/"acquisition.json").open("xb") as stream:
    stream.write(raw)
