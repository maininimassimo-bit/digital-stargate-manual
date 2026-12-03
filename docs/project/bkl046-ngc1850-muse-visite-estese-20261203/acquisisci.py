"""Acquire bounded continuum cutouts for the frozen ESO product list."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


root = Path(sys.argv[1])
raw = (root / "protocollo.json").read_bytes()
if sha256(raw).hexdigest() != "ec0b23356382e2e8b2555165adc1bf2f0281b6e200cb624f911bac4e126f457d":
    raise ValueError("Frozen ESO protocol differs")
p = json.loads(raw)


def acquire(task):
    i, product = task
    fields = {"ID":product["product"], "CIRCLE":p["fieldCircle"], "BAND":p["fieldBandMeters"]}
    url = p["sora"] + "?" + urlencode(fields)
    result = dict(product=product["product"], index=i)
    try:
        with urlopen(url, timeout=30) as reply:
            payload = reply.read(15_000_001)
            result["httpStatus"] = reply.status
        if not payload.startswith(b"SIMPLE  =") or len(payload) > 15_000_000 or len(payload) % 2880:
            raise ValueError("SODA did not return a bounded FITS")
        leaf = f"campo-{i}.fits"
        with (root / leaf).open("xb") as out:
            out.write(payload)
        result.update(status="VALID_FITS_ENVELOPE", file=leaf, bytes=len(payload), sha256=sha256(payload).hexdigest())
    except (OSError, ValueError) as error:
        result.update(status="FAILED", errorType=type(error).__name__, detail=str(error))
    return result


with ThreadPoolExecutor(max_workers=2) as pool:
    records = list(pool.map(acquire, enumerate(p["data"], start=1)))
with (root / "acquisizione.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump(records, out, indent=2)
    out.write("\n")
print(json.dumps([{"i":r["index"],"state":r["status"],"error":r.get("detail")} for r in records]))