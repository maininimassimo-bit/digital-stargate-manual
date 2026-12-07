"""Fetch frozen Zubercal footprints and ZTF exposure catalogues for read-only comparison."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

ROSTER = Path("U:/coordinatore-r4-bkl046/BKL046-MARS-ZTF-notti-indipendenti-20261206/acquisizione-v3.json")
ROSTER_SHA = "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"
WHEEL_SHA = "5bd1618ae5e5476b7654c7b55a6364ae87686d4724538c24185bbb2952679960"
ZUBER = "https://irsa.ipac.caltech.edu/data/ZTF/zubercal/Fields"
SCI = "https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci"


def digest(path):
    with path.open("rb") as reader:
        return file_digest(reader, "sha256").hexdigest()


def retrieve(root, item):
    name, url, expected_size, magic = item
    target = root / name
    if not target.exists():
        temp = target.with_suffix(target.suffix + ".partial")
        if temp.exists():
            raise ValueError(f"Partial download left for review: {name}")
        command = ["curl.exe", "--fail", "--silent", "--show-error", "--retry", "1",
                   "--connect-timeout", "18", "--max-time", "180", "--max-filesize",
                   str(expected_size or 30_000_000), "--output", str(temp), url]
        proc = subprocess.run(command, capture_output=True, timeout=220)
        if proc.returncode:
            return dict(name=name, url=url, downloaded=False, curlExit=proc.returncode,
                        failure=proc.stderr.decode("utf-8", "replace").strip())
        temp.rename(target)
    length = target.stat().st_size
    with target.open("rb") as reader:
        if reader.read(len(magic)) != magic:
            raise ValueError(f"Unexpected data format: {name}")
    if expected_size is not None and length != expected_size:
        raise ValueError(f"Unexpected size: {name}")
    return dict(name=name, url=url, bytes=length, sha256=digest(target), downloaded=True)


def main(root):
    raw = ROSTER.read_bytes()
    if sha256(raw).hexdigest() != ROSTER_SHA:
        raise ValueError("Unexpected ZTF observation roster")
    wheel_meta = json.loads((root / "runtime-wheel.json").read_bytes())
    if wheel_meta["digests"]["sha256"] != WHEEL_SHA:
        raise ValueError("PyPI wheel pin differs")
    inputs = root / "inputs"
    inputs.mkdir(exist_ok=True)
    tasks = [
        ("ztf_0835_1040_r.parquet", f"{ZUBER}/F0835/ztf_0835_1040_r.parquet", 11_992_322, b"PAR1"),
        ("ztf_2695_0780_r.parquet", f"{ZUBER}/F2695/ztf_2695_0780_r.parquet", 213_241_637, b"PAR1"),
        (wheel_meta["filename"], wheel_meta["url"], wheel_meta["size"], b"PK"),
    ]
    for row in json.loads(raw)["inputs"]:
        if row["role"] != "science":
            continue
        ref = row["referenceId"]
        leaf = row["path"].replace("_sciimg.fits", "_psfcat.fits")
        tasks.append((leaf, f"{SCI}/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{leaf}", None, b"SIMPLE  ="))
    if len(tasks) != 11:
        raise ValueError("Unexpected scope")
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda item: retrieve(inputs, item), tasks))
    whe = next(row for row in results if row["name"] == wheel_meta["filename"])
    if whe.get("sha256") != WHEEL_SHA:
        raise ValueError("Wheel bytes differ")
    runtime = root / "runtime"
    if not runtime.exists():
        runtime.mkdir()
        with ZipFile(inputs / whe["name"]) as archive:
            for info in archive.infolist():
                pure = Path(info.filename)
                if pure.is_absolute() or ".." in pure.parts:
                    raise ValueError("Invalid wheel member")
            archive.extractall(runtime)
    result = dict(schema="BKL046_ZTF_ZUBERCAL_ACQUISITION_V1", rosterSha256=ROSTER_SHA, inputs=results)
    out = root / "acquisizione.json"
    with out.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
