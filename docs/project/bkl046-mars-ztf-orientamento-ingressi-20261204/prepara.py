from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT, DEPS, OUT = map(Path, sys.argv[1:])
sys.path.insert(0, str(DEPS))
from astropy.io import fits
from astropy.wcs import WCS

INPUT = ROOT/"BKL046-MARS-ZTF-ingressi-codificati-20261204"
PIN = "41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e"


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main():
    source = json.loads(read(INPUT/"riscontro.json", PIN))
    fields = {}
    for field in ("Orion", "M20"):
        row = source["fields"][field]
        pin = row["output"]
        path = INPUT/pin["name"]
        if len(read(path, pin["sha256"])) != pin["byteLength"]:
            raise ValueError("Encoded input length differs")
        with fits.open(path, checksum=True, memmap=False) as hdus:
            hdu, = hdus
            if hdu.verify_datasum() != 1 or hdu.verify_checksum() != 1 or list(hdu.data.shape) != row["shape"]:
                raise ValueError("Encoded FITS does not match receipt")
            w = WCS(hdu.header, relax=True)
            if not w.has_celestial or w.wcs.radesys != "ICRS":
                raise ValueError("FITS frame is not ICRS")
            points = []
            for x,y,expected in row["encodedSentinelsFitsRows"]:
                if expected != float(hdu.data[y,x]) or not 0 < expected < 1:
                    raise ValueError("Encoded FITS sentinel differs")
                a,d = w.all_pix2world([[x,y]], 0)[0]
                points.append([x,y,expected,float(a),float(d)])
        fields[field] = {"input": pin, "width": row["shape"][1], "height": row["shape"][0],
                         "sentinels": points, "referenceFrame": "ICRS"}
    return dict(schema="BKL046_ZTF_PJSR_PIXEL_AND_SKY_REFERENCE_V1", encodingStudyReceiptSha256=PIN, fields=fields,
                nativeConventionVerified=False)


(OUT/"riferimento.json").write_bytes(json.dumps(main(), sort_keys=True, indent=2, allow_nan=False).encode("ascii")+b"\n")