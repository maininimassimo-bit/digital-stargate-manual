"""Retrieve the public v150 observations and rerun only with exact pinned bytes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen


def acquire(task):
    path, url, size, expected = task
    split = urlsplit(url)
    assert split.scheme == "https" and (
        (split.hostname, split.path) in {
            ("mast.stsci.edu", "/api/v0.1/Download/file"),
            ("gsss.stsci.edu", "/webservices/vo/CatalogSearch.aspx"),
        }
    )
    scratch = path.with_suffix(path.suffix + ".transfer")
    h = sha256()
    count = 0
    try:
        with urlopen(url, timeout=30) as response, scratch.open("xb") as stream:
            response_status = response.status
            while chunk := response.read(1 << 20):
                count += len(chunk)
                if count > size:
                    break
                stream.write(chunk)
                h.update(chunk)
    except HTTPError as error:
        return dict(file=path.name, status="HTTP_ERROR", httpStatus=error.code)
    except (URLError, TimeoutError):
        return dict(file=path.name, status="NETWORK_ERROR", observedBytes=count)
    matched = response_status == 200 and count == size and h.hexdigest() == expected
    if matched:
        scratch.rename(path)
    return dict(file=path.name, status="MATCHED" if matched else "BYTES_DIFFER",
                observedBytes=count, expectedBytes=size, expectedSHA256=expected,
                observedSHA256=h.hexdigest() if count <= size else None)


def main():
    mirror, runtime = map(Path, sys.argv[1:])
    root = mirror / "BKL046-WFC3-LMC-2026-trailer-attivi-v1"
    early = mirror / "BKL046-WFC3-LMC-visite-distinte-v1"
    (early / "source").mkdir()
    trailers = json.loads((root / "acquisition.json").read_bytes())
    catalogs = json.loads((root / "cataloghi.json").read_bytes())
    manifest = json.loads((early / "acquisition.json").read_bytes())
    tasks = [(root / source["file"], source["url"], source["bytes"], source["sha256"])
             for source in trailers.values()]
    tasks.extend((root / name, info["url"], info["bytes"], info["sha256"]) for name, info in catalogs.items())
    for entry in manifest["entries"]:
        if entry["file"].removesuffix("_flc.fits") in trailers:
            uri = entry["uri"]
            assert uri == "mast:HST/product/" + entry["file"]
            tasks.append((early / "source" / entry["file"],
                          "https://mast.stsci.edu/api/v0.1/Download/file?" + urlencode({"uri": uri}),
                          entry["bytes"], entry["sha256"]))
    assert len(tasks) == 16
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts = list(pool.map(acquire, tasks))
    matched = sum(receipt["status"] == "MATCHED" for receipt in receipts)
    result = dict(assets=receipts, verifiedOriginalAssets=matched, exactReplay=False,
                  scientificClosures=0, restrictedArchiveTransferVerified=False)
    if matched == len(tasks):
        output = mirror / "replay-v150.json"
        result["exitCode"] = run(
            [sys.executable, "-I", "-S", "-B", str(root / "misura.py"), str(root),
             str(mirror), str(runtime), str(output)], check=False).returncode
        if result["exitCode"] == 0:
            raw = output.read_bytes()
            result["reportSha256"] = sha256(raw).hexdigest()
            result["exactReplay"] = raw == (root / "riepilogo.json").read_bytes()
    with (mirror / "rilettura-sorgenti.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "assets"}))


if __name__ == "__main__":
    main()
