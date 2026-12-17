"""Check the pointing and recorded configuration of public NOIRLab field spectra."""
import hashlib
import json
from pathlib import Path
import math
import sys
import warnings

from astropy.coordinates import FK5, SkyCoord
from astropy.io import fits
import astropy.units as u

PINS = {
    "c4c_210105_032851_ori.fits.fz": "b77d44e2b9aa6193d568eb531190b8f9a33b5dab1350408f8ad81365a657981b",
    "c4c_210105_033156_ori.fits.fz": "967a2680156bc0c3b970db68b49a16a804e314d2722efbe5a43b1852ec165bf5",
    "c4c_210105_033357_ori.fits.fz": "2f2b06ce15430915dcc3f4f99e27725b21a36f2af81273359984748e0b45d34c",
    "c4c_210105_035600_ori.fits.fz": "c0369e6b1ff6ef070cd941a1b4dac8345ba23b62d61e246aefd7e441f17f1366",
}


def main(root, output):
    target = SkyCoord(77.168554053*u.deg, -68.765457977*u.deg, frame="icrs")
    inputs = {}
    groups = {}
    counts = {}
    for mode in ("spec", "sos_slit", "stare", "imaging", "notte"):
        req = (root / f"{mode}-richiesta.json").read_bytes()
        raw = (root / f"{mode}-risposta.json").read_bytes()
        rows = json.loads(raw)
        assert rows[0]["PARAMETERS"]["json_payload"] == json.loads(req)
        assert len(rows) - 1 < 1000
        counts[mode] = len(rows) - 1
        inputs[mode] = dict(requestSha256=hashlib.sha256(req).hexdigest(),
                            responseSha256=hashlib.sha256(raw).hexdigest())
        groups[mode] = rows[1:]
    by_name = {r["archive_filename"].rsplit("/", 1)[1]: r for mode in ("sos_slit", "notte") for r in groups[mode]}
    files = []
    for name, sha in PINS.items():
        path = root / name
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == sha
        assert hashlib.md5(raw, usedforsecurity=False).hexdigest() == by_name[name]["md5sum"]
        with fits.open(path) as hdus:
            h = hdus[0].header
            center = SkyCoord(h["RA"], h["DEC"], unit=(u.hourangle, u.deg), frame=FK5(equinox="J2000"))
            direction = center.position_angle(target.transform_to(center.frame))
            separation = center.separation(target)
            rot = math.radians(h["GCCROTAT"])
            offset = direction.rad - rot
            cross = separation.arcsec * math.sin(offset)
            along = separation.arcsec * math.cos(offset)
            fields = {
                "file": name, "sha256": sha, "archiveMd5": by_name[name]["md5sum"],
                "utc": h["DATE-OBS"], "object": h["OBJECT"], "exposureSeconds": h["EXPTIME"],
                "instrumentRotatorDeg": h["GCCROTAT"], "positionAngleTo617Deg": direction.deg,
                "separationArcsec": separation.arcsec,
                "alongIfHeaderPointingOnSlitAndRotatorIsSkyPAArcsec": along,
                "crossIfHeaderPointingOnSlitAndRotatorIsSkyPAArcsec": cross,
                "distanceIfCenteredAxisWithBlueOffsetEitherSignArcsec": [abs(cross - 160), abs(cross + 160)],
                "slitWheel": h.get("SLITWHL"), "disperser": h.get("DISPERSR"),
                "wcsLabels": [section.header.get("WCSASTRM") for section in hdus[1:]],
            }
            files.append(fields)
    tri = groups["spec"]
    assert all(r["instrument"] == "triplespec" for r in tri)
    tri_sep = [target.separation(SkyCoord(r["ra_center"]*u.deg, r["dec_center"]*u.deg)).arcmin for r in tri]
    gemini = json.loads((root / "gemini-stato.json").read_bytes())
    assert gemini["httpStatus"] == 403 and not gemini["usableMetadata"]
    result = dict(schema="BKL046_NGC1850_NOIRLAB_INDEPENDENT_SPECTROSCOPY_SEARCH_V1",
                  targetIcrs=[target.ra.deg,target.dec.deg], searchInputs=inputs,
                  counts=counts, closestTripleSpecArcmin=min(tri_sep),
                  geminiObservedStatus=gemini, cosmosFits=files,
                  slitAstrometryCalibrated=False, independentSpectrumQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
