from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen

parent, root = map(Path, sys.argv[1:])
report = json.loads((parent / "riscontro-finale.json").read_bytes())
candidates = json.loads((parent / "candidati.json").read_bytes())
header_receipts = json.loads((parent / "acquisizione-header.json").read_bytes())
run_pairs = [(p["field"], p["halphaRun"], p["rRun"]) for p in report["pairs"]
             if p["field"] in ("0834o_nov2003", "0834o_nov2013")]
if run_pairs != [("0834o_nov2003", 373928, 373929), ("0834o_nov2013", 1027137, 1027138)]:
    raise ValueError("Unexpected same-pointing repeat")
rows = [r for r in candidates["rows"] if r["field"] in {p[0] for p in run_pairs}]
if len(rows) != 24:
    raise ValueError("Unexpected repeat asset count")

def acquire(row):
    key = f'{row["run"]}-{row["ccd"]}'
    bound = header_receipts[key]
    remote = bound["url"]
    path = root / f"r{key}.fits.fz"
    if path.exists():
        data = path.read_bytes()
    else:
        with urlopen(remote, timeout=60) as stream:
            data = stream.read(20_000_001)
    if not 28800 < len(data) <= 20_000_000 or len(data) % 2880:
        raise ValueError(f"Invalid FITS length: {key}")
    if sha256(data[:bound["bytes"]]).hexdigest() != bound["sha256"]:
        raise ValueError(f"Full frame does not match the frozen header: {key}")
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(data)
    return dict(row, file=path.name, url=remote, bytes=len(data),
                sha256=sha256(data).hexdigest(), prefixSha256=bound["sha256"])

with ThreadPoolExecutor(max_workers=6) as pool:
    items = list(pool.map(acquire, rows))
with (root / "acquisizione.json").open("x", encoding="utf-8", newline="\n") as stream:
    stream.write(json.dumps(items, indent=2, sort_keys=True) + "\n")
print(len(items), sum(r["bytes"] for r in items))
