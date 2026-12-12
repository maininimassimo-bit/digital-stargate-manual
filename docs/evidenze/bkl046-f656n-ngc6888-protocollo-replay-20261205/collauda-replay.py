import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, sys.argv[2])
from astropy.io import fits
import numpy as np


directory = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("replay", directory / "replay.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


def sample(path, values, shift=0):
    hdus = [fits.PrimaryHDU()]
    for index, chip in ((1, 2), (2, 1)):
        sci = fits.ImageHDU(name="SCI")
        sci.header.update({"CCDCHIP": chip, "EXTVER": index, "CRPIX1": 1024 + shift})
        dq = np.zeros((2051, 4096), dtype=np.int16)
        dq[127:129, 2:4] = values
        mask = fits.ImageHDU(data=dq, name="DQ")
        mask.header["EXTVER"] = index
        hdus.extend((sci, mask))
    fits.HDUList(hdus).writeto(path)


with tempfile.TemporaryDirectory(prefix="dsg-ngc6888-dq-") as scratch:
    scratch = Path(scratch)
    old, current, displaced = (scratch / name for name in ("old.fits", "new.fits", "shift.fits"))
    sample(old, [[4096, 4096], [0, 4]])
    sample(current, [[4096, 0], [4096, 8]])
    diff = replay.compare(old, current, "fixture", np, fits)
    same = replay.compare(old, old, "fixture", np, fits)
    for result in diff.values():
        assert result == {"both": 1, "archivedOnly": 1, "regeneratedOnly": 1,
                          "otherBitsChanged": 1, "pixels": 8400896, "bit4096Exact": False}
    for result in same.values():
        assert result == {"both": 2, "archivedOnly": 0, "regeneratedOnly": 0,
                          "otherBitsChanged": 0, "pixels": 8400896, "bit4096Exact": True}
    sample(displaced, [[4096, 4096], [0, 4]], shift=1)
    try:
        replay.compare(old, displaced, "fixture", np, fits)
    except ValueError as error:
        assert str(error).startswith("Active WCS changed")
    else:
        raise AssertionError("Displaced WCS accepted")
    wrong = "0" * 64
    try:
        replay.verify(old, wrong)
    except ValueError as error:
        assert str(error).startswith("SHA-256 differs")
    else:
        raise AssertionError("Wrong bytes accepted")

result = {"runnerSha256": hashlib.sha256((directory / "replay.py").read_bytes()).hexdigest(),
          "syntheticCases": ["identical", "changes across row block", "wrong WCS", "wrong digest"],
          "astrodrizzleExecuted": False, "result": "PASS"}
with Path(sys.argv[3]).open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(result, indent=2, sort_keys=True), file=out)
