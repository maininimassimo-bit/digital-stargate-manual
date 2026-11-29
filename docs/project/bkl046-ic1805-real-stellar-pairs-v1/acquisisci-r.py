from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen

base, upstream, reusable=map(Path,sys.argv[1:])
rows=json.loads((upstream/"candidati.json").read_bytes())["rows"]
headers=json.loads((upstream/"acquisizione-header.json").read_bytes())
selected={"375000-3","375003-3","375072-1","598852-3","370635-3","370638-4"}
results=[]
for row in rows:
    key=f'{row["run"]}-{row["ccd"]}'
    if key not in selected:
        continue
    receipt=headers[key]
    leaf=f"r{key}.fits.fz"
    prior=reusable/leaf
    remote=receipt["url"]
    if prior.exists():
        raw=prior.read_bytes()
    else:
        with urlopen(remote,timeout=40) as f:
            raw=f.read(20_000_001)
    if len(raw)>20_000_000 or len(raw)%2880 or sha256(raw[:receipt["bytes"]]).hexdigest()!=receipt["sha256"]:
        raise ValueError("Full frame does not match archived FITS header")
    with (base/leaf).open("xb") as f:
        f.write(raw)
    results.append(dict(row,file=leaf,sha256=sha256(raw).hexdigest(),url=remote))
if len(results)!=6:
    raise ValueError("Unexpected CCD inventory")
with (base/"acquisizione-r.json").open("x",encoding="utf-8",newline="\n") as f:
    f.write(json.dumps(results,indent=2,sort_keys=True)+"\n")
print(len(results))
