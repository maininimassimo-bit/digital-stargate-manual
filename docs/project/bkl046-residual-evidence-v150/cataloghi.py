"""Query each visible cone at the 2016 default and the nominal observing epoch."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

root, deps = map(Path, sys.argv[1:])
sys.path[:0] = [str(root), str(deps)]
from astropy.io import fits
from riscontro import open_inputs

protocol = json.loads((root / "protocollo.json").read_bytes())
planned = [(obs, record["visibleQuery"], mode)
           for obs, record in open_inputs(root, protocol, fits) for mode in ("default", "observed")]


def fetch(task):
    obs, visible, mode = task
    query = dict(visible)
    if mode == "observed":
        query["EPOCH"] = protocol["nominalEpoch"]
    url = "https://gsss.stsci.edu/webservices/vo/CatalogSearch.aspx?" + urlencode(query)
    with urlopen(url, timeout=25) as response:
        raw = response.read(12_000_001)
        assert response.status == 200 and raw.startswith(b"#Objects found") and 0 < len(raw) <= 12_000_000
    name = f"{obs}-{mode}.csv"
    with (root / name).open("xb") as stream:
        stream.write(raw)
    return name, dict(url=url, bytes=len(raw), sha256=sha256(raw).hexdigest())


with ThreadPoolExecutor(max_workers=4) as pool:
    receipts = dict(pool.map(fetch, planned))
with (root / "cataloghi.json").open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(receipts, stream, indent=2, sort_keys=True)
    stream.write("\n")
