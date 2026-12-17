from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys

base = Path(__file__).parent
plan_raw = (base / "piano.json").read_bytes()
pin = "b17bc3cb0065f186ae9099f1fa17032aa522844e46444cca43ab5c4d5407e210"
if sha256(plan_raw).hexdigest() != pin:
    raise ValueError("Frozen plan mismatch")
plan = json.loads(plan_raw)
logs = base / "log"
index_path = base / "acquisizione.json"
endpoint = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci"
metric = re.compile(rb"global image median of good pixels\s*=\s*([+-]?\d+(?:\.\d+)?)", re.I)

def path_for(ref):
    stem = f"ztf_{ref}_000282_zr_c08_o_q1"
    return stem, logs / f"{stem}_sciimlog.txt"

def measure(ref, raw):
    stem, _ = path_for(ref)
    matches = metric.findall(raw)
    if f"/{stem}.fits".encode() not in raw or b"inpquadimg" not in raw or len(matches) != 1:
        raise ValueError(f"{ref}: invalid log identity or metric")
    return float(matches[0])

def download(ref):
    _, path = path_for(ref)
    url = f"{endpoint}/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{path.name}"
    for extra in ([], ["--range","0-2879"]):
        result = subprocess.run(["curl.exe","--fail","--silent","--show-error","--retry","1",
                                 "--retry-delay","1","--max-time","18","--max-filesize","1000000",
                                 *extra,url],capture_output=True,check=False)
        if result.returncode == 0:
            try:
                measure(ref,result.stdout)
            except ValueError:
                continue
            with path.open("xb") as writer:
                writer.write(result.stdout)
            return dict(ref=ref,url=url,sha256=sha256(result.stdout).hexdigest(),bytes=len(result.stdout))
    return dict(ref=ref,url=url,errorCode=result.returncode,unavailable=True)

pairs = [pair for key in ("strict","secondary") for pair in plan[key]]
refs = sorted({pair[side]["ref"] for pair in pairs for side in ("bright","dark")})
if len(refs) != 2 * len(pairs):
    raise ValueError("Repeated exposure")
if sys.argv[1:] == ["acquire"]:
    logs.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        items = list(pool.map(download,refs))
    with index_path.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(items,sort_keys=True, indent=2)+"\n")
index = {entry["ref"]:entry for entry in json.loads(index_path.read_bytes())}
if set(index) != set(refs):
    raise ValueError("Acquisition scope mismatch")
retry_path = base / "recupero.json"
if sys.argv[1:] == ["recover"]:
    retry = []
    for ref, entry in sorted(index.items()):
        _, path = path_for(ref)
        candidate = base / ("retry-" + path.name)
        if not entry.get("unavailable") or not candidate.exists():
            continue
        raw = candidate.read_bytes()
        measure(ref,raw)
        with path.open("xb") as writer:
            writer.write(raw)
        retry.append(dict(ref=ref,url=entry["url"],sha256=sha256(raw).hexdigest(),bytes=len(raw)))
    with retry_path.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(retry,sort_keys=True, indent=2)+"\n")
if retry_path.exists():
    for item in json.loads(retry_path.read_bytes()):
        old = index[item["ref"]]
        if not old.get("unavailable") or item["url"] != old["url"]:
            raise ValueError("Recovery must concern a missing frozen exposure")
        index[item["ref"]] = item
levels = {}
for ref in refs:
    entry = index[ref]
    if entry.get("unavailable"):
        continue
    raw = path_for(ref)[1].read_bytes()
    if sha256(raw).hexdigest() != entry["sha256"] or len(raw) != entry["bytes"]:
        raise ValueError(f"{ref}: acquisition bytes changed")
    levels[ref] = measure(ref,raw)
report = {}
for key in ("strict","secondary"):
    rows = []
    for pair in plan[key]:
        bright, dark = [pair[side]["ref"] for side in ("bright","dark")]
        a,b = levels.get(bright),levels.get(dark)
        rows.append(dict(bright=bright,dark=dark,brightDn=a,darkDn=b,
                         differenceDn=round(a-b,6) if a is not None and b is not None else None))
    deltas = [row["differenceDn"] for row in rows if row["differenceDn"] is not None]
    report[key] = dict(pairs=rows, complete=len(deltas), positive=sum(x>0 for x in deltas),
                       medianDifferenceDn=median(deltas) if deltas else None)
print(json.dumps(dict(planSha256=pin,report=report, nativeExecutions=0, scientificClosures=0),
                 sort_keys=True, indent=2))

