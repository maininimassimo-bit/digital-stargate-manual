"""Acquire the six registered stellar cutouts without resampling."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

work = Path(sys.argv[1])
raw = (work / "protocollo-spettri.json").read_bytes()
if sha256(raw).hexdigest() != "c877ab18d8dfbd29694fd412c0698bdc0af0a7398d823e33791a18590b350885":
    raise ValueError("Spectral protocol changed")
p = json.loads(raw)
endpoint = "https://dataportal.eso.org/dataPortal/soda/sync"

def acquire(task):
    index, case = task
    fields = {"ID":case["product"], "BAND":p["spectralBandMeters"],
              "CIRCLE":" ".join(format(v,".15g") for v in [*case["center"], p["radiusDegrees"]])}
    with urlopen(endpoint + "?" + urlencode(fields), timeout=55) as reply:
        raw = reply.read(15_000_001)
    if not raw.startswith(b"SIMPLE  =") or len(raw) > 15_000_000 or len(raw) % 2880:
        raise ValueError("Bounded FITS required")
    name = f"spettro-{index}.fits"
    with (work / name).open("xb") as out:
        out.write(raw)
    return dict(name=name, product=case["product"], sourceId=case["sourceId"],
                circle=fields["CIRCLE"], bytes=len(raw), sha256=sha256(raw).hexdigest())

with ThreadPoolExecutor(max_workers=2) as pool:
    records = list(pool.map(acquire, enumerate(p["cases"], 1)))
with (work / "acquisizione-spettri.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump(records, out, indent=2)
    out.write("\n")
print(f"{len(records)} verified FITS envelopes")