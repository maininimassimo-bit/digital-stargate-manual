"""Check bounded row extraction against a standard FITS read of a reference MUSE table."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

file, runtime, output, reference = map(Path, sys.argv[1:5])
block = int(sys.argv[5])
if block < 1:
    raise ValueError("Block must be positive")
sys.path.insert(0, str(runtime))
import numpy as np
from astropy.io.fits import HDUList, ImageHDU, PrimaryHDU, open as open_fits

required = {"xpos": -32, "ypos": -32, "lambda": -32, "data": -32,
            "dq": 32, "stat": -32, "origin": 32}
optional = {"weight": -32}
lower, upper = np.float32(6563.0), np.float32(6575.0)

def descriptor(hdus, size):
    columns = {}
    for hdu in hdus[1:]:
        hdr = hdu.header
        name = hdu.name.lower()
        if name in columns or name not in required | optional:
            raise ValueError(f"Unexpected image column: {name}")
        axes = [int(hdr[f"NAXIS{a}"]) for a in range(1, hdr["NAXIS"] + 1)]
        if (hdr["XTENSION"].strip() != "IMAGE" or hdr["BITPIX"] != (required | optional)[name]
                or hdr.get("BSCALE", 1) != 1 or hdr.get("BZERO", 0) != 0
                or "BLANK" in hdr or not 1 <= len(axes) <= 2 or min(axes) < 1
                or (len(axes) == 2 and min(axes) != 1)):
            raise ValueError(f"Unsupported scaled or non-vector image column: {name}")
        count = int(np.prod(axes))
        pos = hdu.fileinfo()["datLoc"]
        if pos + count * 4 > size:
            raise ValueError(f"Truncated image column: {name}")
        columns[name] = (pos, count)
    if not required.keys() <= columns.keys() or len({n for _, n in columns.values()}) != 1:
        raise ValueError("Missing or unequal columns")
    return columns

def windowed_select(hdus, path):
    columns = descriptor(hdus, path.stat().st_size)
    rows = columns["lambda"][1]
    digests = {name: sha256() for name in columns}
    row_hash = sha256()
    selected, nonfinite, payload_read = 0, 0, 0
    with path.open("rb") as stream:
        def read(name, start, count):
            nonlocal payload_read
            stream.seek(columns[name][0] + start * 4)
            buf = stream.read(count * 4)
            if len(buf) != count * 4:
                raise ValueError(f"Short read: {name}")
            payload_read += len(buf)
            return np.frombuffer(buf, dtype=">f4" if (required | optional)[name] == -32 else ">i4")

        for start in range(0, rows, block):
            count = min(block, rows - start)
            wave = read("lambda", start, count)
            finite = np.isfinite(wave)
            nonfinite += int(np.count_nonzero(~finite))
            indices = np.flatnonzero(finite & (wave >= lower) & (wave <= upper))
            if not len(indices):
                continue
            row_hash.update((indices + start).astype(">u8").tobytes())
            selected += len(indices)
            for name in columns:
                values = wave if name == "lambda" else read(name, start, count)
                digests[name].update(values[indices].tobytes())
    return selected, row_hash.hexdigest(), {k: v.hexdigest() for k, v in digests.items()}, nonfinite, payload_read

with reference.open("rb") as stream:
    reference_sha = file_digest(stream, "sha256").hexdigest()
if reference_sha != "8eeb40f445d09f8b512055d5ac08e15f1405e20d1ccaee1cb9d1b29c9f1c537c":
    raise ValueError("Reference archive member differs")

def write_image_layout(original, destination):
    images = [PrimaryHDU()]
    for key, bitpix in required.items():
        data = np.asarray(original[key], dtype=">f4" if bitpix == -32 else ">i4")
        images.append(ImageHDU(data=data.reshape(-1, 1), name=key))
    HDUList(images).writeto(destination, overwrite=False)

with open_fits(reference, memmap=True) as hdus:
    table = hdus[1].data
    if not file.exists():
        write_image_layout(table, file)

    with open_fits(file, memmap=True) as images:
        selected, row_hash, actual, nonfinite, payload_read = windowed_select(images, file)
    # Compare against an independent read of the original binary-table layout.
    waves = table["lambda"]
    ids = np.where(np.isfinite(waves) & (waves >= lower) & (waves <= upper))[0]
    expected = {key: sha256(table[key][ids].tobytes()).hexdigest() for key in actual}
    if not 0 < selected == len(ids) < len(waves) or expected != actual:
        raise ValueError("Reference read differs or spectral window is degenerate")
    if row_hash != sha256(ids.astype(">u8").tobytes()).hexdigest():
        raise ValueError("Selected rows differ")
    if nonfinite != int(np.count_nonzero(~np.isfinite(waves))):
        raise ValueError("Nonfinite wavelength count differs")
    result = dict(source=reference.name, sourceSha256=reference_sha, inputRows=len(waves),
                  spectralWindowAngstrom=[float(lower), float(upper)], selectedRows=selected,
                  rowIdsSha256=row_hash, selectedColumnsSha256=actual,
                  ignoredNonfiniteWavelengthRows=nonfinite, recipeEquivalenceVerified=False,
                  originalA826TablesUsed=False)
with output.open("xb") as stream:
    stream.write((json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
print(json.dumps(dict(chunkRows=block, oneColumnChunkBytes=block * 4, payloadBytesRead=payload_read)))