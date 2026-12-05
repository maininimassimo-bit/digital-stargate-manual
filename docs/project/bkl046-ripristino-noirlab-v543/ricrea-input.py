"""Retrieve only the frozen public DECam S12 SCI and DQ byte streams."""
import hashlib
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PIN = "95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe"
BASE = "https://astroarchive.noirlab.edu"
receipt = Path(sys.argv[1])
root = receipt.parent
raw = receipt.read_bytes()
if hashlib.sha256(raw).hexdigest() != PIN:
    raise ValueError("Pinned acquisition receipt differs")
plan = json.loads(raw)
items = []
for visit, pair in sorted(plan["visits"].items()):
    if not re.fullmatch(r"c4d_\d{6}_\d{6}", visit) or set(pair) != {"sci", "dq"}:
        raise ValueError("Unexpected visit or product")
    for role, meta in sorted(pair.items()):
        if meta["file"] != f"{visit}-{role}.fits":
            raise ValueError("Unexpected filename")
        md5, digest = meta["sourceArchiveMd5"], meta["sha256"]
        first, hdu = meta["requestedHdus"]
        size = meta["bytes"]
        if (not re.fullmatch(r"[a-f0-9]{32}", md5) or not re.fullmatch(r"[a-f0-9]{64}", digest)
                or first != 0 or type(hdu) is not int or not 1 <= hdu <= 70
                or type(size) is not int or not 0 < size <= 32 * 1024 * 1024 or size % 2880):
            raise ValueError("Unexpected archive binding")
        items.append((meta["file"], f"{BASE}/api/retrieve/{md5}/?hdus=0,{hdu}", size, digest))
if len(items) != 12:
    raise ValueError("Unexpected restored scope")


def fetch(item):
    filename, url, expected_size, expected_hash = item
    final = root / filename
    if final.exists():
        raise FileExistsError(final)
    part = final.with_suffix(".partial")
    digest = hashlib.sha256()
    size = 0
    with urllib.request.urlopen(url, timeout=60) as source, part.open("xb") as output:
        while chunk := source.read(1024 * 1024):
            if not size and not chunk.startswith(b"SIMPLE  ="):
                raise ValueError(f"{filename}: response is not a FITS file")
            size += len(chunk)
            if size > expected_size:
                raise ValueError(f"{filename}: response exceeds the pinned size")
            output.write(chunk)
            digest.update(chunk)
    if size != expected_size or digest.hexdigest() != expected_hash:
        raise ValueError(f"{filename}: restored bytes differ")
    part.rename(final)
    return {"file": filename, "bytes": size, "sha256": expected_hash}


with ThreadPoolExecutor(max_workers=3) as pool:
    restored = list(pool.map(fetch, items))
print(json.dumps({"schema": "BKL046_DECAM_S12_REMOTE_INPUT_RESTORE_V1",
                  "receiptSha256": PIN, "source": BASE, "files": restored},
                 indent=2, sort_keys=True))
