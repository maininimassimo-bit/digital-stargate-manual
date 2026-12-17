"""Archive the exact visit 04 FLCs and verify their prior header byte ranges."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-ACS-F660N-Controllo-Archivio-20261209"
HEADER_PIN = "f0b112ac4962547e2f519c7c5e34e01c6e94becf58abcdfc7ed9de5cf8f9a7f6"


def acquire(row, folder):
    source = row["source"]
    uri, = parse_qs(urlparse(source).query)["uri"]
    name = uri.rsplit("/", 1)[-1]
    target = folder / name
    partial = folder / f"{name}.partial"
    if not target.exists():
        request = Request(source, headers={"If-Match": row["etag"]})
        with urlopen(request, timeout=30) as response:
            if (response.status != 200 or response.headers.get("ETag") != row["etag"]
                    or int(response.headers.get("Content-Length", 0)) != row["bytes"]):
                raise ValueError(f"MAST object differs: {name}")
            with partial.open("xb") as stream:
                total = 0
                while chunk := response.read(1024*1024):
                    total += len(chunk)
                    if total > row["bytes"]:
                        raise ValueError(f"MAST object exceeds frozen length: {name}")
                    stream.write(chunk)
        if total != row["bytes"]:
            raise ValueError(f"Truncated FITS: {name}")
        partial.rename(target)
    if target.stat().st_size != row["bytes"]:
        raise ValueError(f"Archived size differs: {name}")
    with target.open("rb") as stream:
        for field in row["headers"].values():
            pinned = (PRIOR / field["file"]).read_bytes()
            stream.seek(field["offset"])
            if sha256(pinned).hexdigest() != field["sha256"] or stream.read(len(pinned)) != pinned:
                raise ValueError(f"Archived header differs: {name}")
        stream.seek(0)
        digest = file_digest(stream, "sha256").hexdigest()
    return {**row, "file": name, "sha256": digest}


def main(folder, output):
    payload = (PRIOR / "riscontro-header.json").read_bytes()
    if sha256(payload).hexdigest() != HEADER_PIN:
        raise ValueError("Archived header receipt differs")
    selected = [row for row in json.loads(payload)["exposureReceipts"] if row["visit"] == "04"]
    if sorted(row["filter"] for row in selected) != ["F658N", "F658N", "F660N", "F660N"]:
        raise ValueError("Visit 04 exposure roster differs")
    folder.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(lambda row: acquire(row, folder), selected))
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(records, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
