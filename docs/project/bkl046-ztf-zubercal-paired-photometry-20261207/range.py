"""Retrieve the public M20 Parquet using validated HTTP ranges and a stable ETag."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

URL = "https://irsa.ipac.caltech.edu/data/ZTF/zubercal/Fields/F2695/ztf_2695_0780_r.parquet"
SIZE = 213241637
CHUNK = 8 * 1024 * 1024


def fetch(root, start, end, etag):
    range_text = f"bytes={start}-{end}"
    request = Request(URL, headers={"Range": range_text, "If-Range": etag})
    with urlopen(request, timeout=30) as response:
        if (response.status != 206 or response.headers.get("ETag") != etag
                or response.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}"):
            raise ValueError(f"Unverified content range at {start}")
        body = response.read(end - start + 2)
    if len(body) != end - start + 1:
        raise ValueError(f"Invalid byte count at {start}")
    path = root / f"{start:012}.bin"
    with path.open("xb") as writer:
        writer.write(body)
    return dict(start=start, end=end, sha256=sha256(body).hexdigest())


def main(root):
    root.mkdir()
    with urlopen(Request(URL, method="HEAD"), timeout=20) as response:
        etag = response.headers["ETag"]
        if int(response.headers["Content-Length"]) != SIZE or not etag or etag.startswith("W/"):
            raise ValueError("Unexpected archive response identity")
    ranges = [(start, min(start + CHUNK, SIZE) - 1) for start in range(0, SIZE, CHUNK)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(lambda p: fetch(root, *p, etag), ranges))
    with urlopen(Request(URL, method="HEAD"), timeout=20) as response:
        if response.headers["ETag"] != etag or int(response.headers["Content-Length"]) != SIZE:
            raise ValueError("Remote object identity changed")
    path = root / "ztf_2695_0780_r.parquet"
    digest = sha256()
    with path.open("xb") as writer:
        for record in records:
            chunk = (root / f"{record['start']:012}.bin").read_bytes()
            if sha256(chunk).hexdigest() != record["sha256"]:
                raise ValueError("Local chunk differs")
            writer.write(chunk)
            digest.update(chunk)
    with path.open("rb") as reader:
        if reader.read(4) != b"PAR1":
            raise ValueError("Invalid archive signature")
        reader.seek(-4, 2)
        if reader.read(4) != b"PAR1":
            raise ValueError("Invalid archive footer")
    if path.stat().st_size != SIZE:
        raise ValueError("Invalid assembled file length")
    report = dict(name=path.name, url=URL, bytes=SIZE, sha256=digest.hexdigest(), etag=etag, ranges=records)
    with (root / "rilettura-range.json").open("x", encoding="utf-8") as writer:
        json.dump(report, writer, sort_keys=True, indent=2)
    print(digest.hexdigest())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
