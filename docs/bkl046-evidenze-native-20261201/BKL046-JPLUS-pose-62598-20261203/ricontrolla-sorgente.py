import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

def get(frame):
    req = urllib.request.Request(frame["url"], headers={"Cache-Control": "no-cache", "Accept-Encoding": "identity"})
    n = 0
    h = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=40) as r:
        for chunk in iter(lambda: r.read(1024*1024), b""):
            n += len(chunk)
            if n > frame["bytes"]:
                raise RuntimeError("Unexpected response size")
            h.update(chunk)
    return {"id": frame["rcId"], "bytes": n, "sha256": h.hexdigest(), "identical": n == frame["bytes"] and h.hexdigest() == frame["sha256"]}

frames = json.loads(Path(sys.argv[1]).read_bytes())["frames"]
with ThreadPoolExecutor(max_workers=3) as executor:
    report = list(executor.map(get, frames))
print(json.dumps(report, indent=2))
if not all(row["identical"] for row in report):
    raise SystemExit(1)