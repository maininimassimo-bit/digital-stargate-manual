from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import json
import os
import re
import sys

sys.path.insert(0, r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

base = Path(os.environ["DSG_NGC288_INPUTS"])
source = Path(r"O:\BKL046-NGC288-saturazione-riferimenti-v1\replay-H")
roots = ("j9l9abyoq", "j9l9ada9q")
files = {}
exposures = {}
for root in roots:
    raw = f"{root}_raw.fits"
    flc = source / f"{root}_flc.fits"
    header = fits.getheader(flc)
    refs = {key: value[5:] for key, value in header.items()
            if isinstance(value, str) and re.fullmatch(r"jref\$[a-z0-9_]+\.fits", value)}
    assert len(refs) == 15, (root, refs)
    exposures[root] = dict(calibratedSha256=sha256(flc.read_bytes()).hexdigest(),
                           archiveCalVersion=header["CAL_VER"],
                           archiveCRDSContext=header["CRDS_CTX"], archiveReferences=refs)
    files[raw] = (f"https://stpubdata.s3.amazonaws.com/hst/public/j9l9/{root}/{raw}", 34344000)
    for name in refs.values():
        files[name] = (f"https://hst-crds.stsci.edu/unchecked_get/references/hst/{name}", None)


def fetch(item):
    name, (url, expected) = item
    target = base / name
    part = target.with_suffix(".partial")
    try:
        digest = sha256()
        with urlopen(url, timeout=30) as response, part.open("xb") as stream:
            if response.geturl() != url:
                raise ValueError("Unexpected redirect")
            declared = response.headers.get("Content-Length")
            size = 0
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > 500 * 1024 * 1024:
                    raise ValueError("FITS exceeds 500 MiB limit")
                digest.update(chunk)
                stream.write(chunk)
        if size == 0 or size % 2880 or (expected and size != expected) or (declared and size != int(declared)):
            raise ValueError(f"Unexpected FITS length {size}")
        with fits.open(part) as hdus:
            hdus.verify("exception")
            if name.endswith("_raw.fits"):
                assert hdus[0].header["ROOTNAME"].lower() == name.split("_")[0]
                assert hdus[0].header["EXPTIME"] == 10.0
                assert hdus[0].header["INSTRUME"] == "ACS"
        if target.exists():
            raise FileExistsError(target)
        part.rename(target)
        return name, dict(url=url, bytes=size, sha256=digest.hexdigest())
    except Exception as exc:
        return name, dict(url=url, error=f"{type(exc).__name__}: {exc}")
    finally:
        part.unlink(missing_ok=True)


with ThreadPoolExecutor(max_workers=4) as pool:
    acquired = dict(pool.map(fetch, sorted(files.items())))
report = dict(exposures=exposures, files=acquired, calibrationExecuted=False)
with (base / "manifest.json").open("x", encoding="utf-8") as manifest:
    json.dump(report, manifest, indent=2, sort_keys=True)
    manifest.write("\n")
print(json.dumps(dict(acquired=sum("sha256" in f for f in acquired.values()),
                      bytes=sum(f.get("bytes", 0) for f in acquired.values()),
                      errors={k:v["error"] for k,v in acquired.items() if "error" in v})))
