"""Download the public processing trailers for the four GO-17905 replications."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

root = Path(sys.argv[1])
exposures = ("ifk901utq", "ifk901uvq", "ifk901uxq", "ifk901uzq")


def fetch(exposure):
    name = exposure + "_trl.fits"
    url = "https://mast.stsci.edu/api/v0.1/Download/file?" + urlencode({"uri": "mast:HST/product/" + name})
    with urlopen(url, timeout=25) as response:
        raw = response.read(2_000_001)
        assert response.status == 200 and 0 < len(raw) <= 2_000_000
    with (root / name).open("xb") as stream:
        stream.write(raw)
    return exposure, dict(file=name, url=url, bytes=len(raw), sha256=sha256(raw).hexdigest())


with ThreadPoolExecutor(max_workers=4) as pool:
    report = dict(pool.map(fetch, exposures))
with (root / "acquisition.json").open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(report, stream, indent=2, sort_keys=True)
    stream.write("\n")
print(json.dumps(report))
