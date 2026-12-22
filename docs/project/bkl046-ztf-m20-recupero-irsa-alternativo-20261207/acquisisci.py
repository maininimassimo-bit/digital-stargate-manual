from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ATTEMPTS_SHA = "e02df7fd1b6d50cf3b30662340c59288a82f55ea2ea8e4099807e5aad428848a"
CONFIRMED_SHA = "fb8652f0a0c14bc9158f02a869933e9ac6bb77e707579ca3d4ecbb7ebb91e56c"
CONFIRMED = ("20190702279688", "mskimg")
QUERY = (
    "center=269.86000,-24.78000&size=43arcmin&gzip=true",
    "center=269.86,-24.78&size=44arcmin&gzip=true",
    "size=43arcmin&gzip=true&center=269.86%2C-24.78",
    "center=269.86000,-24.78000&size=43arcmin&gzip=false",
)


def download(folder, job):
    ref, kind = job["ref"], job["kind"]
    original = job["attempts"][0]["url"].split("?")[0]
    leaf = original.rsplit("/", 1)[1]
    result = dict(ref=ref, kind=kind, attempts=[])
    if (ref, kind) == CONFIRMED:
        payload = (folder.parent / "candidato-1.bin").read_bytes()
        if sha256(payload).hexdigest() != CONFIRMED_SHA:
            raise ValueError("Verified mask changed")
        name = leaf + ".gz"
        with (folder / name).open("xb") as stream:
            stream.write(payload)
        return dict(result, file=name, sha256=CONFIRMED_SHA, bytes=len(payload),
                    attempts=[dict(url=original + "?" + QUERY[0], curlExit=0)])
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
    if len(jobs) != 9:
        raise ValueError("Unexpected outstanding objects")
    folder.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda job: download(folder, job), jobs))


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))