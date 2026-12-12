"""Compare the two archival renditions of each previously excluded EMMI frame."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys

from astropy.io import fits
from unlzw3 import unlzw


def read(path, archive_id):
    wire = path.read_bytes()
    if not wire.startswith(b"\x1f\x9d"):
        raise ValueError(f"{path.name}: not an ESO Unix compress file")
    raw = unlzw(wire)
    with fits.open(BytesIO(raw), checksum=True, memmap=False) as frames:
        frames.verify("exception")
        if len(frames) != 1 or frames[0].header["ARCFILE"] != archive_id + ".fits":
            raise ValueError(f"{path.name}: archive identity differs")
        hdu = frames[0]
        if hdu.data.ndim != 2:
            raise ValueError(f"{path.name}: wrong FITS image type")
        info = hdu.fileinfo()
        if info["datLoc"] + info["datSpan"] != len(raw):
            raise ValueError(f"{path.name}: uncompressed size differs")
        data = raw[info["datLoc"]:]
        header = raw[:info["datLoc"]]
    return wire, header, data


def main():
    directory, output = map(Path, sys.argv[1:])
    frames = []
    time_card = re.compile(rb"(?<=COMMENT processed by hotfly version 2\.0 on )\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}(?= UT)")
    for archive_id in ("ONTT.1993-01-04T06:13:03.000", "ONTT.1996-01-24T06:16:57.000"):
        leaf = archive_id.replace(":", "-")
        a, ha, da = read(directory/(leaf + ".fits.Z"), archive_id)
        b, hb, db = read(directory/(leaf + ".fits.replica.fits.Z"), archive_id)
        replacement = b"0000-00-00T00:00:00.000"
        na, ca = time_card.subn(replacement, ha)
        nb, cb = time_card.subn(replacement, hb)
        if ca != 1 or cb != 1 or ha == hb or na != nb or da != db:
            raise ValueError(f"{leaf}: not explained by exactly one hotfly 2.0 timestamp")
        frames.append(dict(archiveId=archive_id,originalWireSha256=sha256(a).hexdigest(),
                           secondWireSha256=sha256(b).hexdigest(),pixelBlockSha256=sha256(da).hexdigest(),
                           normalizedFitsSha256=sha256(na+da).hexdigest(),
                           differingField="Hotfly 2.0 processing time in COMMENT",pixelBlockIdentical=True))
    payload = dict(schema="BKL046_NGC1850_EMMI_HOTFLY_RECONCILIATION_V1", frames=frames)
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
