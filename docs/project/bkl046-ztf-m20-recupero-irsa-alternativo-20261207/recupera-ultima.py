from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ATTEMPTS_SHA = "61896084a6d7d3f55c5963a8ac5a084b943f5ff5c186327ea54ace6d88871682"
QUERY = (
    "center=269.87,-24.78&size=46arcmin&gzip=false",
    "center=269.86,-24.77&size=46arcmin&gzip=true",
    "center=269.86,-24.78&size=51arcmin&gzip=false",
    "center=269.86,-24.78&size=52arcmin&gzip=true",
    "center=269.85,-24.78&size=46arcmin&gzip=true",
)

def download(folder, job):
    ref, kind = job["ref"], job["kind"]
    original = job["attempts"][0]["url"].split("?")[0]
    leaf = original.rsplit("/", 1)[1]
    result = dict(ref=ref, kind=kind, attempts=[])
    for query in QUERY:
        uri = original + "?" + query
        partial = folder / (leaf + ".download")
        call = subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location",
                               "--max-time", "22", "--max-filesize", "50000000",
                               "--output", str(partial), uri], capture_output=True, text=True, timeout=25)
        result["attempts"].append(dict(url=uri, curlExit=call.returncode, detail=call.stderr.strip()))
        if call.returncode:
            partial.unlink(missing_ok=True)
            continue
        data = partial.read_bytes()
        if not (data.startswith(b"\x1f\x8b") or data.startswith(b"SIMPLE  =")):
            partial.unlink()
            result["attempts"][-1]["detail"] = "Payload is not FITS or gzip"
            continue
        name = leaf + (".gz" if data.startswith(b"\x1f\x8b") else "")
        partial.rename(folder / name)
        result.update(file=name, sha256=sha256(data).hexdigest(), bytes=len(data))
        break
    return result


def main(folder, previous):
    raw = Path(previous).read_bytes()
    if sha256(raw).hexdigest() != ATTEMPTS_SHA:
        raise ValueError("Original acquisition manifest changed")
    jobs = [r for r in json.loads(raw) if "file" not in r]
    if len(jobs) != 1:
        raise ValueError("Unexpected outstanding objects")
    folder.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda job: download(folder, job), jobs))


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))