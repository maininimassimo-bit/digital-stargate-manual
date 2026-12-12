import csv
import gzip
import hashlib
import json
import sys
import urllib.request
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(sys.argv[1])
key = "Gaia/gdr3/Spectroscopy/xp_continuous_mean_spectrum/XpContinuousMeanSpectrum_453971-458057.csv.gz"
url = "https://cdn.gea.esac.esa.int/" + key
ids = {b"4014256896483509888": "418", b"4014222605464881408": "612"}
index = (root / "cdn-index-448.xml").read_bytes()
obj, = [entry for entry in ET.fromstring(index).findall("{*}Contents") if entry.findtext("{*}Key") == key]
size = int(obj.findtext("{*}Size"))
etag = obj.findtext("{*}ETag")
filename = root / Path(key).name
if not filename.exists():
    temporary = filename.with_suffix(".partial")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept-Encoding":"identity"}), timeout=55) as src:
        if src.headers.get("ETag") != etag or src.status != 200:
            raise ValueError(f"Unexpected CDN identity: {src.headers.get('ETag')}")
        with temporary.open("xb") as file:
            n = 0
            next_check = 256 << 20
            for block in iter(lambda: src.read(4 << 20), b""):
                n += len(block)
                if n > size:
                    raise ValueError("Too many bytes from CDN")
                file.write(block)
                if n >= next_check:
                    print(f"{n} byte archiviati", file=sys.stderr, flush=True)
                    next_check += 256 << 20
    if n != size:
        raise ValueError("Incomplete shard")
    temporary.rename(filename)
if filename.stat().st_size != size:
    raise ValueError("Wrong shard size")
with filename.open("rb") as stream:
    sha = hashlib.sha256()
    md5s = []
    for block in iter(lambda: stream.read(50 << 20), b""):
        sha.update(block)
        md5s.append(hashlib.md5(block, usedforsecurity=False).digest())
    reconstructed = f'"{hashlib.md5(b"".join(md5s), usedforsecurity=False).hexdigest()}-{len(md5s)}"'
    if reconstructed != etag:
        raise ValueError(f"Multipart ETag mismatch {reconstructed}")
with gzip.open(filename,"rb") as stream:
    for line in stream:
        if not line.startswith(b"#"):
            header=line
            break
    fields=next(csv.reader([header.decode()]))
    if fields[:2] != ["source_id","solution_id"]:
        raise ValueError("Unexpected Gaia shard header")
    matches={}
    for line in stream:
        match=ids.get(line.split(b",",1)[0])
        if match:
            if match in matches:
                raise ValueError("Nonunique source")
            matches[match]=header+line
if set(matches)!=set(ids.values()):
    raise ValueError(f"Missing sources: {set(ids.values())-set(matches)}")
records={}
for row, raw in sorted(matches.items()):
    target=root/f"coeff-{row}.csv"
    if not target.exists():
        target.write_bytes(raw)
    if target.read_bytes() != raw:
        raise ValueError("Row readback mismatch")
    records[row]={"sha256":hashlib.sha256(raw).hexdigest()}
print(json.dumps({"url":url,"shardSha256":sha.hexdigest(),"shardBytes":size,
                  "multipartETag":etag,"sources":records},indent=2))