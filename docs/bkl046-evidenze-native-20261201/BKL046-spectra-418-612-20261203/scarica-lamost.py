import gzip
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(sys.argv[1])
PIN = {418: "4014256896483509888", 612: "4014222605464881408"}
metadata = json.loads((root / "riscontro.json").read_bytes())

def links(source):
    table = ET.fromstring((root / f"ssa-ok-{source}.xml").read_bytes())
    for cell in table.findall(".//{*}TD"):
        match = re.fullmatch(r"https?://www\.lamost\.org/dr12/v2\.0/spectrum/fits/(\d+)\?token=", cell.text or "")
        if match:
            yield match[1]

def download(task):
    source, record = task
    obsid = record["obsid"]
    url = f"https://www.lamost.org/dr12/v2.0/spectrum/fits/{obsid}?token="
    req = urllib.request.Request(url, headers={"User-Agent": "DigitalStarGate spectral audit/1.0"})
    with urllib.request.urlopen(req, timeout=30) as reply:
        raw = reply.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError(f"{obsid}: oversized")
    data = gzip.decompress(raw) if raw.startswith(b"\x1f\x8b") else raw
    if not data.startswith(b"SIMPLE  =") or len(data) % 2880:
        raise ValueError(f"{obsid}: unexpected FITS payload")
    filename = f"lamost-{obsid}.fits" + (".gz" if raw is not data else "")
    with (root / filename).open("xb") as file:
        file.write(raw)
    return dict(source=source, obsid=obsid, date=record["obsdate"], url=url, filename=filename,
                gaiaDr3SourceId=PIN[source], sha256=hashlib.sha256(raw).hexdigest(),
                bytes=len(raw), fitsBytes=len(data), snru=float(record["snru"]))

todo = []
for item in metadata["queries"]:
    if item["survey"] == "LAMOST":
        source = item["source"]
        ids = set(links(source))
        matched = [r for r in item["records"] if r["obsid"] in ids and r["gaia_source_id"] == PIN[source]]
        if len(matched) != 3:
            raise ValueError("Unexpected cone and SSA matches")
        todo.extend((source, r) for r in matched)

with ThreadPoolExecutor(max_workers=4) as pool:
    print(json.dumps(list(pool.map(download, todo)), indent=2))
