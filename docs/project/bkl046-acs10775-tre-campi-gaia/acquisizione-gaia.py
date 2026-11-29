"""Retrieve Gaia DR3 candidates covering both visits in each public ACS field."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

base = Path(__file__).resolve().parent
geometry = runpy.run_path(str(base / "verifica-geometria-flt.py"))
np = geometry["np"]
from astropy.io import votable

tap = "https://gaia.ari.uni-heidelberg.de/tap/sync"
minimum_padding_deg = 0.008
row_limit = 50000


def prepare(target, roots, inventory):
    corners = []
    for root in roots:
        for wcs, width, height in geometry["geometry"](
                root, inventory["files"][f"{root}_flt.fits"]).values():
            x = np.linspace(0, width-1, 33)
            y = np.linspace(0, height-1, 33)
            edge = np.vstack([np.column_stack((x, np.full_like(x, v))) for v in (0, height-1)] +
                             [np.column_stack((np.full_like(y, v), y)) for v in (0, width-1)])
            corners.extend(wcs.all_pix2world(edge, 0))
    ra, dec = np.deg2rad(np.asarray(corners).T)
    vectors = np.column_stack((np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)))
    center = vectors.mean(axis=0)
    center /= np.linalg.norm(center)
    circle_ra = float(np.rad2deg(np.arctan2(center[1], center[0])) % 360)
    circle_dec = float(np.rad2deg(np.arcsin(center[2])))
    edge_deg = float(np.rad2deg(np.arccos(np.clip(vectors@center, -1, 1))).max())
    radius = np.ceil((edge_deg+minimum_padding_deg)*1e8)/1e8
    query = (f"SELECT TOP {row_limit+1} source_id,ref_epoch,ra,dec,pmra,pmdec,phot_g_mean_mag,ruwe\n"
             "FROM gaiadr3.gaia_source\n"
             "WHERE 1=CONTAINS(POINT('ICRS',ra,dec),"
             f"CIRCLE('ICRS',{circle_ra:.10f},{circle_dec:.10f},{radius:.8f}))\n"
             "AND pmra IS NOT NULL AND pmdec IS NOT NULL AND phot_g_mean_mag<=20\n"
             "ORDER BY source_id\n")
    return (target, query, dict(roots=roots, centerDeg=[circle_ra, circle_dec],
                              radiusDeg=float(radius), sampledPerimeterPoints=len(corners)))


def fetch(task):
    target, query, details = task
    req = Request(tap, data=urlencode(dict(REQUEST="doQuery", LANG="ADQL",
                                          FORMAT="votable/td", QUERY=query)).encode())
    with urlopen(req, timeout=15) as result:
        if result.geturl() != tap:
            raise ValueError(f"Unexpected TAP redirect for {target}")
        data = result.read(24 * 1024 * 1024 + 1)
    if not data or len(data) > 24 * 1024 * 1024:
        raise ValueError(f"Catalogue size outside bound: {target}")
    statuses = [tag.attrib.get("value") for tag in ET.fromstring(data).iter()
                if tag.attrib.get("name") == "QUERY_STATUS" and tag.tag.endswith("INFO")]
    rows = votable.parse_single_table(BytesIO(data)).to_table()
    ids = rows["source_id"]
    if statuses != ["OK"] or not 0 < len(ids) <= row_limit or len(set(ids)) != len(ids):
        raise ValueError(f"Incomplete Gaia selection: {target}")
    if not np.all(np.asarray(ids)[1:] > np.asarray(ids)[:-1]):
        raise ValueError(f"Unstable source order: {target}")
    return target, query.encode(), data, dict(details, returned=len(ids), sha256=sha256(data).hexdigest(),
                                              adqlSha256=sha256(query.encode()).hexdigest())


def main():
    inventory = json.loads((base / "manifest-acquisizione.json").read_bytes())
    fields = {}
    for root, row in inventory["exposures"].items():
        fields.setdefault(row["target"], []).append(root)
    tasks = [prepare(target, roots, inventory) for target, roots in sorted(fields.items())]
    with ThreadPoolExecutor(max_workers=3) as pool:
        outputs = list(pool.map(fetch, tasks))
    directory = base / "gaia"
    directory.mkdir()
    manifest = {}
    for target, query, result, details in outputs:
        for ext, data in (("adql", query), ("xml", result)):
            with (directory / f"{target}.{ext}").open("xb") as stream:
                stream.write(data)
        manifest[target] = details
    report = dict(endpoint=tap, fields=manifest, astrometricMatchesMeasured=False,
                  photometryQualified=False)
    with (directory / "manifest-gaia.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(json.dumps({target: info["returned"] for target, info in manifest.items()}))


if __name__ == "__main__":
    main()
