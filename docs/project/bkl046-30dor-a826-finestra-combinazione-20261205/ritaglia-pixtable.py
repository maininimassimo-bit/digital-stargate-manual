"""Cut a positioned MUSE FITS image pixel table without changing its WCS."""
import argparse
from hashlib import file_digest, sha256
import json
import re
from pathlib import Path
import tempfile
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("runtime", type=Path)
parser.add_argument("source", type=Path)
parser.add_argument("sha256")
parser.add_argument("destination", type=Path)
parser.add_argument("report", type=Path)
parser.add_argument("--lower", type=float, required=True)
parser.add_argument("--upper", type=float, required=True)
parser.add_argument("--block", type=int, default=16384)
parser.add_argument("--celestial-fixture", action="store_true",
                    help="allow a positioned degree-layout test fixture")
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
import numpy as np
from astropy.io import fits

MANDATORY = {"xpos": -32, "ypos": -32, "lambda": -32, "data": -32, "stat": -32,
             "dq": 32, "origin": 32}
COLUMNS = MANDATORY | {"weight": -32}
LIMITS = {"xpos": "X", "ypos": "Y", "lambda": "LAMBDA", "ifu": "IFU", "slice": "SLICE"}
PREFIX = "ESO DRS MUSE PIXTABLE LIMITS"
BLOCK_BYTES = 4*args.block


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def describe(hdus):
    rows = {}
    for hdu in hdus[1:]:
        hdr = hdu.header
        name = hdu.name.lower()
        shape = hdu.shape
        if (name not in COLUMNS or name in rows or not isinstance(hdu, fits.ImageHDU)
            or hdr["BITPIX"] != COLUMNS[name] or hdr.get("BSCALE", 1) != 1
            or hdr.get("BZERO", 0) != 0 or "BLANK" in hdr or not 1 <= len(shape) <= 2
            or min(shape) < 1 or (len(shape) == 2 and min(shape) != 1)):
            raise ValueError(f"Unsupported image column {name}")
        rows[name] = (hdu, int(np.prod(shape)))
    if not MANDATORY.keys() <= rows.keys() or len({n for _, n in rows.values()}) != 1:
        raise ValueError("Incomplete or inconsistent pixel table")
    return rows


if not (0 < args.block <= 262144 and np.isfinite([args.lower,args.upper]).all()
        and args.lower < args.upper):
    raise ValueError("Invalid bounds or block size")
if args.destination.exists() or args.report.exists():
    raise FileExistsError("Use new output paths")
if digest(args.source) != args.sha256:
    raise ValueError("Frozen input hash mismatch")

