from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import stat
import sys
import zipfile


WHEELSET = ("numpy-2.3.5-", "astropy-7.2.0-", "astropy_iers_data-0.2026.11.23.0.35.53-",
            "pyerfa-2.0.1.5-", "packaging-26.4-", "pyyaml-6.0.4-")
LOCK = "781e6ba45048a6679457951d95514504ee13d093428b8d52b5fdc47087f21b0e"


def digest(data):
    return sha256(data).hexdigest()


def prepare(source, target):
    target.mkdir()
    with zipfile.ZipFile(source) as bundle:
        raw = bundle.read("wheels.json")
        if digest(raw) != LOCK:
            raise ValueError("Pinned wheel lock differs")
        selected = [spec for spec in json.loads(raw) if spec["file"].startswith(WHEELSET)]
        if len(selected) != len(WHEELSET):
            raise ValueError("Dependency set differs")
        for spec in selected:
            raw = bundle.read("wheels/"+spec["file"])
            if len(raw) != spec["bytes"] or digest(raw) != spec["sha256"]:
                raise ValueError("Pinned wheel differs")
            with zipfile.ZipFile(BytesIO(raw)) as wheel:
                for member in wheel.infolist():
                    name = PurePosixPath(member.filename)
                    if (name.is_absolute() or any(p in (".", "..") or ":" in p or chr(92) in p for p in name.parts)
                        or stat.S_ISLNK(member.external_attr >> 16)):
                        raise ValueError("Invalid wheel member")
                    if member.is_dir():
                        continue
                    destination = target.joinpath(*name.parts)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with destination.open("xb") as out:
                        out.write(wheel.read(member))
    sys.path.insert(0, str(target))
    import numpy
    import astropy
    from astropy.io import fits
    from astropy.wcs import WCS
    if numpy.__version__ != "2.3.5" or astropy.__version__ != "7.2.0":
        raise ValueError("Verified runtime did not import")
    print(json.dumps({"wheelLockSha256": LOCK, "wheels": selected,
                      "numpy": numpy.__version__, "astropy": astropy.__version__}, sort_keys=True))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
