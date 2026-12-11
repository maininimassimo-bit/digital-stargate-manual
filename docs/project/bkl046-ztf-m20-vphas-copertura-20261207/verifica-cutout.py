"""Verify the VPHAS+ pair on the same CCD at the M20 field centre."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
PINS = {
    "ha": ("de709653c44356d5ed4a320c61faaf8eebd8cf26e74b16a3b1ac50c8df3116be", "NB_659", 120),
    "r": ("6cb539655ce4a11eef606ddacb152e4eb620c3fa02438f956b8a77df3a95d16d", "r_SDSS", 25),
}


def main(runtime):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS

    center = SkyCoord(269.8563740082, -24.6630973855, unit="deg")
    checked = {}
    for key, (expected, band, time) in PINS.items():
        raw = (HERE / f"sample-{key}.fits").read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"{key}: changed input")
        with fits.open(BytesIO(raw), memmap=False) as image:
            image.verify("exception")
            head = image[0].header
            if len(image) != 2 or head["FILTER"] != band or head["EXPTIME"] != time:
                raise ValueError(f"{key}: unexpected image type")
            cutout = image[1]
            x, y = [float(q) for q in WCS(cutout.header).celestial.world_to_pixel(center)]
            height, width = cutout.data.shape
            if not (cutout.name == "ESO_CCD_#95" and cutout.header["BUNIT"] == "ADU"
                    and 0 <= x < width and 0 <= y < height and np.isfinite(cutout.data).all()):
                raise ValueError(f"{key}: invalid sample")
            checked[key] = dict(filter=band, exposureSeconds=time, date=head["DATE-OBS"],
                                ccd=cutout.name, shape=[height, width], centerPixel=[x, y],
                                finitePixels=int(cutout.data.size), unit=cutout.header["BUNIT"],
                                magZeroPoint=cutout.header.get("MAGZPT"), sha256=expected)
    return dict(schema="BKL046_M20_VPHAS_CENTRAL_FITS_V1", samples=checked,
                calibrationVerified=False, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))
