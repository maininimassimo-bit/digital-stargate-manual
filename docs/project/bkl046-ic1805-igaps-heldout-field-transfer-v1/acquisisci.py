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
fields = ("0834_nov2003", "0834_nov2013", "0840_aug2013", "0840_oct2014",
          "0842o_nov2003", "0842o_nov2013")
run_pairs = [(p["field"], p["halphaRun"], p["rRun"]) for p in report["pairs"] if p["field"] in fields]
if len(run_pairs) != 6 or {p[0] for p in run_pairs} != set(fields):
    raise ValueError("Unexpected repeated field set")
rows = [r for r in candidates["rows"] if r["field"] in fields]
if any({p[1], p[2]} - {r["run"] for r in rows if r["field"] == p[0]} for p in run_pairs):
    raise ValueError("Exposure selection changed")
for field in fields:
    group = [r for r in rows if r["field"] == field]
    if set(r["band"] for r in group) != {"halpha", "r_i", "i"} or any(
            len({r["run"] for r in group if r["band"] == band}) != 1 for band in ("halpha", "r_i", "i")):
        raise ValueError(f"Expected one exposure in each band: {field}")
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
