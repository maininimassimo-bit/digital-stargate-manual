"""Acquire preselected all six LMC FLCs from GO-11444."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import file_digest,sha256
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

root=Path(sys.argv[1])
raw=(root/"catalogo.csv").read_bytes()
digest=sha256(raw).hexdigest()
assert digest==sys.argv[2]
catalog=[row for row in csv.DictReader(StringIO(raw.decode("utf-8-sig"))) if row["Proposal ID"]=="11444" and row["Target Name"]=="LMC-FIELD-1"]
assert len(catalog)==6 and all(r["Filters/Gratings"]=="F606W" and float(r["Exp Time"])==349 for r in catalog)
pick=sorted(catalog,key=lambda r:r["Start Time"])
assert [r["Dataset"] for r in pick]==["IABJ02A6Q","IABJ02A7Q","IABJ02A9Q","IABJ02ABQ","IABJ02ADQ","IABJ02AFQ"]
plan=dict(catalogSha256=digest,selection="all six public GO-11444 F606W LMC-FIELD-1 exposures; use earliest as anchor",selected=pick)
with (root/"acquisition-plan.json").open("x",encoding="utf-8",newline="\n") as file:
    json.dump(plan,file,indent=2,sort_keys=True)
    file.write("\n")
(root/"source").mkdir(exist_ok=True)


def download(item):
    name=item["Dataset"].lower()+"_flc.fits"
    uri="mast:HST/product/"+name
    url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":uri})
    path=root/"source"/name
    pending=path.with_suffix(".part")
    total=0
    with urlopen(url,timeout=40) as response,pending.open("xb") as output:
        assert response.status==200
        while chunk:=response.read(1_048_576):
            assert total or chunk.startswith(b"SIMPLE  =")
            total+=len(chunk)
            assert total<=268_435_456
            output.write(chunk)
        assert total>0 and total%2880==0
        n=response.headers.get("Content-Length")
        if n:
            assert total==int(n)
    assert not path.exists()
    pending.rename(path)
    with path.open("rb") as file:
        digest=file_digest(file,"sha256").hexdigest()
    print(name,total,digest,flush=True)
    return dict(file=name,uri=uri,bytes=total,sha256=digest,seconds=float(item["Exp Time"]))


with ThreadPoolExecutor(max_workers=4) as pool:
    receipts=list(pool.map(download,pick))
with (root/"acquisition.json").open("x",encoding="utf-8",newline="\n") as file:
    json.dump(dict(planSha256=sha256((root/"acquisition-plan.json").read_bytes()).hexdigest(),entries=receipts),
              file,indent=2,sort_keys=True)
    file.write("\n")
