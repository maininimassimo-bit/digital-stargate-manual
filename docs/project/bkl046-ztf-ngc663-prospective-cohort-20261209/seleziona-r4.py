"""Freeze target pairs on the intersection of the selected full detector footprints."""
import csv
from hashlib import sha256
from io import StringIO
import json
from math import cos, radians, sin
from pathlib import Path
import sys

ROOT = Path(__file__).parent
PLAN = "210c7336e9d1fc0092184617b03a4edbfb72fc20ce465c09d943b64b7b95bae2"
METADATA = "bfd0803e1ff30ffe9ef06b169e700d3b3cea8e8bfd2f1d0b08730cee9040242a"


def read(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path}")
    return raw


def xyz(ra, dec):
    a, d = radians(ra), radians(dec)
    return (cos(d)*cos(a), cos(d)*sin(a), sin(d))


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def edges(row):
    corners = [xyz(float(row[f"ra{i}"]), float(row[f"dec{i}"])) for i in range(1,5)]
    normals = [cross(a,b) for a,b in zip(corners, corners[1:]+corners[:1])]
    center = tuple(sum(axis) for axis in zip(*corners))
    orient = [dot(edge, center) for edge in normals]
    if min(map(abs, orient)) < 1e-14 or min(orient)*max(orient) <= 0:
        raise ValueError("Non-convex or unordered archive footprint")
    return [edge if sign>0 else tuple(-x for x in edge) for edge, sign in zip(normals,orient)]


def covered(positions, all_edges, guard):
    ra, dec = [sum(x)/2 for x in zip(*positions)]
    half = guard / 7200
    points = [xyz(ra + sx*half/cos(radians(dec)),dec + sy*half) for sx in (-1,1) for sy in (-1,1)]
    return all(dot(edge, point) > 0 for edge in all_edges for point in points)


def main(wide, r2):
    plan = json.loads(read(ROOT / "protocollo-r4.json", PLAN))
    base = json.loads(read(wide / "coorte.json", "ab3b3339033e717eab3a106ed11412aaace813361393e30251e25f1e3064dc4c"))
    context = dict(__name__="frozen_selection", __file__=str(r2 / "acquisisci-riscontro.py"))
    driver = r2 / "acquisisci-riscontro.py"
    exec(compile(read(driver, "d9cc4956894282afcce028246c3dc71492f8a5fe8b816c5b1864437182294dff").decode(), str(driver), "exec"), context)
    data = read(r2 / "centro-filtro.csv", METADATA)
    selected = context["select_visits"](list(csv.DictReader(StringIO(data.decode()))))
    if not selected:
        raise ValueError("No four-visit cohort")
    normals = [edge for row in selected["visits"] for edge in edges(row)]
    kept, excluded = [], []
    for row in base["candidates"]:
        (kept if covered(row["positions"],normals,plan["geometry"]["guardFullWidthArcsec"]) else excluded).append(row)
    cfg = plan["pairSelection"]
    bands = [sum(a <= x["separation"] < b or b == 6 and x["separation"] == b for x in kept)
             for a, b in cfg["strata"]]
    result = dict(schema="BKL046_ZTF_NGC663_R4_COHORT_V1", planSha256=PLAN, archiveMetadataSha256=METADATA,
                  catalogParentSha256="ab3b3339033e717eab3a106ed11412aaace813361393e30251e25f1e3064dc4c", selected=selected, catalogCandidateCounts=bands, candidates=kept,
                  geometryExcluded=[r["faint"] for r in excluded],
                  coverageFloorMet=len(kept)>=cfg["minimumTotal"] and min(bands)>=cfg["minimumPerBand"],
                  fitsRead=0, nativeExecutions=0)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main(*(Path(x) for x in sys.argv[1:]))
