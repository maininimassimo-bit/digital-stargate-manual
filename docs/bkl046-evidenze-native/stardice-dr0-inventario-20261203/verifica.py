"""Census of G191B2B exposures in the nightly StarDICE DR0 summaries."""

import argparse
from ast import literal_eval
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import struct


NUMBER_FORMATS = {"<f8": "<d", "<i8": "<q"}


def summary_rows(raw):
    if not raw.startswith(b"\x93NUMPY\x01\x00"):
        raise ValueError("Unexpected NPY version")
    start = 10 + struct.unpack_from("<H", raw, 8)[0]
    header = literal_eval(raw[10:start].decode("ascii").strip())
    if header["fortran_order"] or len(header["shape"]) != 1:
        raise ValueError("Unexpected NPY layout")
    offsets = {}
    width = 0
    for field, dtype in header["descr"]:
        offsets[field] = (width, dtype)
        if dtype in NUMBER_FORMATS:
            width += 8
        elif re.fullmatch(r"<U[1-9]\d*", dtype):
            width += 4 * int(dtype[2:])
        else:
            raise ValueError(f"Unsupported field type: {dtype}")
    if width == 0 or len(raw) != start + width * header["shape"][0]:
        raise ValueError("Unexpected NPY data length")
    names = ("mountTARGET", "filterwheelfilter", "EXPNUM", "cameraexptime", "MOUNTALT")
    missing = set(names) - offsets.keys()
    if missing:
        return None, sorted(missing)
    return decode_rows(raw, start, width, header["shape"][0], names, offsets), []


def decode_rows(raw, start, width, count, names, offsets):
    for row in range(count):
        values = []
        for field in names:
            offset, dtype = offsets[field]
            cursor = start + row * width + offset
            if dtype in NUMBER_FORMATS:
                values.append(struct.unpack_from(NUMBER_FORMATS[dtype], raw, cursor)[0])
            else:
                size = int(dtype[2:]) * 4
                values.append(raw[cursor:cursor + size].decode("utf-32-le").rstrip("\0"))
        yield values


def census(folder):
    index = (folder / "index.html").read_bytes()
    expected = set(re.findall(rb'href="(\d{4}_\d{2}_\d{2})/"', index))
    sources = json.loads((folder / "sources.json").read_bytes())
    if len(sources) != len(expected) or {s["night"].encode("ascii") for s in sources} != expected:
        raise ValueError("Incomplete nightly summaries")
    result = []
    aliases = Counter()
    for source in sorted(sources, key=lambda row: row["night"]):
        night = source["night"]
        raw = (folder / f"{night}.npy").read_bytes()
        if len(raw) != source["bytes"] or sha256(raw).hexdigest() != source["sha256"]:
            raise ValueError(f"Unexpected bytes in {night}")
        bands = Counter()
        usable_metadata = Counter()
        exposure_ids = set()
        rows, missing = summary_rows(raw)
        if rows is None:
            result.append({"night": night, "byFilter": None, "missingColumns": missing})
            continue
        for target, band, expnum, exposure, altitude in rows:
            aliases[target] += 1
            if re.sub(r"[^A-Z0-9]", "", target.upper()) != "G191B2B":
                continue
            if not isfinite(expnum) or expnum != int(expnum) or expnum <= 0 or expnum in exposure_ids:
                raise ValueError(f"Invalid candidate exposure ID in {night}")
            exposure_ids.add(expnum)
            bands[band] += 1
            if isfinite(exposure) and exposure > 0 and isfinite(altitude) and 0 < altitude <= 90:
                usable_metadata[band] += 1
        result.append({"night": night, "byFilter": dict(bands),
                       "withPositiveExposureAndAltitude": dict(usable_metadata)})
    return {
        "schema": "BKL046_STARDICE_DR0_G191B2B_METADATA_CENSUS_V1",
        "indexSha256": sha256(index).hexdigest(),
        "nightsListed": len(expected), "matchedNights": sum(bool(r["byFilter"]) for r in result),
        "targetAliases": dict(aliases), "nights": result,
        "aperturePhotometryVerified": False, "absoluteCalibrationQualified": False,
        "nativeExecutions": 0, "scientificClosures": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    content = census(args.input)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(content, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
