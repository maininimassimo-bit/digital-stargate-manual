"""Match the frozen M20 LVM apertures to public ESO MUSE footprint polygons."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np


source, root, eso = map(Path, sys.argv[1:])
# Load only the already verified support builder and its imports. Do not run
# the published sensitivity study's top-level reporting logic a second time.
source_raw = source.read_bytes()
source_pin = sha256(source_raw).hexdigest()
assert source_pin == "f72d41185b214529c616c72e0c94aba0ae73ea117420e0eca9cf595dd1cfe37c"
module = ast.parse(source_raw)
selected = []
for node in module.body:
    if isinstance(node, ast.Assign) and any(isinstance(target, ast.Tuple) for target in node.targets):
        break
    selected.append(node)
namespace = {"__name__": "pinned_m20_cohort"}
sys.argv[1] = str(root)
exec(compile(ast.Module(body=selected, type_ignores=[]), str(source), "exec"), namespace)
cohort, _ = namespace["support"]()
assert cohort.shape == (53, 7)
directions, scale = namespace["directions"], namespace["SCALE"]
radius = namespace["RADIUS"]

ra0, dec0 = np.deg2rad([270.675, -22.971666666666668])
center = directions(270.675, -22.971666666666668)
east = np.array([-np.sin(ra0), np.cos(ra0), 0])
north = np.array([-np.sin(dec0) * np.cos(ra0), -np.sin(dec0) * np.sin(ra0), np.cos(dec0)])
x, y = cohort[:, :2].T / scale
apertures = np.cos(y[:, None]) * (np.cos(x[:, None]) * center + np.sin(x[:, None]) * east)
apertures += np.sin(y[:, None]) * north
assert np.allclose(np.linalg.norm(apertures, axis=1), 1)
quadrants = np.sign(cohort[:, :2]).astype(int)

raw = eso.read_bytes()
xml = ET.fromstring(raw)
assert [n.attrib.get("value") for n in xml.findall(".//{*}INFO") if n.attrib["name"] == "QUERY_STATUS"] == ["OK"]
fields = [field.attrib["name"].lower() for field in xml.findall(".//{*}FIELD")]
reported = []
full_union = np.zeros(len(apertures), dtype=bool)
possible_union = full_union.copy()
for row in xml.findall(".//{*}TR"):
    item = dict(zip(fields, (child.text for child in row), strict=True))
    frame, equinox, *coordinates = item["s_region"].split()
    assert (frame, equinox) == ("POLYGON", "J2000")
    ra, dec = np.asarray(list(map(float, coordinates))).reshape(-1, 2).T
    polygon = directions(ra, dec).T
    edge = np.cross(polygon, np.roll(polygon, -1, axis=0))
    edge /= np.linalg.norm(edge, axis=1)[:, None]
    edge *= np.sign(edge @ polygon.mean(axis=0))[:, None]
    assert np.min(polygon @ edge.T) > -1e-10
    distance = np.arcsin(np.clip(apertures @ edge.T, -1, 1)).min(axis=1) * scale
    full = distance >= radius
    # This condition is necessary for overlap; it may overcount near corners.
    possible = distance >= -radius
    full_union |= full
    possible_union |= possible
    assert float(item["em_min"]) <= 6.54805e-7 and float(item["em_max"]) >= 6.58345e-7
    reported.append(dict(id=item["obs_publisher_did"].split("?")[-1], mjd=float(item["t_min"]),
                         estimatedKilobytes=int(item["access_estsize"]), fullApertures=int(full.sum()),
                         possibleApertures=int(possible.sum())))
assert len(reported) == len({row["id"] for row in reported}) == 15
report = dict(cohortApertures=len(apertures), apertureRadiusArcsec=radius, candidates=reported,
              fullApertures=int(full_union.sum()), possibleApertures=int(possible_union.sum()),
              byQuadrant=[dict(quadrant=[a,b], complete=int((full_union & (quadrants == [a,b]).all(axis=1)).sum()),
                               possible=int((possible_union & (quadrants == [a,b]).all(axis=1)).sum()))
                          for a in (-1,1) for b in (-1,1)],
              xmlSha256=sha256(raw).hexdigest(), cohortSourceSha256=source_pin,
              scienceCubesDownloaded=False, pixelCoverageMeasured=False, scientificClosure=False)
print(json.dumps(report, sort_keys=True))

