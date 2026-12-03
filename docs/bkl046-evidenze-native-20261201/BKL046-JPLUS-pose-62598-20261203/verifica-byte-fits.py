"""Verify FITS HDU sums directly over the stored bytes; Astropy locates HDU boundaries only."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("runtime", type=Path)
parser.add_argument("frames", type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
import numpy as np
from astropy.io import fits

ONES = 0xffffffff

def fold(value):
    while value >> 32:
        value = (value & ONES) + (value >> 32)
    return value

def scan(stream, offset, length):
    if offset % 2880 or length % 2880:
        raise ValueError("Non-aligned FITS HDU span")
    stream.seek(offset)
    remaining = length
    total = 0
    while remaining:
        size = min(remaining, 1024 * 1024)
        block = stream.read(size)
        if len(block) != size:
            raise EOFError("Short FITS block")
        total = fold(total + int(np.frombuffer(block, dtype=">u4").sum(dtype=np.uint64)))
        remaining -= size
    return total

def verify_frame(root, frame):
    path = root / frame["filename"]
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != frame["sha256"]:
            raise ValueError("FITS differs from acquisition manifest")
        with fits.open(path, disable_image_compression=True) as hdus:
            observed = {}
            for hdu in hdus:
                head = hdu.header
                position = hdu.fileinfo()
                start, data, span = (position[key] for key in ("hdrLoc", "datLoc", "datSpan"))
                data_sum = scan(stream, data, span)
                hdu_sum = fold(scan(stream, start, data - start) + data_sum)
                observed[hdu.name] = {
                    "dataSumComputed": data_sum, "hduSumHex": f"{hdu_sum:08x}",
                    "dataSumDeclared": int(head["DATASUM"]) if "DATASUM" in head else None,
                    "checkSumDeclared": head.get("CHECKSUM"),
                    "dataSumMatches": data_sum == int(head["DATASUM"]) if "DATASUM" in head else None,
                    "checkSumMatches": hdu_sum == ONES if "CHECKSUM" in head else None,
                    "zDataSum": head.get("ZDATASUM"), "zCheckSum": head.get("ZHECKSUM"),
                    "floatQuantization": head.get("ZQUANTIZ"),
                }
            return {"id": frame["rcId"], "hdus": observed}

raw = (args.frames / "acquisizione.json").read_bytes()
result = {"manifestSha256": hashlib.sha256(raw).hexdigest(),
          "frames": [verify_frame(args.frames, frame) for frame in json.loads(raw)["frames"]]}
print(json.dumps(result, indent=2, allow_nan=False))
