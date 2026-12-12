"""Screen G191B2B detections in a complete public nightly StarDICE DR0 index."""

import argparse
from ast import literal_eval
from collections import Counter
from hashlib import sha256
import json
from math import cos, hypot, isfinite, radians, sqrt
from pathlib import Path
import re
from statistics import median
import struct


RA = 15 * (5 + 5 / 60 + 30.6180977592 / 3600)
DEC = 52 + 49 / 60 + 51.919301604 / 3600
RADII = ("14.30", "19.60")
FLAGS = ("contaminated", "hasbads", "windowed", "unconverged", "blended", "glitch", "saturated")
FILE = r"IMG_(\d+)_photometric_cat_astrom_dr0\.npy"
BINARY = {"<f8": "<d", "<i2": "<h", "<i4": "<i", "<i8": "<q", "|b1": "<?"}


def digest(raw):
    return sha256(raw).hexdigest()


def npy(raw, required):
    if not raw.startswith(b"\x93NUMPY\x01\x00"):
        raise ValueError("Unexpected NPY version")
    start = 10 + struct.unpack_from("<H", raw, 8)[0]
    header = literal_eval(raw[10:start].decode("ascii").strip())
    if header["fortran_order"] or len(header["shape"]) != 1:
        raise ValueError("Unexpected NPY layout")
    width = 0
    fields = {}
    for name, dtype in header["descr"]:
        if dtype in BINARY:
            size = struct.calcsize(BINARY[dtype])
        elif re.fullmatch(r"<U\d+", dtype):
            size = 4 * int(dtype[2:])
        elif re.fullmatch(r"\|S\d+", dtype):
            size = int(dtype[2:])
        else:
            raise ValueError(f"Unknown dtype {dtype}")
        if name in required:
            fields[name] = width, dtype, size
        width += size
    if width == 0 or len(raw) != start + width * header["shape"][0] or fields.keys() != set(required):
        raise ValueError("Wrong NPY length or fields")
    for base in range(start, len(raw), width):
        row = {}
        for name, (offset, dtype, size) in fields.items():
            at = base + offset
            if dtype in BINARY:
                row[name] = struct.unpack_from(BINARY[dtype], raw, at)[0]
            else:
                encoding = "utf-32-le" if dtype.startswith("<U") else "ascii"
                row[name] = raw[at:at + size].decode(encoding).rstrip("\0")
        yield row


def screen(raw, expnum, meta):
    aperture = [f"{name}_{r}" for r in RADII for name in ("apfl", "apvar", "apother", "apbad")]
    cols = ("ra", "dec", "expnum", "band", "exptime", "objtype") + FLAGS + tuple(aperture)
    nearby = []
    for row in npy(raw, cols):
        if (row["expnum"], row["band"], row["exptime"]) != (expnum, meta["filterwheelfilter"], meta["cameraexptime"]):
            raise ValueError(f"Mismatch between summary and catalog {expnum}")
        distance = 3600 * hypot((row["ra"] - RA) * cos(radians(DEC)), row["dec"] - DEC)
        if distance <= 5:
            nearby.append((distance, row))
    result = {"exposure": expnum, "band": meta["filterwheelfilter"], "candidateCount": len(nearby)}
    if len(nearby) != 1:
        return {**result, "reasons": ["noUniqueMatchWithin5Arcsec"]}
    distance, row = nearby[0]
    result["distanceArcsec"] = distance
    reasons = [flag for flag in FLAGS if row[flag]]
    if row["objtype"] != 0:
        reasons.append("notStellar")
    if any(not isfinite(row[key]) for key in aperture):
        reasons.append("nonfiniteAperture")
    if any(row[f"apbad_{r}"] != 0 or row[f"apother_{r}"] != 0 for r in RADII):
        reasons.append("flaggedApertureContribution")
    if any(row[f"apfl_{r}"] <= 0 or row[f"apvar_{r}"] <= 0 for r in RADII) or row["exptime"] <= 0:
        reasons.append("nonpositivePhotometricInput")
    result["reasons"] = reasons
    if not reasons:
        result["aperture"] = {r: {"rateADUPerSecond": row[f"apfl_{r}"] / row["exptime"],
                                  "reportedSigmaADUPerSecond": sqrt(row[f"apvar_{r}"]) / row["exptime"]}
                              for r in RADII}
    return result


def analyze(folder, summary_path):
    index = (folder / "index.html").read_bytes()
    sources = json.loads((folder / "sources.json").read_bytes())
    expected = set(re.findall(r'href="(' + FILE.replace("(\\d+)", "\\d+") + r')"', index.decode("utf-8")))
    if len(sources) != len(expected) or {s["name"] for s in sources} != expected:
        raise ValueError("Nightly index and downloaded catalog list differ")
    summary = summary_path.read_bytes()
    summary_cols = ("mountTARGET", "filterwheelfilter", "EXPNUM", "cameraexptime")
    metadata = {int(row["EXPNUM"]): row for row in npy(summary, summary_cols)
                if re.sub(r"[^A-Z0-9]", "", row["mountTARGET"].upper()) == "G191B2B"}
    results = []
    for source in sorted(sources, key=lambda row: row["name"]):
        name = source["name"]
        raw = (folder / name).read_bytes()
        if len(raw) != source["bytes"] or digest(raw) != source["sha256"]:
            raise ValueError(f"Catalog bytes changed: {name}")
        expnum = int(re.fullmatch(FILE, name)[1])
        if expnum not in metadata:
            raise ValueError(f"Catalog does not match target metadata: {name}")
        results.append(screen(raw, expnum, metadata[expnum]))
    accepted = [row for row in results if not row["reasons"]]
    medians = {}
    for band in sorted({row["band"] for row in accepted}):
        group = [row for row in accepted if row["band"] == band]
        medians[band] = {"accepted": len(group), "medianRateADUPerSecond":
                         {r: median(row["aperture"][r]["rateADUPerSecond"] for row in group) for r in RADII}}
    return {"schema": "BKL046_STARDICE_DR0_G191B2B_NIGHT_CATALOG_SCREEN_V1",
            "night": "2023_03_30", "summarySha256": digest(summary), "indexSha256": digest(index),
            "targetIcrsDegrees": [RA, DEC], "matchRadiusArcsec": 5, "indexCatalogs": len(expected),
            "targetMetadataRows": len(metadata), "accepted": len(accepted),
            "rejectionReasons": dict(Counter(reason for row in results for reason in row["reasons"])),
            "acceptedByBand": medians, "exposures": results,
            "absoluteCalibrationQualified": False, "nativeExecutions": 0, "scientificClosures": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("catalogs", "summary", "output"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    report = analyze(args.catalogs, args.summary)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
