"""Verify where the five STIS 8271 SMP79-labelled products actually point."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

CENSUS = "35667e77aa68fc200b9d67d7e5bf875bf70385c39f1d48d0b9a8d6bfc70a44a2"
PRODUCTS = {
    "o5bm17010_crj.fits": "1e4e1fe8f945c8b8a950a17d9dfe4163ad5263b5fdc1c1c1034f3361344ba310",
    "o5bm17020_crj.fits": "815aafcc1f475c3b4ac5ba5ed2dccdd4e609645f06278cb9937082e1a3d6174f",
    "o5bm17030_crj.fits": "212625f4e827284a34481ddf071767b0fa8d6777382b3f42500f247445e1520e",
    "o5bm17g6q_flt.fits": "f39c0a123aa0ba6e779880ac738b04fea0f78559d3c71538cbdd6478f9614d17",
    "o5bm17g9q_flt.fits": "368489df3f405b0329361a37c1bb77faa271cd92852809194a5cf4cce95e9087",
}


def pinned(path, digest):
    with path.open("rb") as stream:
        from hashlib import file_digest
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"{path.name}: fingerprint differs")


def coordinates(header, ra, dec):
    return SkyCoord(header[ra], header[dec], unit="deg", frame="icrs")


def main(census, directory, output):
    raw = census.read_bytes()
    if sha256(raw).hexdigest() != CENSUS:
        raise ValueError("Different source catalogue")
    source, = [row for row in json.loads(raw)["rows"] if row["target"] == "LMC-SMP-79"]
    ra, dec = source["positionJ2000"]
    pos = SkyCoord(ra, dec, unit=("hourangle", "deg"), frame="icrs")
    products = []
    for name, digest in PRODUCTS.items():
        path = directory / name
        pinned(path, digest)
        with fits.open(path, memmap=False) as stack:
            header = stack[0].header
            if (header["TARGNAME"], header["APERTURE"], header["PROPOSID"]) != ("LMC-SMP-79", "50CCD", 8271):
                raise ValueError("Unexpected target label or aperture")
            sci = stack["SCI"].header
            requested = coordinates(header, "RA_TARG", "DEC_TARG")
            aperture = coordinates(sci, "RA_APER", "DEC_APER")
            result = {
                "file": name, "size": path.stat().st_size, "sha256": digest,
                "mode": header["OPT_ELEM"], "aperture": header["APERTURE"],
                "requestedCoordinatesDegrees": [requested.ra.deg, requested.dec.deg],
                "apertureCoordinatesDegrees": [aperture.ra.deg, aperture.dec.deg],
                "targetToApertureDegrees": float(pos.separation(aperture).deg),
            }
            if header["OPT_ELEM"] == "MIRVIS":
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
                    wcs = WCS(sci, fobj=stack)
                x, y = map(float, wcs.world_to_pixel(pos))
                nx, ny = sci["NAXIS1"], sci["NAXIS2"]
                result["directImageWorldToPixelAtCatalogue"] = [x, y]
                result["directImageShapeXY"] = [nx, ny]
                result["directImageContainsCataloguePosition"] = (-.5 <= x < nx - .5 and -.5 <= y < ny - .5)
                if result["directImageContainsCataloguePosition"]:
                    raise ValueError("A direct frame contains the catalogue position")
            if result["targetToApertureDegrees"] < 3.9:
                raise ValueError("SMP79 pointing discrepancy disappeared")
            products.append(result)
    summary = {
        "schema": "BKL046_SMP79_STIS_POINTING_MISMATCH_V1", "censusSha256": CENSUS,
        "cataloguePositionDegrees": [pos.ra.deg, pos.dec.deg], "program": 8271,
        "catalogueCoordinatesInDirectImages": False, "excludesTheseProductsAsSmp79Reference": True,
        "scientificClosure": False, "products": products,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(summary, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

