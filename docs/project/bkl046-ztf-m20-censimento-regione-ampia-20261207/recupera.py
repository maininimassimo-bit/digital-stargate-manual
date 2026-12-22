from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

ATTEMPTS_SHA = "6144dddec0c94d7afa5cd8f33f4a3fb325cd09b8f673452ed051e07d1e6710d2"


def download(folder, job):
    ref, kind = job["ref"], job["kind"]
    original = job["attempts"][0]["url"].split("?")[0]
    leaf = original.rsplit("/", 1)[1]
    result = dict(ref=ref, kind=kind, attempts=[])
    for suffix in ("?dl=1", "", "?gzip=true", "?center=269.86,-24.78&size=0.7deg&gzip=true"):
        uri = original + suffix
        partial = folder / (leaf + ".download")
        call = subprocess.run(["curl.exe", "--fail", "--silent", "--show-error", "--location",
                               "--max-time", "24", "--max-filesize", "50000000",
                               "--output", str(partial), uri], capture_output=True, text=True, timeout=27)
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


def main(folder):
    raw = (folder / "acquisizione-42arcmin.json").read_bytes()
    if sha256(raw).hexdigest() != ATTEMPTS_SHA:
        raise ValueError("Original acquisition manifest changed")
    jobs = [r for r in json.loads(raw) if "file" not in r]
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda job: download(folder / "altre-visite", job), jobs))


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True))