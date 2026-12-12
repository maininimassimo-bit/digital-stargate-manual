"""Classify HST visible spectra near NGC 1850 source 617 and verify calibration raw headers."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

from astropy.coordinates import SkyCoord
from astropy.io import fits
import astropy.units as u

FITS_HOST = "https://stpubdata.s3.amazonaws.com/hst/public"
TARGET = SkyCoord(77.168554053*u.deg, -68.765457977*u.deg)
VISIBLE = {"G430M", "G750M", "G750L", "G400H", "G570H", "PRISM", "G280"}


def raw_calibration(row, folder):
    name = row["Dataset"].lower()
    assert re.fullmatch(r"[a-z0-9]{9}", name)
    filename = f"{name}_raw.fits"
    url = f"{FITS_HOST}/{name[:4]}/{name}/{filename}"
    path = folder / filename
    if not path.exists():
        with urlopen(Request(url, headers={"User-Agent": "DigitalStarGate HST archive verification"}), timeout=30) as r:
            raw = r.read(12_000_001)
        assert len(raw) <= 12_000_000 and raw.startswith(b"SIMPLE  =")
        with path.open("xb") as f:
            f.write(raw)
    raw = path.read_bytes()
    with fits.open(path) as hdus:
        h = hdus[0].header
        assert h["ROOTNAME"].strip().upper() == row["Dataset"]
        assert str(h["PROPOSID"]) == row["Proposal ID"]
        assert h["OPT_ELEM"] == row["Filters/Gratings"]
        assert h["TARGNAME"] == "NONE" and h["SCLAMP"] == "TUNGSTEN"
        assert h["RA_TARG"] == h["DEC_TARG"] == 0
        return dict(dataset=row["Dataset"], filename=filename, url=url, sha256=sha256(raw).hexdigest(),
                    instrument=h["INSTRUME"], lamp=h["SCLAMP"], proposal=h["PROPOSID"],
                    opticalElement=h["OPT_ELEM"], gratingCentralAngstrom=h["CENWAVE"])


def offset(row):
    pos = SkyCoord(row["RA (J2000)"], row["Dec (J2000)"], unit=(u.hourangle, u.deg))
    return float(pos.separation(TARGET).arcsec)


def main(root, output):
    csv_file = root / "hst-classic.csv"
    with csv_file.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        assert next(reader)["Dataset"] == "string"
        rows = list(reader)
    assert 400 < len(rows) < 5000
    assert len({r["Dataset"] for r in rows}) == len(rows)
    visible = sorted((r for r in rows if r["Filters/Gratings"] in VISIBLE),
                     key=lambda r: (offset(r), r["Dataset"]))
    near = [r for r in visible if offset(r) < 120]
    candidates = [r for r in visible if r["Target Name"] == "NONE"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        calibrations = list(pool.map(lambda row: raw_calibration(row, root), candidates))
    assert {r["proposal"] for r in calibrations} == {10022, 10026, 11849}
    assert [r["Dataset"] for r in near if r not in candidates] == ["IBCH01VHQ"]
    others = [r for r in visible if r not in near and r not in candidates]
    result = dict(schema="BKL046_NGC1850_HST_OPTICAL_SPECTRA_CENSUS_V1",
                  queryUrl=(root / "hst-classic-url.txt").read_text(),
                  queryResponseSha256=sha256(csv_file.read_bytes()).hexdigest(),
                  rows=len(rows), visibleCandidateRows=len(visible),
                  visibleRowsWithin120Arcsec=len(near), tungstenInternalCalibrations=calibrations,
                  onFieldSlitlessDataset="IBCH01VHQ",
                  otherVisiblePointings=[
                      dict(dataset=r["Dataset"], target=r["Target Name"], instrument=r["Instrument"].strip(),
                           aperture=r["Apertures"], grating=r["Filters/Gratings"], separationArcsec=offset(r))
                      for r in others
                  ], independentOpticalSpectrumQualified=False)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
