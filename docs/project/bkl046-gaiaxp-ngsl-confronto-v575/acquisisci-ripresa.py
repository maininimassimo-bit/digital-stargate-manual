"""Download pinned Gaia XP gzip partitions into the local dossier."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import md5, sha256
import json
import msvcrt
import os
from pathlib import Path
import re
from time import sleep
import urllib.request

INDEX_SHA256 = "c97bc2f525b45f50102ac5deafa59ea92ade66fa840697710bbe1182b874e13e"
CDN = "https://cdn.gea.esac.esa.int/"
KEY_PATTERN = r"Gaia/gdr3/Spectroscopy/xp_continuous_mean_spectrum/XpContinuousMeanSpectrum_\d{6}-\d{6}\.csv\.gz"
ETAG_BLOCK = 50 << 20


def request(row, start, stop):
    size, etag = row["bytes"], row["eTag"]
    expected = (206, f"bytes {start}-{stop}/{size}", f'"{etag}"')
    req = urllib.request.Request(row["url"], headers={
        "Range": f"bytes={start}-{stop}", "Accept-Encoding": "identity",
        "If-Match": f'"{etag}"',
    })
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                actual = response.status, response.headers.get("Content-Range"), response.headers.get("ETag")
                if actual != expected:
                    raise ValueError(f"Unexpected range response: {actual!r}")
                count = stop - start + 1
                data = response.read(count + 1)
            if len(data) != count:
                raise ValueError("Unexpected range length")
            return data
        except (OSError, ValueError) as error:
            if attempt == 2:
                raise RuntimeError(f"{row['key']} {expected[1]}") from error
            sleep(attempt + 0.5)


def verify(path, row):
    whole, combined, single = sha256(), md5(), md5()
    count = 0
    size = 0
    with path.open("rb") as stream:
        while data := stream.read(ETAG_BLOCK):
            whole.update(data)
            combined.update(md5(data).digest())
            single.update(data)
            count += 1
            size += len(data)
    etag = row["eTag"]
    verified_etag = f"{combined.hexdigest()}-{count}" if "-" in etag else single.hexdigest()
    if size != row["bytes"] or etag != verified_etag:
        raise ValueError(f"CDN digest or size mismatch: {path.name}")
    return {"file": Path(row["key"]).name, "bytes": size, "eTag": etag, "sha256": whole.hexdigest()}


def fetch(root, row, block, max_chunks):
    final = root / Path(row["key"]).name
    partial = final.with_suffix(".gz.part")
    if final.exists():
        return verify(final, row), None
    size = row["bytes"]
    resumed = partial.stat().st_size if partial.exists() else 0
    cursor = resumed
    if cursor > size:
        raise ValueError(f"Oversize partial: {partial.name}")
    chunks = 0
    while cursor < size and (max_chunks is None or chunks < max_chunks):
        stop = min(size, cursor + block) - 1
        data = request(row, cursor, stop)
        with partial.open("ab") as stream:
            if stream.tell() != cursor:
                raise ValueError(f"Unexpected partial offset: {partial.name}")
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        chunks += 1
        cursor = stop + 1
        if chunks == 1 or chunks % 8 == 0:
            print(f"{final.name} {cursor}/{size}", flush=True)
    if cursor < size:
        return None, {"file": final.name, "resumedBytes": resumed, "availableBytes": cursor}
    result = verify(partial, row)
    partial.rename(final)
    return result, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-chunks", type=int)
    parser.add_argument("--block-mib", choices=(1, 8, 16, 32), type=int, default=32)
    args = parser.parse_args()
    if args.max_chunks is not None and args.max_chunks < 1:
        parser.error("--max-chunks must be positive")
    root = Path(__file__).resolve().parent
    raw = (root / "indice-partizioni.json").read_bytes()
    if sha256(raw).hexdigest() != INDEX_SHA256:
        raise ValueError("Partition index hash mismatch")
    rows = {r["partition"]["key"]: r["partition"] for r in json.loads(raw)["targets"]}
    for key, row in rows.items():
        if not re.fullmatch(KEY_PATTERN, key) or row["url"] != CDN + key:
            raise ValueError("Unpinned archive origin")
    with (root / "acquisizione.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(fetch, root, row, args.block_mib << 20, args.max_chunks) for row in rows.values()]
            results = [job.result() for job in jobs]
        complete = [final for final, _ in results if final is not None]
        incomplete = [partial for _, partial in results if partial is not None]
        if not incomplete:
            report = {"indexSha256": INDEX_SHA256, "objects": complete}
            output = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
            path = root / "archivi-cdn-verificati.json"
            if not path.exists():
                with path.open("xb") as stream:
                    stream.write(output)
            if path.read_bytes() != output:
                raise ValueError("Archive receipt mismatch")
        print(json.dumps({"completedPartitions": len(complete), "partial": incomplete}), flush=True)


if __name__ == "__main__":
    main()
