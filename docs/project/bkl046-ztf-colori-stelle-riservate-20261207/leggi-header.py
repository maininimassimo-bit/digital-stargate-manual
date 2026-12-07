import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

M20_MANIFEST = {
    "acquisizione.json": "babefac5389a7a47a4699b6b851d42685cd29e92a32881adfb5ffcab0a611646",
    "recupero.json": "aaec8bd4f264d622493653c85b7809e7fb6e39f38eb83415c6bff1e8dbb81973",
    "recupero-finale.json": "3ff9a620c802fec829dc15994393b0ac0974da22decabd63f435c8b4cde60d2c",
}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw


def extract(path, expected, ref, field):
    raw = pinned(path, expected)
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    with fits.open(BytesIO(raw)) as hdus:
        hdus.verify("exception")
        h = hdus[0].header
        if h["FIELDID"] != field or (h["CCDID"], h["QID"]) != (8, 1):
            raise ValueError("Unexpected instrument metadata")
        colour = h["PCOLOR"].replace(" ", "").casefold()
        if colour != "g-r":
            raise ValueError(f"Unexpected color {colour}")
        return dict(ref=ref, sha256=expected, colour=colour, coefficient=h["CLRCOEFF"],
                    zeroPoint=h["MAGZP"], date=h["OBSJD"])


def main(m20, orion):
    records = {}
    for leaf, expected in M20_MANIFEST.items():
        for row in json.loads(pinned(m20 / leaf, expected).decode("utf-8-sig")):
            if row["kind"] == "sciimg" and not row.get("unavailable"):
                ref = row["ref"]
                if ref in records:
                    raise ValueError("Duplicated M20 visit")
                records[ref] = extract(m20 / row["file"], row["sha256"], ref, 282)
    ordinal = ("20180904517975", "20181125305405", "20181228317211", "20190107228704")
    manifest = json.loads(pinned(orion / "acquisizione-v3.json",
                                 "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"))
    records_o = {}
    for row in manifest["inputs"]:
        ref = row["referenceId"]
        if row["field"] == "Orion" and row["role"] == "science" and ref in ordinal:
            records_o[ref] = extract(orion / "ritagli" / row["path"], row["sha256"], ref, 408)
    if len(records) != 10 or len(records_o) != 4:
        raise ValueError("Incomplete color coefficient roster")
    return dict(schema="BKL046_ZTF_PSF_COLOR_FITS_COEFFICIENTS_V1", M20=records, Orion=records_o)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True, allow_nan=False))