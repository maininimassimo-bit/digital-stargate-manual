"""Verify selected raw S1 response against the independently downloaded original."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.io import fits
import numpy as np


def main(directory):
    originals = json.loads((directory / "originali.json").read_bytes())
    selection = json.loads((directory / "raw-detectors.json").read_bytes())
    raw, selected = [
        json.loads((directory / name).read_bytes())["observed"]
        for name in ("riscontro-originali.json", "riscontro-selezione-esteso.json")
    ]
    outputs = []
    for source, trimmed in zip(originals["files"], selection["exposures"], strict=True):
        exp = source["exposure"]
        if exp != trimmed["exposure"] or source["md5"] != trimmed["archiveParentMd5"]:
            raise ValueError(f"{exp}: source identity differs")
        with fits.open(directory / source["name"], memmap=False) as a, fits.open(directory / trimmed["file"], memmap=False) as b:
            x, y = a[trimmed["selectedHdu"]], b[1]
            if ((a[0].header["EXPNUM"], b[0].header["EXPNUM"]) != (exp, exp)
                    or (x.header["EXTNAME"], y.header["EXTNAME"]) != ("S1", "S1")
                    or x.data.dtype != y.data.dtype or not np.array_equal(x.data, y.data)):
                raise ValueError(f"{exp}: raw S1 arrays differ")
            count = x.data.size
        o, = [r for r in raw if r["exp"] == exp]
        t, = [r for r in selected if r["exp"] == exp]
        if {k:v for k,v in o.items() if k != "rawId"} != {k:v for k,v in t.items() if k != "rawId"}:
            raise ValueError(f"{exp}: derived measurements differ")
        outputs.append({"exposure": exp, "pixelsIdentical": count, "parentVerifiedMd5": source["md5"],
                        "parentSha256": source["sha256"], "selectionSha256": trimmed["sha256"]})
    result = {"observed": outputs, "scope": "Whole raw S1 array and derived measurements",
              "reportBasedOnOriginalsSha256": sha256((directory / "riscontro-originali.json").read_bytes()).hexdigest(),
              "reportBasedOnSelectionSha256": sha256((directory / "riscontro-selezione-esteso.json").read_bytes()).hexdigest()}
    with (directory / "confronto.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))