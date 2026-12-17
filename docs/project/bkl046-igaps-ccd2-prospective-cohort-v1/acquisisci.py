"""Acquire the exact frozen IGAPS cohort from its public institutional mirror."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote, urlsplit
from urllib.request import urlopen
from time import sleep

PIN = "3f055e58aadc710e6749b236d0adb90ab905b18d0c15f64aec4e09ef664bc308"
BASE = "http://www.star.ucl.ac.uk/IGAPS/data/images/"
FRAME = re.compile(r"/data/images/(r\d{3}/r\d+-[1-4]\.fits\.fz)")
MAP = re.compile(r"[a-z0-9_]+/[a-zA-Z0-9_:.-]+\.fits?")


def download(task):
    url, target = task
    if target.exists():
        raw = target.read_bytes()
    else:
        for attempt in range(3):
            try:
                with urlopen(url, timeout=30) as remote:
                    resolved = urlsplit(remote.geturl())
                    if resolved.hostname != "www.star.ucl.ac.uk" or resolved.path != urlsplit(url).path:
                        raise ValueError("Unexpected image host or path")
                    raw = remote.read(20_000_001)
                break
            except OSError:
                if attempt == 2:
                    raise
                sleep(attempt + 1)
    if not (28800 < len(raw) <= 20_000_000 and len(raw) % 2880 == 0 and raw[:8] == b"SIMPLE  "):
        raise ValueError(f"Invalid FITS framing: {target.name}")
    if not target.exists():
        with target.open("xb") as stream:
            stream.write(raw)
    if target.read_bytes() != raw:
        raise ValueError("FITS readback changed")
    return {"file": target.name, "bytes": len(raw), "sha256": sha256(raw).hexdigest(), "url": url}


def main(root):
    raw = (root / "coorte.json").read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Unexpected cohort")
    fields = json.loads(raw)["fields"]
    frames = {}
    maps = {}
    for field in fields:
        if field["status"] != "FROZEN" or len(field["files"]) != 8:
            raise ValueError("Incomplete frozen pair")
        for row in field["files"]:
            original = urlsplit(row["url"])
            data = FRAME.fullmatch(original.path)
            if original.hostname != "www.igapsimages.org" or not data or original.query or original.fragment:
                raise ValueError("Unexpected source metadata")
            expected = f"r{row['run']}-{row['ccd']}.fits.fz"
            if not data[1].endswith("/" + expected) or expected in frames:
                raise ValueError("Frame identity mismatch")
            frames[expected] = (row, BASE + data[1])
            key = row["confmap"]
            if not MAP.fullmatch(key):
                raise ValueError("Unexpected confidence path")
            maps[key] = BASE + "confmaps/" + quote(key) + ".fz"
    frame_dir, map_dir = root / "frames", root / "confmap"
    for folder in (frame_dir, map_dir):
        folder.mkdir(exist_ok=True)
    assert len(frames) == 64 and len(fields) == 8
    keys = sorted(maps)
    tasks = [(url, frame_dir / name) for name, (_, url) in sorted(frames.items())]
    tasks += [(maps[key], map_dir / (key.replace("/", "__").replace(":", "_") + ".fz")) for key in keys]
    with ThreadPoolExecutor(max_workers=6) as workers:
        received = list(workers.map(download, tasks))
    frozen_frames = [dict(frames[record["file"]][0], **{k: record[k] for k in ("file","bytes","sha256")})
                     | {"retrievedFrom":record["url"]} for record in received[:len(frames)]]
    receipt = {"schema":"BKL046_IGAPS_CCD2_ACQUISITION_V1","cohortSha256":PIN,
               "frames":frozen_frames,"confidence":dict(zip(keys,received[len(frames):],strict=True))}
    report = (json.dumps(receipt, sort_keys=True, indent=2) + "\n").encode()
    with (root / "acquisizione.json").open("xb") as stream:
        stream.write(report)
    print(json.dumps({"receiptSha256":sha256(report).hexdigest(),"frames":len(frames),"maps":len(maps),
                      "bytes":sum(record["bytes"] for record in received)}))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
