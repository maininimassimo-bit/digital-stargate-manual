from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import urllib.request

HERE = Path(__file__).parent
PREVIOUS = HERE.parent / "BKL046-F656N-censimento-pose-dirette-20261204/HH399-tutte-le-date"
CENSUS = "2a0b57835327910debd506b6560edd55af8e2247d9ee116759f43f9c26f739c5"
GEOMETRY = "a5346dbc42b6616e4e4d765607862427ef4f5ea2afbdc943dee495e527b8d54d"


def load(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs for {path.name}")
    return json.loads(raw)


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def write(name, entry):
    raw = (json.dumps(entry, indent=2, sort_keys=True) + "\n").encode()
    with (HERE / name).open("xb") as file:
        file.write(raw)
    return sha256(raw).hexdigest()


def fetch(item):
    key, row = item
    name = f"{key}-flc.fits"
    path = HERE / name
    part = path.with_suffix(".part")
    req = urllib.request.Request(row["url"] + "?dsg-hh399-flc=1",
                                 headers={"Accept-Encoding": "identity"})
    h = sha256()
    with urllib.request.urlopen(req, timeout=90) as response, part.open("xb") as file:
        etag = response.headers.get("ETag")
        if response.status != 200 or int(response.headers["Content-Length"]) != row["size"] or not etag:
            raise ValueError(f"Unexpected transfer metadata for {key}")
        header = response.read(57600)
        if sha256(header).hexdigest() != row["sha256"]:
            raise ValueError(f"Unexpected FITS header for {key}")
        file.write(header)
        h.update(header)
        count = len(header)
        while chunk := response.read(1 << 20):
            count += len(chunk)
            if count > row["size"]:
                raise ValueError(f"Oversize response for {key}")
            file.write(chunk)
            h.update(chunk)
    value = h.hexdigest()
    if count != row["size"] or digest(part) != value:
        raise ValueError(f"Transfer readback failed for {key}")
    part.rename(path)
    print(f"FLC verified {key}", flush=True)
    return {"root": key, "file": name, "bytes": count, "sha256": value,
            "headerSha256": row["sha256"], "etag": etag, "url": row["url"]}


def main():
    first = load(PREVIOUS / "riscontro.json", CENSUS)
    second = load(HERE / "riscontro.json", GEOMETRY)
    pairs = sorted(row["pair"] for row in second["rows"])
    exposure_keys = sorted({key for pair in pairs for key in pair})
    if len(pairs) != 11 or exposure_keys != sorted(first["exposures"]):
        raise ValueError("Frozen cohort differs")
    plan = {"censusSha256": CENSUS, "geometrySha256": GEOMETRY, "pairs": pairs,
            "minimumPerGroup": 20, "supportRadiiPixel": [1.85, 3, 5.6],
            "requireZeroDq": True, "usesBothChipsForDiagnostics": True}
    plan_hash = write("protocollo-DQ.json", plan)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(fetch, sorted(first["exposures"].items())))
    print(write("ingressi-DQ.json", {"protocolSha256": plan_hash, "files": rows}), flush=True)


if __name__ == "__main__":
    main()