with fits.open(args.source, memmap=True) as hdus, tempfile.TemporaryDirectory(
         prefix="muse-window-", dir=args.destination.parent) as tmp:
    columns = describe(hdus)
    header = hdus[0].header.copy()
    spatial_unit = "deg" if args.celestial_fixture else "rad"
    if (tuple(columns[name][0].header.get("BUNIT") for name in ("xpos","ypos")) != (spatial_unit,)*2
        or (header["CTYPE1"],header["CTYPE2"]) != ("RA---TAN","DEC--TAN")
        or not np.isfinite(float(header["EXPTIME"])) or float(header["EXPTIME"]) <= 0):
        raise ValueError(f"TAN pixel table in {spatial_unit} with positive EXPTIME required")
    if args.celestial_fixture and header.get("ESO DRS MUSE PIXTABLE WCS") != "positioned (final)":
        raise ValueError("Celestial fixture must be fully positioned")
    arrays = {name: hdu.data.reshape(-1) for name, (hdu, _) in columns.items()}
    files = {name: Path(tmp)/name for name in columns}
    from contextlib import ExitStack
    ranges = {name: [float("inf"), -float("inf")] for name in LIMITS}
    checksums = {name: sha256() for name in columns}
    row_hash = sha256()
    selected, nrows = 0, columns["lambda"][1]
    range_keys = {key for key in header
                  if re.fullmatch(r"ESO DRS MUSE PIXTABLE EXP\d+ (FIRST|LAST)",key)}
    first, last = ("ESO DRS MUSE PIXTABLE EXP1 FIRST","ESO DRS MUSE PIXTABLE EXP1 LAST")
    if range_keys and (range_keys != {first,last} or (header[first],header[last]) != (0,nrows-1)):
        raise ValueError("Only a single source exposure per pixel table is supported")

    def accumulate(name,values):
        if not np.isfinite(values).all():
            raise ValueError(f"Nonfinite selected coordinates in {name}")
        lo, hi = ranges[name]
        ranges[name] = [min(lo,float(values.min())), max(hi,float(values.max()))]

    with ExitStack() as stack:
        output = {name: stack.enter_context(file.open("xb")) for name, file in files.items()}
        for start in range(0,nrows,args.block):
            stop = min(start+args.block,nrows)
            wave = arrays["lambda"][start:stop]
            keep = np.flatnonzero(np.isfinite(wave) & (wave >= args.lower) & (wave <= args.upper))
            if not keep.size:
                continue
            row_hash.update((start+keep).astype(">u8").tobytes())
            selected += int(keep.size)
            for name in files:
                values = arrays[name][start:stop][keep]
                raw = values.tobytes()
                output[name].write(raw)
                checksums[name].update(raw)
                if name in LIMITS:
                    accumulate(name,values)
                if name == "origin":
                    origin = values.astype(np.uint32)
                    accumulate("ifu",(origin >> 6) & 31)
                    accumulate("slice",origin & 63)
    if not selected or selected == nrows:
        raise ValueError("Empty window or no reduction in row count")
    if not (1 <= ranges["ifu"][0] <= ranges["ifu"][1] <= 24
            and 1 <= ranges["slice"][0] <= ranges["slice"][1] <= 48):
        raise ValueError("Pixel origin outside MUSE IFU or slice bounds")
    if range_keys:
        header[last] = selected-1
    for name in LIMITS:
        shift = float(header[f"CRVAL{1 if name == 'xpos' else 2}"]) if (
            args.celestial_fixture and name in {"xpos","ypos"}) else 0.
        for bound, value in zip(("LOW","HIGH"), ranges[name]):
            limit = int(value) if name in {"ifu","slice"} else float(np.float32(value+shift))
            header[f"HIERARCH {PREFIX} {LIMITS[name]} {bound}"] = limit

    assembled = [fits.PrimaryHDU(header=header)]
    mapped = []
    for name, (hdu, _) in columns.items():
        shape = (selected,) if len(hdu.shape) == 1 else (
            (selected,1) if hdu.shape[-1] == 1 else (1,selected))
        data = np.memmap(files[name], dtype=arrays[name].dtype, shape=shape, mode="r")
        mapped.append(data)
        extension = fits.ImageHDU(data=data, header=hdu.header)
        extension.header["EXTNAME"] = hdu.header["EXTNAME"]
        assembled.append(extension)
    candidate = Path(tmp)/"candidate.fits"
    try:
        fits.HDUList(assembled).writeto(candidate, checksum=True)
    finally:
        del assembled, data
        for array in mapped:
            array._mmap.close()
    with fits.open(candidate, memmap=True) as result:
        for name, (hdu, count) in describe(result).items():
            readback = sha256()
            values = hdu.data.reshape(-1)
            for start in range(0,count,args.block):
                readback.update(values[start:start+args.block].tobytes())
            if (count != selected or readback.hexdigest() != checksums[name].hexdigest()
                    or hdu.header.get("BUNIT") != columns[name][0].header.get("BUNIT")):
                raise ValueError(f"Reread differs in {name}")
        del values
        untouched = [card.keyword for card in header.cards
                     if not card.keyword.startswith(PREFIX) and card.keyword != last
                     and card.keyword not in {"CHECKSUM","DATASUM","","HISTORY","COMMENT"}]
        if any(result[0].header.get(key) != hdus[0].header.get(key) for key in untouched):
            raise ValueError("Primary metadata outside the window bounds changed")
    result_hash = digest(candidate)
    candidate.rename(args.destination)

report = {"inputSha256":args.sha256,"outputSha256":result_hash,"inputRows":nrows,
          "selectedRows":selected,"rowIdsSha256":row_hash.hexdigest(),
          "columnsSha256":{name:value.hexdigest() for name,value in checksums.items()},
          "requestedAngstrom":[args.lower,args.upper],"retainedLimits":ranges,
          "coordinateUnit":spatial_unit,"chunkBytesPerColumn":BLOCK_BYTES,"recipeEquivalenceVerified":False}
with args.report.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2)
    out.write("\n")