from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[3])
from astropy.io import fits
import numpy as np


FLC = {
    "ifiv01leq": (168439680, "290fdbd19a66776544ef8a27dd02071165bd1200f9cb3d3de6c7f0eed62a3443"),
    "ifiv02ifq": (168675840, "a1f8bf39ce7c2b92c75fc8568a3fc81e5ab0e80a21040a07df511264b5360079"),
}
GEOMETRY = ("CCDCHIP", "LTV1", "LTV2", "LTM1_1", "LTM1_2", "LTM2_1", "LTM2_2", "BINAXIS1", "BINAXIS2")
CALS = ("CAL_VER", "CRCORR", "DQICORR", "DRIZCORR", "PCTECORR", "ASN_ID", "MDRIZTAB")
BIT = 4096


def verify(file, size, expected):
    assert file.stat().st_size == size
    with file.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == expected


def compare(first, second):
    assert first.shape == second.shape == (2051, 4096)
    keys = ("bitBoth", "bitFltOnly", "bitFlcOnly", "anyDqDifferent", "otherBitsDifferent")
    counts = dict.fromkeys(keys, 0)
    for start in range(0, first.shape[0], 128):
        a = first[start:start + 128].astype(np.uint16)
        b = second[start:start + 128].astype(np.uint16)
        fa, fb = (a & BIT) != 0, (b & BIT) != 0
        differences = a ^ b
        measures = (fa & fb, fa & ~fb, fb & ~fa, differences != 0,
                    (differences & (0xFFFF ^ BIT)) != 0)
        for key, values in zip(keys, measures, strict=True):
            counts[key] += int(np.count_nonzero(values))
    return counts


def main():
    directory, seed = map(Path, sys.argv[1:3])
    raw = (directory / "ingressi.json").read_bytes()
    pin = "fc811b363749ea881d012bd2bd65d7a0f6d1ffc5f2e963ef2c6e4641498a9991"
    assert sha256(raw).hexdigest() == pin
    records = {row["filename"]: row for row in json.loads(raw)["files"]}
    assert set(records) == {f"{exposure}_{stage}.fits"
                            for exposure in FLC for stage in ("raw", "flt")}
    result = {}
    for exposure, (size, expected) in FLC.items():
        flc = seed / f"{exposure}-flc.fits"
        verify(flc, size, expected)
        paths = {"flc": flc}
        for stage in ("raw", "flt"):
            name = f"{exposure}_{stage}.fits"
            row = records[name]
            paths[stage] = directory / name
            verify(paths[stage], row["size"], row["sha256"])
        with ExitStack() as stack:
            hdus = {stage: stack.enter_context(fits.open(path, memmap=True))
                    for stage, path in paths.items()}
            for file in hdus.values():
                file.verify("exception")
                assert file[0].header["ROOTNAME"].lower() == exposure
            chips = {}
            for version, chip in ((1, 2), (2, 1)):
                assert all(file["SCI", version].header["CCDCHIP"] == chip for file in hdus.values())
                before = hdus["raw"]["DQ", version]
                a, b = [hdus[stage]["DQ", version] for stage in ("flt", "flc")]
                assert before.data is None and before.header["NAXIS"] == 0
                assert (before.header["NPIX2"], before.header["NPIX1"]) == hdus["raw"]["SCI", version].shape
                ah, bh = [hdus[stage]["SCI", version].header for stage in ("flt", "flc")]
                assert all(ah.get(key) == bh.get(key) for key in GEOMETRY)
                assert all(a.header.get(key) == b.header.get(key) for key in GEOMETRY)
                chips[str(chip)] = {
                    "rawDqConstant": before.header["PIXVALUE"],
                    "calibratedPixelCount": int(np.prod(a.shape)),
                    **compare(a.data, b.data),
                }
            result[exposure] = {
                "calibration": {stage: {key: file[0].header.get(key) for key in CALS}
                                for stage, file in hdus.items()},
                "flcSha256": expected,
                "byChip": chips,
            }
    report = {"inputManifestSha256": pin, "bit": BIT, "exposures": result}
    with Path(sys.argv[4]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
