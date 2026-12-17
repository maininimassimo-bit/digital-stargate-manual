import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import numpy as np
from astropy.io import fits


def main():
    root, output = map(Path, sys.argv[2:])
    names = ("jfdp01opq", "jfdp01orq", "jfdp02vdq", "jfdp02vfq",
             "jfdp02vwq", "jfdp02w3q")
    headers = {}
    counts = {}
    geometry = {}
    for chip in (1, 2):
        hit, isolated, visit_1 = (np.zeros((2048, 4096), dtype=np.uint8) for _ in range(3))
        for index, name in enumerate(names):
            p = root / (name + "_flt.fits")
            if chip == 1:
                with p.open("rb") as source:
                    headers[name] = {"sha256": hashlib.file_digest(source, "sha256").hexdigest()}
            with fits.open(p, memmap=True) as hdus:
                primary = hdus[0].header
                science = hdus["SCI", chip].header
                if primary["SUBARRAY"] or primary["DETECTOR"] != "WFC":
                    raise ValueError(f"{name} is not a full ACS WFC frame")
                g = [science.get(key) for key in ("CCDCHIP", "LTV1", "LTV2",
                                                 "LTM1_1", "LTM2_2", "NAXIS1", "NAXIS2")]
                geometry.setdefault(chip, g)
                if g != geometry[chip] or g[0] not in (1, 2):
                    raise ValueError(f"{name} has a different detector geometry")
                headers[name].update({k: primary[k] for k in ("DATE-OBS", "DARKFILE", "EXPTIME")})
                dq = hdus["DQ", chip].data
                bit = (dq & 4096) != 0
                hit += bit
                isolated += bit & ((dq & 8192) == 0)
                if index < 2:
                    visit_1 += bit
        across = (visit_1 > 0) & (hit > visit_1)
        counts[chip] = {
            "detectorChip": geometry[chip][0],
            "occurrences0to6": np.bincount(hit.ravel(), minlength=7).tolist(),
            "exclude8192Occurrences0to6": np.bincount(isolated.ravel(), minlength=7).tolist(),
            "betweenVisits": int(across.sum()),
            "betweenVisitsWithout8192OnEveryOccurrence": int((across & (hit == isolated)).sum()),
        }
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump({"inputs": headers, "countsByExtver": counts,
                   "geometryByExtver": geometry, "independentDarkValidation": False,
                   "nativePixInsight": False}, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
