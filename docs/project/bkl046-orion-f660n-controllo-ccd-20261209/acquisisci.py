"""Acquire the eight Orion FLCs bound by the archived MAST header stage."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
HEADER_PIN = "f0b112ac4962547e2f519c7c5e34e01c6e94becf58abcdfc7ed9de5cf8f9a7f6"


def sources():
    path = ROOT.parent / "BKL046-ACS-F660N-Controllo-Archivio-20261209/riscontro-header.json"
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != HEADER_PIN:
        raise ValueError("Archived header receipt differs")
    selected = [row for row in json.loads(raw)["exposureReceipts"] if row["visit"] in ("02", "06")]
    if len(selected) != 8:
        raise ValueError("Incomplete source matrix")
    return selected


def download(row):
    source = row["source"]
    uri, = parse_qs(urlparse(source).query)["uri"]
    name = uri.rsplit("/", 1)[-1]
    output = ROOT / name
    partial = ROOT / f"{name}.partial"
    if output.exists():
        raise FileExistsError(output)
    digest = sha256()
    total = 0
    request = Request(source, headers={"If-Match": row["etag"]})
    with urlopen(request, timeout=30) as response:
        if (response.status != 200 or response.headers.get("ETag") != row["etag"]
                or int(response.headers.get("Content-Length", 0)) != row["bytes"]):
            raise ValueError(f"MAST object differs: {name}")
        with partial.open("xb") as stream:
            while chunk := response.read(1024*1024):
                total += len(chunk)
                if total > row["bytes"]:
                    raise ValueError(f"MAST object exceeds frozen length: {name}")
                digest.update(chunk)
                stream.write(chunk)
        if total != row["bytes"]:
            raise ValueError(f"Truncated source: {name}")
    partial.rename(output)
    return {**row, "file": name, "sha256": digest.hexdigest()}


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(download, sources()))
    with (ROOT / "acquisizione.json").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(records, indent=2, sort_keys=True) + "\n")
