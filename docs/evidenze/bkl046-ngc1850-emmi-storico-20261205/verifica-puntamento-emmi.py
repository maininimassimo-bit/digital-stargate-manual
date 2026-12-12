import argparse
from collections import Counter
import csv
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import sys

parser = argparse.ArgumentParser()
for name in ("directory", "runtime", "output"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
sys.path.insert(0, str(args.runtime))
from astropy.coordinates import EarthLocation, SkyCoord, TETE
from astropy.time import Time
from astropy.utils import iers
from astropy import units as u

iers.conf.auto_download = False
source = SkyCoord(77.168550912, -68.765462806, unit="deg", frame="fk5")
site = EarthLocation.from_geodetic(-70.7345*u.deg, -29.2584*u.deg, 2440*u.m)
pattern = re.compile(r"^([A-Z][A-Z0-9 _-]*)\s*=\s*(?:'([^'\r\n]*)'|([^/\r\n]+))", re.M)
with (args.directory / "EMMI-spettri-candidati.csv").open(newline="", encoding="utf-8-sig") as file:
    rows = list(csv.DictReader(file))
assert len(rows) == len({row["dp_id"] for row in rows}) == 42
outcome = []
for row in rows:
    archive_id = row["dp_id"]
    path = args.directory / "emmi-headers" / (archive_id.replace(":", "-") + ".html")
    raw = path.read_bytes()
    text = unescape(raw.decode("utf-8"))
    h = {key.strip(): (string or value).strip() for key, string, value in pattern.findall(text)}
    assert h["ARCFILE"].split(".fits")[0] == archive_id and h["INSTRUME"] == "EMMI"
    ra, dec = float(h["RA"]), float(h["DEC"])
    assert ra == float(row["ra"]) and dec == float(row["dec"])
    epoch = Time(float(h["MJD-OBS"]), format="mjd", scale="utc")
    apparent = TETE(obstime=epoch, location=site)
    center = SkyCoord(ra, dec, unit="deg", frame=apparent)
    target = source.transform_to(apparent)
    east, north = center.spherical_offsets_to(target)
    raw_center_as_fk5 = SkyCoord(ra, dec, unit="deg", frame="fk5")
    alt_east, alt_north = raw_center_as_fk5.spherical_offsets_to(source)
    mode = h["HIERARCH ESO INS MODE"]
    width = None
    if mode == "DIMD" and "HIERARCH ESO INS SLIT-1 DIMX" in h:
        width = 3600*float(h["HIERARCH ESO INS SLIT-1 DIMX"])
    slit = h.get("HIERARCH ESO INS OPTI-3 NAME")
    if mode == "RILD" and slit and slit.endswith('"'):
        width = float(slit[:-1])
    outcome.append({"archiveId": archive_id, "archiveObject": row["object"], "headerSha256": sha256(raw).hexdigest(),
                    "mode": mode, "adapterAngleKeywordValue": h.get("HIERARCH ESO ADA POSANG", h.get("HIERARCH ESO ADA ROT")),
                    "slitWidthArcsec": width, "grismId": h.get("HIERARCH ESO INS OPTI-9 ID"),
                    "redGratingId": h.get("HIERARCH ESO INS GRAT-1 ID"),
                    "pointingIfApparent": {"separationArcsec": center.separation(target).arcsec,
                                           "eastArcsec": east.arcsec, "northArcsec": north.arcsec},
                    "pointingIfFk5": {"separationArcsec": raw_center_as_fk5.separation(source).arcsec,
                                      "eastArcsec": alt_east.arcsec, "northArcsec": alt_north.arcsec}})
report = {"schema": "BKL046_NGC1850_EMMI_POINTING_SENSITIVITY_V1", "referenceId": "4661271076597871488",
          "referenceFK5Degrees": [77.168550912, -68.765462806],
          "modeCounts": dict(Counter(row["mode"] for row in outcome)),
          "rawPointingFrameLabel": "telescope apparent position at start",
          "properMotionApplied": False, "atmosphericRefractionApplied": False,
          "actualSlitAstrometryVerified": False, "spectraExtracted": 0, "observations": outcome}
with args.output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=out)