"""Check storage encodings before comparing FITS sample digests."""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import struct
import sys


INPUT_PIN = "c7d371c17bef7610680c4d699d09b09e9d76bb9450360013f63d9eb4c838e272"
STAMPS_PIN = "72b3166f75e5759dffd089a812863aed7a7567d12930da9fc376710bdfba13e1"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, pin):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == pin, "SOURCE_PIN:" + path.name)
    return json.loads(raw)


def main(root):
    sys.path.insert(0, str(root / "BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    import numpy as np
    manifest = pinned(root / "BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207/manifest.json", INPUT_PIN)
    stamps = pinned(root / "BKL046-Confronto-Nativo-Fotometria-Kernel-20261207/fonti/timbri.json", STAMPS_PIN)
    visits = {}
    for field in ("orion","m20"):
        for visit, roles in manifest[field]["exposures"].items():
            result = {}
            for role, expected in (("sciimg", -32),("mskimg", 16)):
                item = roles[role]
                path = root / item["relativePath"]
                with path.open("rb") as stream:
                    require(file_digest(stream,"sha256").hexdigest() == item["archiveSha256"], "ARCHIVE_PIN")
                with fits.open(path, do_not_scale_image_data=True, memmap=False) as image:
                    h = image[0].header
                    require((h["BITPIX"],h.get("BSCALE",1),h.get("BZERO",0)) == (expected,1,0),
                            "NON_IDENTITY_FITS_ENCODING")
                    pixels = image[0].data
                    numeric = dict(bitpix=expected,bscale=1,bzero=0,dtype=pixels.dtype.name)
                    if role == "mskimg":
                        require(pixels.dtype.kind == "i" and pixels.dtype.itemsize == 2, "MASK_DTYPE")
                        numeric["highBitPixels"] = int(np.count_nonzero(pixels < 0))
                    else:
                        require(pixels.dtype.kind == "f" and pixels.dtype.itemsize == 4, "SCIENCE_DTYPE")
                        numeric["finiteOutsideUnitInterval"] = int(np.count_nonzero(
                            np.isfinite(pixels) & ((pixels < 0) | (pixels > 1))))
                result[role] = dict(fitsSha256=item["fitsSha256"], **numeric)
            visits[field + "/" + visit] = result
    require(len(visits) == 14, "EXPOSURE_ROSTER")
    require({s["field"]+"/"+s["visit"] for s in stamps} == set(visits), "STAMP_ROSTER")
    samples = [star for visit in stamps for star in visit["stars"]]
    require(len(samples) == 616, "STAMP_COUNT")
    science = [value for star in samples for value in star["pixels"]]
    mask = [value for star in samples for value in star["mask"]]
    require(len(science) == len(mask) == 616 * 81, "PIXEL_COUNT")
    require(all(struct.unpack("<f",struct.pack("<f",value))[0] == value for value in science),
            "FLOAT32_ROUNDTRIP")
    require(all(type(value) is int and 0 <= value <= 65535 and
                (struct.unpack("<h",struct.pack("<H",value))[0] & 65535) == value for value in mask),
            "MASK_ROUNDTRIP")
    return dict(schema="BKL046_PHOTOMETRY_FITS_ENCODING_V1", visits=visits, scienceValues=len(science),
                scienceStampMin=min(science),scienceStampMax=max(science),maskValues=len(mask),
                maskStampMaximum=max(mask), maskStampHighBit=sum(value >= 32768 for value in mask),
                nativeImportVerified=False)


if __name__ == "__main__":
    report = main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    print(report["scienceValues"],report["maskValues"],report["scienceStampMin"],report["scienceStampMax"],
          sum(v["mskimg"]["highBitPixels"] for v in report["visits"].values()))
