"""Freeze independent IGAPS frame pairs using the survey index alone."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, sys.argv.pop(1))
from astropy.coordinates import SkyCoord
from astropy.io import fits
import numpy as np

INDEX = "dd3dbb16d8950b2d9ef445870e05e5d2823c27e456b489a3c04aeb050a514342"
SOURCE = "5d2ab10382bcb767137824f4cca33c0f5c0e454ccb9ea9d9aae7571827e6df7f"
STRATA = ((2003, 110), (2003, 116), (2003, 156), (2003, 184))
EXCLUDED = {"0834","0842","0857","0872","7299","7585","2127","3079"}
FIELD = re.compile(r"^([0-9]{4})(o?)_([a-z]{3})([0-9]{4})$")


def saved(path, data):
    raw = (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw
    return sha256(raw).hexdigest()


def main(index, out):
    if sha256(index.read_bytes()).hexdigest() != INDEX:
        raise ValueError("Unexpected IGAPS index")
    with fits.open(index, memmap=False) as hdus:
        table = hdus[1].data
        valid = np.equal(table["band"], "r_i") & table["uni_cal"]
        valid &= np.isin(table["qcgrade"], ["A", "A+", "A++", "B"])
        valid &= (table["seeing"] <= 2.0) & (table["exptime"] >= 8) & (table["exptime"] <= 12)
        valid &= np.char.str_len(table["confmap"]) > 3
        rows = table[valid].copy()
    groups = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        match = FIELD.fullmatch(row["fieldid"].strip())
        if match is None:
            continue
        family, offset, month, year = match.groups()
        if family in EXCLUDED or int(year) not in {stratum[0] for stratum in STRATA}:
            continue
        night = row["utstart"][:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", night):
            continue
        key = (int(year), family, month, night)
        groups[key][bool(offset)].setdefault(int(row["run"]), {})[int(row["ccd"])] = row
    candidates = []
    for (year, family, month, night), members in groups.items():
        if not {False, True} <= members.keys():
            continue
        for a, left in members[False].items():
            for b, right in members[True].items():
                if set(left) != {1,2,3,4} or set(right) != {1,2,3,4} or a == b:
                    continue
                pair = list(left.values()) + list(right.values())
                sky = SkyCoord([float(row["ra"]) for row in pair],
                               [float(row["dec"]) for row in pair], unit="deg").galactic
                longitude = float(np.mean(sky.l.deg))
                latitude = float(np.mean(sky.b.deg))
                if abs(latitude) <= 4 and abs(longitude-136.7) >= 5:
                    candidates.append((year, family, month, night, a, b, longitude, latitude, pair))
    fields = []
    for year, target in STRATA:
        choices = [c for c in candidates if c[0] == year and abs(c[6]-target) <= 3]
        if not choices:
            fields.append({"year":year,"longitudeTarget":target,"metadataMatches":0,
                           "status":"NO_FULL_PAIR"})
            continue
        found = min(choices, key=lambda c: (abs(c[6]-target), *c[1:6]))
        y, family, month, night, a, b, lon, lat, pair = found
        files = []
        for row in sorted(pair,key=lambda r: (int(r["run"]),int(r["ccd"]))):
            files.append(dict(run=int(row["run"]),ccd=int(row["ccd"]),field=row["fieldid"].strip(),
                              utc=row["utstart"].strip(),grade=row["qcgrade"].strip(),
                              url=row["url"].strip(), confmap=row["confmap"].strip(),
                              bbox=[float(row[k]) for k in ("ra_min","ra_max","dec_min","dec_max")]))
        fields.append(dict(year=y,longitudeTarget=target,metadataMatches=len(choices),
                           family=family,month=month,night=night,runs=[a,b],
                           galacticCenter=[lon,lat],files=files,status="FROZEN"))
    fixed = {"schema":"BKL046_IGAPS_PROSPECTIVE_FIELD_FRAME_V1","axis":"NOISE_FLUX/3",
             "indexSha256":INDEX,"retrospectiveSourceSha256":SOURCE,
             "selection":"r_i, complete 4-CCD pointed/offset pair, same night, calibration and QC grade A/A+/A++/B, seeing <=2 arcsec, exposure 8–12 s, confidence map named. Nearest predefined longitude within 3 degrees with |b| <=4; stable metadata tie-break.",
             "excludedFieldFamilies":sorted(EXCLUDED),"excludedLongitudeRange":[131.7,141.7],
             "fields":fields,"pixelArraysRead":0,"nativeAdmissionRequested":False}
    print(saved(out/"coorte-finale-2003.json",fixed))
    print([(item["year"],item["longitudeTarget"],item.get("family"),item.get("runs"),
            item["metadataMatches"]) for item in fields])


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
