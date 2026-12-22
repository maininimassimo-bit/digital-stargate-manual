from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from math import cos, floor, hypot, radians
from pathlib import Path
import sys

EXTENDED_SHA = "f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8"
LEGACY_SHA = "607fd6fda178c9ff7ded33fac9d0d8a23079d6ea43f064964971dd9e19952c53"
HALF_SIDE = (5, 10, 14)
ISOLATION = 12.
RA, DEC = 269.86, -24.78


def qualified(row):
    if not all(row[key] for key in ("rMeanPSFMag", "rMeanPSFMagErr", "rMeanKronMag", "nr")):
        return False
    r = float(row["rMeanPSFMag"])
    return 15 <= r <= 19.5 and 0 <= float(row["rMeanPSFMagErr"]) <= .03 and int(row["nr"]) >= 4 and abs(
        r - float(row["rMeanKronMag"])) <= .12


def retrieve(path, expected):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected digest for {path}")
    rows = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
    if len({r["objID"] for r in rows}) != len(rows) or not 1 <= len(rows) < 100000:
        raise ValueError("Duplicated catalog source or page limit reached")
    return rows


def survey(rows, radius_degrees):
    points = [((float(r["raMean"]) - RA) * cos(radians(DEC)) * 3600,
               (float(r["decMean"]) - DEC) * 3600) for r in rows]
    grid = defaultdict(list)
    for index, (x, y) in enumerate(points):
        grid[floor(x / ISOLATION), floor(y / ISOLATION)].append(index)
    stars = []
    for index, row in enumerate(rows):
        if not qualified(row):
            continue
        x, y = points[index]
        # Sufficient margin for the tangent-plane approximation over this cone.
        if hypot(x, y) + ISOLATION + 12 > radius_degrees * 3600:
            continue
        i, j = floor(x / ISOLATION), floor(y / ISOLATION)
        if any(other != index and hypot(points[other][0] - x, points[other][1] - y) < ISOLATION
               for u in (-1, 0, 1) for v in (-1, 0, 1) for other in grid[i + u, j + v]):
            continue
        stars.append(dict(id=row["objID"], ra=float(row["raMean"]), dec=float(row["decMean"]),
                          dxArcsec=x, dyArcsec=y, ps1r=float(row["rMeanPSFMag"])))
    return dict(catalogRows=len(rows), sourceQualityCount=sum(map(qualified, rows)), isolatedStars=stars,
                completeSquareCounts={str(side): sum(max(abs(s["dxArcsec"]), abs(s["dyArcsec"])) <= side * 60
                                                       for s in stars)
                                      for side in HALF_SIDE
                                      if hypot(side * 60, side * 60) + ISOLATION + 12 <= radius_degrees * 3600},
                completeCircleCounts={str(arcmin): sum(hypot(s["dxArcsec"], s["dyArcsec"]) <= arcmin * 60
                                                       for s in stars)
                                      for arcmin in (5, 10, 14, 18, 21)
                                      if arcmin * 60 + ISOLATION + 12 <= radius_degrees * 3600})


def main(current, legacy):
    return dict(schema="BKL046_M20_EXPANDED_PSF_STAR_CENSUS_V1",
                broad=survey(retrieve(current, EXTENDED_SHA), .36),
                legacy=survey(retrieve(legacy, LEGACY_SHA), .185),
                catalogPins={"broad": EXTENDED_SHA, "legacy": LEGACY_SHA},
                pixelSupportVerified=False, nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), indent=2, sort_keys=True, allow_nan=False))