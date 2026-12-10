from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PAIR_REPORT_SHA = "ba93aee4fa5fd44d0422c2f9c6d0a474e4ef0f098d9ca6c5306315869178e13e"
ROOT = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci"
QUERY = (
    "center=269.86%2C-24.78&size=42arcmin&gzip=true",
    "size=42arcmin&gzip=true&center=269.86%2C-24.78",
    "size=42arcmin&gzip=false&center=269.86,-24.78",
)


def download(folder, ref, kind):
    leaf = f"ztf_{ref}_000282_zr_c08_o_q1_{kind}.fits"
    address = f"{ROOT}/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{leaf}"
    record = dict(ref=ref, kind=kind, attempts=[])
    for query in QUERY:
        url = f"{address}?{query}"
        partial = folder / (leaf + ".download")
        call = subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location",
                               "--max-time", "22", "--max-filesize", "45000000",
                               "--output", str(partial), url], capture_output=True, text=True, timeout=25)
        record["attempts"].append(dict(url=url, curlExit=call.returncode, detail=call.stderr.strip()))
        if call.returncode:
            partial.unlink(missing_ok=True)
            continue
        data = partial.read_bytes()
        if not (data.startswith(b"\x1f\x8b") or data.startswith(b"SIMPLE  =")):
            partial.unlink()
            record["attempts"][-1]["detail"] = "Payload is not FITS or gzip"
            continue
        leaf_name = leaf + (".gz" if data.startswith(b"\x1f\x8b") else "")
        partial.rename(folder / leaf_name)
        record.update(file=leaf_name, sha256=sha256(data).hexdigest(), bytes=len(data))
        break
    return record


def main(folder, pair_report):
    raw = pair_report.read_bytes()
    if sha256(raw).hexdigest() != PAIR_REPORT_SHA:
        raise ValueError("M20 pair roster changed")
    visits = sorted({ref for p in json.loads(raw)["pairs"] for ref in p["visits"]})
    if len(visits) != 10 or visits[0] != "20190620354757":
        raise ValueError("Unexpected visit roster")
    jobs = [(ref, kind) for ref in visits[1:] for kind in ("sciimg", "mskimg")]
    folder.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda job: download(folder, *job), jobs))


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))