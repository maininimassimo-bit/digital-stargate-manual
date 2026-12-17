from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.parse import urlencode
from pathlib import Path
import sys

(out,) = map(Path, sys.argv[1:])
template = "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"
positions = {"4020213706885583488": "179.85701776 +29.97226242",
             "4020214256641398016": "179.90423107 +30.01521854"}


def retrieve(source):
    args = {"-source": "I/355/xpsample", "-out": "Source,lambda,Flux,e_Flux",
            "-out.max": "344", "Source": source, "-c": positions[source], "-c.rs": "0.4"}
    target = out / f"xp-{source}.tsv"
    if target.exists():
        payload = target.read_bytes()
    else:
        with urlopen(template + urlencode(args), timeout=25) as response:
            payload = response.read(100_001)
    rows = [r for r in payload.decode("utf-8").splitlines() if r.lstrip().startswith(source)]
    if not len(rows) == 343 or len(payload) > 100_000:
        raise ValueError(f"Incorrect row count for {source}: {len(rows)}")
    if not target.exists():
        with target.open("xb") as file:
            file.write(payload)
    print(source, len(rows), rows[0], rows[-1], flush=True)


with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(retrieve, positions))
