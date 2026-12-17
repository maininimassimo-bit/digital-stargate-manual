"""Check archived first-SCI footprints in two WFC3 narrowband fields."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys


PINS = {
    ("ibch01ttq", "flt", "F656N", 11923): "a3c929792f8caf05e00240c6dbba5880c7f6d57c7653abc0327d999acd41ad2c",
    ("ibch01tvq", "flt", "F502N", 11923): "eb6722cce06f3ff0c3ef34dd67c992eedb791d99131845dc9007d70ecdc85c1a",
    ("ibch01u9q", "flt", "F673N", 11923): "8651dc70296543386845a866b1e585f5e77f4d4b7565ed5a022888db0fb6ee9e",
    ("ifi403n5q", "flc", "F656N", 17693): "a541f34a2af194ea7d637fa8846cb8175c36003cb0722cbc3c2a886855d4a271",
    ("ifi403n8q", "flc", "F502N", 17693): "5cd6cda8aa0ebd78f9fc673fd10735f7e2ed9a98afdcaee0b431e6ac832d3c90",
    ("ifi405agq", "flc", "F673N", 17693): "842d0b4dd9cb0bc55127763f5a15518193306538087f2b911c6c95ddbb7f2876",
}


def read(directory, fits, wcs):
    views = {}
    exposed = []
    for (root, product, filter_name, pid), pin in PINS.items():
        data = (directory / f"{root}-{product}.header").read_bytes()
        if len(data) != 57600 or hashlib.sha256(data).hexdigest() != pin:
            raise ValueError(f"Bad partial FITS object: {root}")
        with io.BytesIO(data) as stream:
            h, s = fits.Header.fromfile(stream), fits.Header.fromfile(stream)
        if ((h["ROOTNAME"], h["FILTER"], h["PROPOSID"], h["IMAGETYP"]) != (root, filter_name, pid, "EXT")
                or (s["EXTNAME"], s["CCDCHIP"], s["BUNIT"]) != ("SCI", 2, "ELECTRONS")
                or s["CTYPE1"] != "RA---TAN-SIP" or h["EXPTIME"] <= 0):
            raise ValueError("Header binding differs")
        shape = (s["NAXIS1"], s["NAXIS2"])
        for keyword in list(s):
            if keyword.startswith(("D2IM", "CPDIS", "DP1", "DP2")):
                del s[keyword]
        transform = wcs.WCS(s, naxis=2)
        if not transform.has_celestial or transform.sip is None:
            raise ValueError("Header lacks celestial TAN/SIP transform")
        views[pid,filter_name] = (transform, shape)
        exposed.append(dict(dataset=root, product=product, filter=filter_name, proposal=pid,
                            imageType=h["IMAGETYP"], scienceChip=s["CCDCHIP"], dimensions=list(shape),
                            exposureSec=h["EXPTIME"], target=h["TARGNAME"], sha256=pin))
    results = []
    for pid in (11923, 17693):
        anchor, shape = views[pid,"F656N"]
        x, y = np.meshgrid(*(np.linspace(10, length-11, 51) for length in shape))
        coords = np.column_stack((x.ravel(),y.ravel()))
        world = anchor.all_pix2world(coords, 0)
        shared = np.full(len(coords), True)
        for filter_name in ("F502N", "F673N"):
            transform, dims = views[pid,filter_name]
            px = transform.all_world2pix(world, 0, tolerance=1e-6)
            shared &= (np.isfinite(px).all(axis=1) & np.all(px >= 10, axis=1)
                       & np.all(px < np.asarray(dims)-10, axis=1))
        results.append(dict(proposal=pid, gridPoints=len(coords), commonChip2Points=int(shared.sum()),
                            approximateFraction=float(shared.mean())))
    return dict(schema="BKL046-WFC3-archived-header-fixtures-v666", headers=exposed,
                approximateFootprints=results, pixelMaskChecked=False, countsMeasured=False,
                detectorLookupDistortionApplied=False, scientificClosures=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.site.resolve()))
    import numpy as np
    from astropy import wcs
    from astropy.io import fits
    print(json.dumps(read(args.directory, fits, wcs), indent=2))