import csv
from collections import Counter
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy import units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_body
from astropy.time import Time
from astropy.utils import iers

base = Path(__file__).parent
raw = (base / "metadati-multiennali.csv").read_bytes()
pin = "38c801da5515df37416c8fac1cbcbe8a7512116c15170a84d9f4753c090a574b"
if sha256(raw).hexdigest() != pin:
    raise ValueError("Unexpected metadata")
rows = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
assert len(rows) == 160
rows = [row for row in rows if (row["field"], row["ccdid"], row["qid"]) == ("282", "11", "2")]
assert len(rows) == len({row["filefracday"] for row in rows}) == 157
iers.conf.auto_download = False
site = EarthLocation.from_geodetic(-116.863*u.deg, 33.356*u.deg, 1706*u.m)
jd = np.array([float(row["obsjd"]) for row in rows])
seconds = np.array([float(row["exptime"]) for row in rows])
time = Time(jd, format="jd", scale="utc") + seconds * .5 * u.s
frame = AltAz(obstime=time, location=site, pressure=0*u.hPa)
target = SkyCoord(270.675*u.deg, -22.9716666667*u.deg).transform_to(frame)
moon = get_body("moon", time, site, ephemeris="builtin").transform_to(frame)
sun = get_body("sun", time, site, ephemeris="builtin").transform_to(frame)
bright, dark = [], []
for k, row in enumerate(rows):
    assert (row["field"], row["ccdid"], row["qid"], row["filtercode"]) == ("282", "11", "2", "zr")
    if seconds[k] != 30 or int(row["infobits"]) != 0 or sun[k].alt.deg >= -18:
        continue
    ref = row["filefracday"]
    data = dict(ref=ref, night=ref[:8], jd=float(jd[k]), air=float(row["airmass"]),
                seeing=float(row["seeing"]), moon=float(moon[k].alt.deg),
                sun=float(sun[k].alt.deg), separation=float(moon[k].separation(target[k]).deg),
                illumination=abs(float(row["moonillf"])), archiveMOONESB=float(row["moonesb"]))
    if not (1 <= data["air"] < 4 and 0 < data["seeing"] < 5):
        continue
    if data["moon"] >= 10 and data["illumination"] >= .45 and 30 <= data["separation"] <= 120:
        bright.append(data)
    if data["moon"] <= -10:
        dark.append(data)

def match(group_a, group_b, max_air, max_seeing, max_days, used, control=False):
    edges = []
    for a in group_a:
        for b in group_b:
            gaps = (abs(a["air"]-b["air"]), abs(a["seeing"]-b["seeing"]), abs(a["jd"]-b["jd"]))
            if a["night"][:4] == b["night"][:4] and a["night"] != b["night"] and (not control or a["night"] < b["night"]) and all(gap <= cap for gap, cap in zip(gaps, (max_air,max_seeing,max_days))):
                cost = sum(gap/cap for gap, cap in zip(gaps, (max_air,max_seeing,max_days)))
                edges.append((cost, a["ref"], b["ref"], a, b, gaps))
    selected = []
    for _, _, _, a, b, gaps in sorted(edges):
        if a["night"] in used or b["night"] in used:
            continue
        selected.append(dict(bright=a, dark=b, gaps=list(gaps)))
        used.update((a["night"],b["night"]))
    return selected

used = set()
strict = match(bright,dark,.10,.35,26,used)
controls = match(dark,dark,.10,.35,26,used,control=True)
years = [str(year) for year in range(2020,2026)]
pins = dict(metadataSha256=pin, site=[-116.863,33.356,1706], midpoint=True, sunMaxDeg=-18,
            lunarBright=[10,.45,30,120], lunarDarkMaxDeg=-10, exposureSeconds=30, qualityRequired=0,
            strictCaps=[.10,.35,26], greedyNormalizedDistance=True, uniqueUtcDateAcrossPairs=True,
            sameCalendarYearWithinPair=True, metadataRows=len(rows), queryRows=160,
            targetIcrsDegrees=[270.675,-22.9716666667], detector=[282,11,2],
            eligibleNightsByYear={year:[len({r["night"] for r in group if r["night"].startswith(year)})
                                         for group in (bright,dark)] for year in years})
report = dict(schema="BKL046_ZTF_M20_CLEAN_PROSPECTIVE_2020_2025_V1", pins=pins,
              lunar=strict, controls=[dict(earlier=r["bright"],later=r["dark"],gaps=r["gaps"])
                                      for r in controls])
print(json.dumps(report,indent=2,sort_keys=True))