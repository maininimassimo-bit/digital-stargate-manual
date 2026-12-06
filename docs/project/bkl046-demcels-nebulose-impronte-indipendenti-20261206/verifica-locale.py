"""Search actual footprints for red narrowband or spectral references to DeMCELS PNe."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
import math
import re
from pathlib import Path
import sys
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

CENSUS = "35667e77aa68fc200b9d67d7e5bf875bf70385c39f1d48d0b9a8d6bfc70a44a2"
MAST = "https://mast.stsci.edu/vo-tap/api/v0.1/caom/sync"
ESO = "https://archive.eso.org/tap_obs/sync"
INVOKE = "https://mast.stsci.edu/api/v0/invoke"
OLD = {"LMC-SMP-18", "LMC-SMP-19", "LMC-SMP-30"}
FILTERS = {"F656N", "F657N", "F658N", "F659N", "FR656N", "FR647M", "FR680N"}
COMMON = "obs_publisher_did,obs_id,target_name,instrument_name,s_region,s_resolution,t_exptime,em_min,em_max"


def request(url, data=None):
    for attempt in range(3):
        try:
            with urlopen(Request(url, data), timeout=30) as reply:
                if urlsplit(reply.geturl()).hostname != urlsplit(url).hostname:
                    raise ValueError("Unexpected archive redirect")
                payload = reply.read(8 * 2**20 + 1)
            if not 0 < len(payload) <= 8 * 2**20:
                raise ValueError("Unexpected archive response size")
            return payload
        except OSError:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)


def capture(path, url, mode, body=None):
    if mode == "acquire" and not path.exists():
        data = request(url, body)
        with path.open("xb") as file:
            file.write(data)
    return path.read_bytes()


def degrees(value, ra):
    first, second, third = map(float, value.lstrip("+-").split(":"))
    return (first + second / 60 + third / 3600) * (15 if ra else -1 if value.startswith("-") else 1)


def contains(region, ra, dec):
    if not region or re.search(r"\b(?:NOT|INTERSECTION|POSITION|BOX)\b", region, re.I):
        return None
    parts = re.split(r"\b(POLYGON|CIRCLE)\b", region, flags=re.I)
    if len(parts) < 3 or re.sub(r"\b(?:UNION|ICRS)\b|[\s()]", "", parts[0], flags=re.I):
        return None
    scale = math.pi / 180
    center_ra, center_dec = ra * scale, dec * scale
    sin_c, cos_c = math.sin(center_dec), math.cos(center_dec)
    recognized = []
    for shape, payload in zip(parts[1::2], parts[2::2]):
        cleaned = re.sub(r"\bICRS\b|[(),]", " ", payload, flags=re.I).split()
        try:
            values = list(map(float, cleaned))
        except ValueError:
            return None
        if not all(map(math.isfinite, values)):
            return None
        if shape.upper() == "CIRCLE":
            if len(values) != 3:
                return None
            delta, lat = values[0] * scale - center_ra, values[1] * scale
            dot = sin_c * math.sin(lat) + cos_c * math.cos(lat) * math.cos(delta)
            recognized.append(dot >= math.cos(values[2] * scale) - 1e-14)
            continue
        if len(values) < 6 or len(values) % 2:
            return None
        projected = []
        for x, y in zip(values[::2], values[1::2]):
            delta, lat = x * scale - center_ra, y * scale
            slat, clat = math.sin(lat), math.cos(lat)
            dot = sin_c * slat + cos_c * clat * math.cos(delta)
            if dot <= 0:
                return None
            projected.append((clat * math.sin(delta) / dot,
                              (cos_c * slat - sin_c * clat * math.cos(delta)) / dot))
        inside = False
        for (x1, y1), (x2, y2) in zip(projected, projected[1:] + projected[:1]):
            length = math.hypot(x2 - x1, y2 - y1)
            if (length > 0 and abs(x1 * y2 - x2 * y1) / length <= 1e-12
                    and min(x1, x2) - 1e-12 <= 0 <= max(x1, x2) + 1e-12
                    and min(y1, y2) - 1e-12 <= 0 <= max(y1, y2) + 1e-12):
                inside = True
                break
            if (y1 > 0) != (y2 > 0):
                intersection = x1 - y1 * (x2 - x1) / (y2 - y1)
                if intersection >= -1e-12:
                    inside = not inside
        recognized.append(inside)
    return any(recognized)

def search(target, source, directory, mode):
    name = target["target"]
    ra, dec = [degrees(value, index == 0) for index, value in enumerate(target["positionJ2000"])]
    footprint = f"CONTAINS(POINT('ICRS',{ra:.10f},{dec:.10f}),s_region)=1"
    if source == "MAST":
        condition = ("obs_collection='HST' AND dataproduct_type='image'"
                     f" AND s_ra BETWEEN {ra-.7:.9f} AND {ra+.7:.9f}"
                     f" AND s_dec BETWEEN {dec-.3:.9f} AND {dec+.3:.9f}")
    else:
        condition = f"dataproduct_type='cube' AND em_min<6.56e-7 AND em_max>6.59e-7 AND {footprint}"
    adql = f"SELECT TOP 6000 {COMMON} FROM ivoa.ObsCore WHERE {condition} ORDER BY obs_publisher_did,obs_id"
    url = (MAST if source == "MAST" else ESO) + "?" + urlencode({
        "REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "MAXREC": 6000, "QUERY": adql,
    })
    path = directory / f"{name}-{source}.csv"
    raw = capture(path, url, mode)
    parsed = csv.DictReader(raw.decode("utf-8-sig").splitlines())
    rows = list(parsed)
    limit = 6000
    if len(rows) >= limit and source == "MAST":
        limit = 18000
        url = url.replace("MAXREC=6000", "MAXREC=18000").replace("TOP+6000", "TOP+18000")
        raw = capture(directory / f"{name}-{source}-wide.csv", url, mode)
        parsed = csv.DictReader(raw.decode("utf-8-sig").splitlines())
        rows = list(parsed)
    if {key.casefold() for key in (parsed.fieldnames or [])} != set(COMMON.split(",")) or len(rows) >= limit:
        raise ValueError(f"{name} {source}: archive response absent, malformed or truncated")
    unknown = []
    examined = len(rows)
    if source == "MAST":
        tagged = [(row, contains(row["s_region"], ra, dec)) for row in rows]
        unknown = [row for row, where in tagged if where is None]
        rows = [row for row, where in tagged if where]
    return name, source, url, sha256(raw).hexdigest(), rows, examined, unknown


def narrow(row):
    if not (row["em_min"] and row["em_max"]):
        return False
    low, high = float(row["em_min"]), float(row["em_max"])
    return low < 6.59e-7 and high > 6.545e-7 and high - low <= 2e-8


def missing_labels(rows, directory, mode):
    missing = sorted({row["obs_id"] for _, kind, _, _, records, _, _ in rows if kind == "MAST"
                      for row in records if row["obs_id"] and not (row["em_min"] and row["em_max"])})
    if not missing:
        return {}, None
    criteria = dict(service="Mast.Caom.Filtered", format="json", pagesize=1000, page=1, params=dict(
        columns="obs_id,obs_collection,filters,instrument_name,proposal_id",
        filters=[dict(paramName="obs_collection", values=["HST"]), dict(paramName="obs_id", values=missing)],
    ))
    path = directory / "MAST-filters-missing-response.json"
    raw = capture(path, INVOKE, mode, urlencode({"request": json.dumps(criteria)}).encode())
    result = json.loads(raw)
    if result["status"] != "COMPLETE" or result["paging"]["rowsFiltered"] != len(result["data"]):
        raise ValueError("Incomplete MAST filter lookup")
    mapping = {}
    for row in result["data"]:
        mapping.setdefault(row["obs_id"], set()).add(row["filters"])
    return mapping, {"query": criteria, "responseSha256": sha256(raw).hexdigest(),
                     "requestedObservations": len(missing), "resolvedObservations": len(mapping)}


def main(census, directory, output, mode):
    if mode not in ("acquire", "replay"):
        raise ValueError("Expected acquire or replay")
    raw = census.read_bytes()
    if sha256(raw).hexdigest() != CENSUS:
        raise ValueError("Different HST–DeMCELS crossmatch")
    prior = json.loads(raw)
    eligible = set(prior["targetsWithSameTilePair"]) - {"LMC-SMP-27"}
    targets = [row for row in prior["rows"] if row["target"] in eligible]
    assert len(targets) == 12 and len(eligible - OLD) == 9
    jobs = [(target, kind, directory, mode) for target in targets for kind in ("MAST", "ESO")]
    with ThreadPoolExecutor(max_workers=4 if mode == "acquire" else 1) as pool:
        rows = list(pool.map(lambda job: search(*job), jobs))
    labels, label_receipt = missing_labels(rows, directory, mode)
    results = []
    for name, kind, query, digest, entries, examined, unknown in rows:
        classified, unidentified = [], set()
        for row in entries:
            bands = sorted(label for label in labels.get(row["obs_id"], ()) if label)
            resolved_narrow = any(token.strip() in FILTERS for b in bands for token in b.replace("+", ";").split(";"))
            if kind == "ESO" or narrow(row) or resolved_narrow:
                classified.append(dict(metadata=row, filterLabels=bands))
            if kind == "MAST" and not bands and not (row["em_min"] and row["em_max"]):
                unidentified.add(row["obs_id"])
        results.append({
            "target": name, "archive": kind, "query": query, "responseSha256": digest,
            "metadataRows": examined, "footprintRows": len(entries), "candidates": classified,
            "unknownFootprintRows": len(unknown), "unknownFootprintRedObservations": sorted({row["obs_id"] for row in unknown if narrow(row)}),
            "unidentifiedSpectralMetadata": sorted(unidentified),
        })
    result = {
        "schema": "BKL046_DEMCELS_INDEPENDENT_RED_REFERENCE_FOOTPRINTS_V1",
        "censusSha256": CENSUS, "targets": len(eligible), "additionalTargets": len(eligible - OLD),
        "targetContainment": "HST gnomonic polygons or circles within center box; ESO archive point containment",
        "mastCenterBoxHalfWidthDegrees": [0.7, 0.3], "filterLookup": label_receipt,
        "candidateMetadataRows": sum(len(row["candidates"]) for row in results),
        "actualPixelsVerified": False, "absolutePsfQualified": False, "scientificClosure": False,
        "rows": results,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2)
        file.write("\n")
    print(json.dumps({key: value for key, value in result.items() if key not in ("rows", "filterLookup")}))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:4]), sys.argv[4])


