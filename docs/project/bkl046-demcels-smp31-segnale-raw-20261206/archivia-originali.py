"""Archive three raw DECam parents after checking bytes against the exact search."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import md5, sha256
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen


def download(directory, item):
    exp = item["exposure"]
    parent, = item["rawResponse"][1:]
    digest = parent["md5sum"]
    if (not re.fullmatch(r"[a-f0-9]{32}", digest) or parent["proc_type"] != "raw"
            or parent["prod_type"] != "image" or parent["proposal"] != "2018B-0908"
            or not parent["original_filename"].endswith(f"DECam_{exp:08}.fits.fz")):
        raise ValueError(f"{exp}: ambiguous archive row")
    url = f"https://astroarchive.noirlab.edu/api/retrieve/{digest}/"
    if url != parent["url"]:
        raise ValueError(f"{exp}: archive origin differs")
    expected = parent["filesize"]
    if not 100_000_000 < expected < 600_000_000:
        raise ValueError(f"{exp}: unexpected file size")
    file = directory / f"decam-{exp}-raw.fits.fz"
    if file.exists():
        raise FileExistsError(file)
    n = 0
    m, s = md5(usedforsecurity=False), sha256()
    temp = None
    try:
        with urlopen(url, timeout=100) as response, NamedTemporaryFile(
            mode="wb", prefix=f"decam-{exp}-", suffix=".part", delete=False, dir=directory
        ) as buffer:
            temp = Path(buffer.name)
            while chunk := response.read(2**20):
                n += len(chunk)
                if n > expected:
                    raise ValueError(f"{exp}: declared size exceeded")
                m.update(chunk)
                s.update(chunk)
                buffer.write(chunk)
        if n != expected or m.hexdigest() != digest:
            raise ValueError(f"{exp}: archive length or MD5 differs")
        temp.rename(file)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    entry = dict(exposure=exp, name=file.name, url=url, bytes=n, md5=m.hexdigest(), sha256=s.hexdigest())
    print(entry, flush=True)
    return entry


def main(directory):
    source = (directory / "recherche.json").read_bytes()
    with ThreadPoolExecutor(max_workers=2) as pool:
        records = list(pool.map(lambda row: download(directory, row), json.loads(source)["results"]))
    with (directory / "originali.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"sourceSha256": sha256(source).hexdigest(), "files": records}, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))