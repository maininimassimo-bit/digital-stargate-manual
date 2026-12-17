"""Find a reproducible IRSA URL for the already pinned FITS, without replacing it."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import runpy
import subprocess


ROOT = Path(__file__).resolve().parents[1]
ACQUISITION = ROOT / "BKL046-ZTF-Trifida-Terza-Coppia-20261209"
RECEIPT_SHA = "41cbd81d6fe757b044bec8bdea54ddd3da650846519acf6e52c9d348de769ea7"
PIN = "e6b72796407cd0b5910497fdf8cb4bc73736033f308751e7a5ec249cb6d6fde6"
CAP = 16 * 1024 * 1024
BASE = ("https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/2025/0607/376458/"
        "ztf_20250607376458_000282_zr_c11_o_q2_sciimg.fits")


def read_url(suffix):
    url = BASE + suffix
    run = subprocess.run(["curl.exe", "--silent", "--show-error", "--fail", "--max-time", "22",
                          "--max-filesize", str(CAP), url], capture_output=True, check=False)
    if run.returncode:
        return {"url": url, "curl": run.returncode, "diagnostic": run.stderr.decode("utf-8", "replace").strip()}
    raw = run.stdout
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            raw = stream.read(CAP + 1)
    if len(raw) > CAP:
        raise ValueError("Decompressed response too large")
    return {"url": url, "sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def main():
    raw = (ACQUISITION / "riscontro.json").read_bytes()
    if sha256(raw).hexdigest() != RECEIPT_SHA:
        raise ValueError("Prior receipt differs")
    rows = [r for r in json.loads(raw)["receipt"]["accepted"] if r["url"] is None]
    if len(rows) != 1 or rows[0]["sha256"] != PIN or rows[0]["stamp"] != "20250607376458":
        raise ValueError("Unknown leaf differs")
    row = rows[0]
    if sha256((ACQUISITION / row["directory"] / row["file"]).read_bytes()).hexdigest() != PIN:
        raise ValueError("Frozen FITS differs")
    suffixes = runpy.run_path(str(ACQUISITION / "acquisisci.py"))["VARIANTS"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(read_url, suffixes))
    matches = [r["url"] for r in results if r.get("sha256") == PIN and r["bytes"] == row["bytes"]]
    return {"schema": "BKL046_IRSA_ZTF_EXACT_URL_READBACK_V1", "expectedSha256": PIN, "attempts": results,
            "urlsWithExactBytes": matches, "originalUrlProven": False, "localFitsReplaced": False}


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))