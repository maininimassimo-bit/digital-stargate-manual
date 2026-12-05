import hashlib
import json
import re
import stat
import sys
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

here = Path(__file__).parent
bytes_ = (here / "lock-runtime.json").read_bytes()
sha = lambda b: hashlib.sha256(b).hexdigest()
pin = "9fb13b1f4b9127bce6e2a0ef1a88cae0bdfa732708f723ae24a51c2c70f275ee"
if sha(bytes_) != pin:
    raise ValueError("Pinned wheel manifest differs")
wheelset = json.loads(bytes_)["wheels"]
if len(wheelset) != 6 or sys.version_info[:3] != (3,12,14):
    raise ValueError("Unsupported wheel set or interpreter")
target = here / "deps"
target.mkdir()
cache = here / "wheels"
cache.mkdir()
names = {"astropy_iers_data":"astropy-iers-data","astropy":"astropy","numpy":"numpy",
         "packaging":"packaging","pyerfa":"pyerfa","pyyaml":"PyYAML"}


def fetch(spec):
    filename = spec["file"]
    distribution, version = filename.split("-",2)[:2]
    pkg = names[distribution]
    with urllib.request.urlopen(f"https://pypi.org/pypi/{pkg}/{version}/json",timeout=30) as reply:
        raw = reply.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:
        raise ValueError("PyPI metadata above limit")
    hit, = (r for r in json.loads(raw)["urls"] if r["filename"]==filename)
    url = urllib.parse.urlsplit(hit["url"])
    if (url.scheme!="https" or url.netloc!="files.pythonhosted.org" or
            hit["digests"]["sha256"]!=spec["sha256"] or hit["size"]!=spec["bytes"] or hit["yanked"]):
        raise ValueError(f"{filename}: PyPI metadata differs from pin")
    path = cache / filename
    n = 0
    digest = hashlib.sha256()
    with urllib.request.urlopen(url.geturl(),timeout=60) as reply, path.open("xb") as file:
        if urllib.parse.urlsplit(reply.geturl()).netloc!="files.pythonhosted.org":
            raise ValueError("Unexpected wheel redirect")
        while chunk := reply.read(1024*1024):
            n += len(chunk)
            if n>spec["bytes"]:
                raise ValueError("Wheel exceeds pinned size")
            digest.update(chunk)
            file.write(chunk)
    if n!=spec["bytes"] or digest.hexdigest()!=spec["sha256"]:
        raise ValueError(f"{filename}: downloaded bytes differ")
    return {"package":pkg,"version":version,"url":url.geturl(),**spec}


with ThreadPoolExecutor(max_workers=3) as pool:
    resolved = list(pool.map(fetch,wheelset))

for spec in resolved:
    with zipfile.ZipFile(cache/spec["file"]) as bundle:
        entries = bundle.infolist()
        if sum(i.file_size for i in entries)>150*1024*1024:
            raise ValueError("Unpacked wheel exceeds limit")
        for entry in entries:
            name = PurePosixPath(entry.filename)
            if (not name.parts or name.is_absolute() or "\\" in entry.filename
                    or any(p in {".",".."} or ":" in p for p in name.parts)
                    or stat.S_ISLNK(entry.external_attr>>16)):
                raise ValueError("Invalid wheel member")
            if entry.is_dir():
                continue
            dst = target.joinpath(*name.parts)
            dst.parent.mkdir(parents=True,exist_ok=True)
            with dst.open("xb") as file:
                file.write(bundle.read(entry))

sys.path.insert(0,str(target))
import astropy
import numpy
from astropy.io import fits
from astropy.wcs import WCS

modules = {}
for module in (astropy,numpy,fits):
    origin = Path(module.__file__).resolve().relative_to(target.resolve()).as_posix()
    modules[module.__name__] = origin
if astropy.__version__!="7.2.0" or numpy.__version__!="2.3.5":
    raise ValueError("Wrong imported versions")
print(json.dumps({"schema":"BKL046_DECAM_PYPI_RUNTIME_RESTORE_V1",
                  "verifiedWheels":resolved,"manifestSha256":pin,"moduleOrigins":modules,
                  "python":sys.version.split()[0],"astropy":astropy.__version__,"numpy":numpy.__version__},
                 indent=2,sort_keys=True))
