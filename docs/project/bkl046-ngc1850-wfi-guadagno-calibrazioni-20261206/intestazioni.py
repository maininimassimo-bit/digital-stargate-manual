from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import html
import json
from pathlib import Path
import re
import sys
import urllib.request

root = Path(sys.argv[1])
rows = list(csv.DictReader((root/"calibrazioni.csv").read_text(encoding="utf-8-sig").splitlines()))
flats = [
    r for r in rows if r["prog_id"] == "69.D-0275(A)" and r["dp_type"] == "FLAT,SCREEN"]
assert len(flats) == 27
bias_ids = [
    "WFI.2002-09-24T20:32:07.534","WFI.2002-09-24T20:33:10.633",
    "WFI.2002-09-25T20:46:05.220","WFI.2002-09-25T20:47:21.922",
]
lookup = {r["dp_id"]:r for r in rows}
assert all(lookup[key]["dp_type"] == "BIAS" for key in bias_ids)
folder = root/"headers"
folder.mkdir(exist_ok=True)


def header(row):
    name = row["dp_id"]
    path = folder / (name.replace(":","-")+".html")
    url = "https://archive.eso.org/hdr?DpId="+name
    if not path.exists():
        with urllib.request.urlopen(url,timeout=25) as response:
            data = response.read(500001)
        assert len(data) <= 500000
        with path.open("xb") as f:
            f.write(data)
    raw = path.read_bytes()
    source = html.unescape(re.sub(r"<[^>]+>","",raw.decode("utf-8",errors="replace")))
    exp = re.findall(r"(?m)^\s*EXPTIME\s*=\s*([0-9.]+)",source)
    if not exp:
        raise ValueError(f"{name}: no exposure header")
    return dict(id=name, exposureSeconds=float(exp[0]), type=row["dp_type"],
                sha256=sha256(raw).hexdigest(),
                archiveAccessUrl=row["access_url"])


with ThreadPoolExecutor(4) as pool:
    outputs=list(pool.map(header, [*flats, *(lookup[k] for k in bias_ids)]))
with (root/"riscontro-intestazioni.json").open("x", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(outputs,indent=2)+"\n")
for r in outputs:
    print(r["id"],r["exposureSeconds"])
