from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

base = Path(sys.argv[1])
kind = sys.argv[2]
source = "http://www.star.ucl.ac.uk/IGAPS/data/images/"
rows = json.loads((base / "candidati.json").read_bytes())["rows"]
target = base / kind
target.mkdir(exist_ok=True)
prefix = 28800

def acquire(item):
    name, remote = item
    path = target / name
    if path.exists():
        raw = path.read_bytes()
    else:
        headers = {"Range": f"bytes=0-{prefix-1}"} if kind == "header" else {}
        with urlopen(Request(remote, headers=headers), timeout=30) as response:
            if (kind == "header" and (response.status != 206 or
                    not response.headers.get("Content-Range", "").startswith(f"bytes 0-{prefix-1}/"))):
                raise ValueError("Invalid byte range")
            raw = response.read(prefix + 1 if kind == "header" else 40_000_001)
    if not raw.startswith(b"SIMPLE  =") or (kind == "header" and len(raw) != prefix) or (
            kind == "confmap" and not prefix < len(raw) <= 40_000_000):
        raise ValueError(f"Invalid FITS bytes: {remote}")
    if not path.exists():
        with path.open("xb") as out:
            out.write(raw)
    return dict(file=name, url=remote, sha256=sha256(raw).hexdigest(), bytes=len(raw))

if kind == "header":
    items = {}
    for row in rows:
        run, ccd = str(row["run"]), row["ccd"]
        fragment = f"r{run[:3]}/r{run}-{ccd}.fits.fz"
        items[(row["run"], ccd)] = (f"r{run}-{ccd}.head", source + fragment)
elif kind == "confmap":
    items = {}
    for confmap in sorted({row["confmap"] for row in rows}):
        path = PurePosixPath(confmap.lstrip("/"))
        if len(path.parts) != 2 or not all(p not in (".", "..") and re.fullmatch(r"[A-Za-z0-9_.:-]+", p) for p in path.parts):
            raise ValueError(f"Invalid confidence-map name: {confmap}")
        url = source + "confmaps/" + quote(path.as_posix() + ".fz", safe="/:")
        items[confmap] = (path.as_posix().replace("/", "__").replace(":", "_") + ".fz", url)
else:
    raise ValueError("Expected header or confmap")

def inspect(pair):
    key, item = pair
    key = f"{key[0]}-{key[1]}" if isinstance(key, tuple) else key
    try:
        return key, acquire(item)
    except HTTPError as exc:
        return key, dict(httpError=exc.code, url=item[1])
    except (OSError, ValueError) as exc:
        return key, dict(error=str(exc), url=item[1])

with ThreadPoolExecutor(max_workers=6 if kind == "header" else 4) as pool:
    findings = dict(pool.map(inspect, sorted(items.items())))
with (base / f"acquisizione-{kind}.json").open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(findings, sort_keys=True, indent=2) + "\n")
print(kind, sum("sha256" in row for row in findings.values()), len(findings))
