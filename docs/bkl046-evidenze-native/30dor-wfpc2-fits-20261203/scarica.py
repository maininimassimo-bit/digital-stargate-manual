from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

root = Path(sys.argv[1])
index = json.loads((root / "prodotti.json").read_bytes())
ids = ("u5bd0305r", "u5bd0306m")
def fetch(identifier):
    row, = [r for r in index[identifier]["products"] if r["filename"] == identifier+"_flt.fits"]
    if row["label"] != "FLT" or not 1 <= row["size"] < 32*1024*1024:
        raise ValueError(f"Unexpected size/type: {identifier}")
    if not row["uri"].startswith("mast:HST/product/") or not row["uri"].endswith("/"+row["filename"]):
        raise ValueError(f"Unexpected product URI: {identifier}")
    url = "https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":row["uri"]})
    with urlopen(url, timeout=30) as reply:
        raw = reply.read(row["size"] + 1)
    if len(raw) != row["size"] or len(raw) % 2880 or not raw.startswith(b"SIMPLE  ="):
        raise ValueError(f"Invalid FITS: {identifier}")
    with (root / row["filename"]).open("xb") as dest:
        dest.write(raw)
    return dict(observation=identifier, url=url, sha256=sha256(raw).hexdigest(),
                bytes=len(raw), name=row["filename"])

with ThreadPoolExecutor(max_workers=2) as pool:
    report = list(pool.map(fetch, ids))
(root / "acquisizione.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
for row in report:
    print(row["name"],row["bytes"],row["sha256"])
