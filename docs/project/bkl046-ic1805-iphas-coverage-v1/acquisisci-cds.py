from concurrent.futures import ThreadPoolExecutor
import json
from hashlib import sha256
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

sys.path.insert(0, sys.argv[1])
from astropy.coordinates import SkyCoord

root = Path(sys.argv[2])
sky = SkyCoord(l=134.99503641847315, b=0.6423834090116904, unit="deg", frame="galactic").icrs
base = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits"
query = dict(ra=f"{sky.ra.deg:.9f}", dec=f"{sky.dec.deg:.9f}", width=1024, height=1024,
             fov=2.4, projection="TAN", coordsys="icrs", format="fits")

def fetch(band):
    path = root / f"cds-iphas-dr2-{band}.fits"
    url = base + "?" + urlencode(dict(query, hips=f"CDS/P/IPHAS/DR2/{band}"))
    if path.exists():
        raw = path.read_bytes()
    else:
        with urlopen(url, timeout=75) as response:
            raw = response.read(12_000_001)
    if len(raw) >= 12_000_001 or len(raw) < 1024**2 or not raw.startswith(b"SIMPLE  ="):
        raise ValueError(f"Expected a FITS cutout for {band}")
    if not path.exists():
        with path.open("xb") as out:
            out.write(raw)
    return band, dict(filename=path.name, hash=sha256(raw).hexdigest(), source=url, bytes=len(raw))

with ThreadPoolExecutor(max_workers=3) as pool:
    items = dict(pool.map(fetch, ("halpha", "r", "i")))
text = json.dumps(items, sort_keys=True, indent=2) + "\n"
with (root / "acquisizione-cds.json").open("x", encoding="utf-8", newline="\n") as out:
    out.write(text)
print(text)
