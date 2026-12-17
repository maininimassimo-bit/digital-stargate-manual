from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(sys.argv[1])
INSTALL = Path(sys.argv[2])
SPFC = "BKL046-MARS-ZTF-SPFC-preflight-v1.zip"
PIN = "8d6c6ad6de545daf5382f1edd267998b7ece84dfe1f8463993a746193d44d1b3"
AP = "src/scripts/AperturePhotometry/AperturePhotometryCatalogs.js"
AP_PIN = "08a1da285adb883796f69a5e704328e849dd7975c0830139f6b219121e558448"
CIRCLE = re.compile(r"CIRCLE\('ICRS',([-\d.]+),([-\d.]+),([\d.]+)\)")
LIMIT = re.compile(r"phot_g_mean_mag\s*<=\s*([\d.]+)")
FIELDS = ["source_id", "ra", "dec", "pmra", "pmdec", "phot_g_mean_mag",
          "has_xp_continuous", "has_xp_sampled"]
NS = "{http://www.ivoa.net/xml/VOTable/v1.3}"


def exact(raw, pin):
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("Archived bytes differ")
    return raw


def vot(raw):
    root = ET.fromstring(raw)
    status = [node.get("value") for node in root.iter(NS+"INFO") if node.get("name") == "QUERY_STATUS"]
    if status != ["OK"]:
        raise ValueError(f"TAP query status is not a single OK: {status}")
    table, = root.iter(NS+"TABLE")
    if [node.get("name") for node in table.findall(NS+"FIELD")] != FIELDS:
        raise ValueError("Unexpected Gaia columns")
    rows = {}
    for group in table.iter(NS+"TR"):
        cells = tuple((el.text or "").strip() for el in group.findall(NS+"TD"))
        if len(cells) != len(FIELDS) or not cells[0].isdigit() or cells[0] in rows:
            raise ValueError("Ambiguous Gaia identifier")
        if any(value.lower() not in ("true", "false", "t", "f", "1", "0") for value in cells[-2:]):
            raise ValueError(f"Unrecognized spectrum flag: {cells[-2:]}")
        rows[cells[0]] = cells[1:]
    return rows


def summary(rows):
    bounds = [13.5, 14.38, 14.91, 17.65, 19.5]
    cumulative = {}
    for limit in bounds:
        selection = [row for row in rows.values() if float(row[4]) <= limit]
        counts = Counter((row[5].lower() in ("true", "t", "1"), row[6].lower() in ("true", "t", "1"))
                         for row in selection)
        cumulative[str(limit)] = {
            "all": len(selection),
            "continuous": counts[True, False]+counts[True, True],
            "sampled": counts[False, True]+counts[True, True],
            "both": counts[True, True],
        }
    return cumulative


def cone(archive, meta):
    prefix = "gaia-verifica/"
    query = exact(archive.read(prefix+meta["query"]), meta["querySha256"]).decode("ascii")
    center_ra, center_dec, radius = (float(item) for item in CIRCLE.search(query).groups())
    g_limit = float(LIMIT.search(query).group(1))
    center = meta["centre"]
    if isinstance(center, str):
        center = [float(value) for value in center.split()]
    if (g_limit != 19.5 or radius != meta["radiusDeg"]
            or max(abs(a-b) for a,b in zip((center_ra, center_dec), center, strict=True)) > 1e-8):
        raise ValueError("Cone descriptor vs exact ADQL differs")
    data = exact(archive.read(prefix+meta["file"]), meta["sha256"])
    if len(data) != meta["byteLength"]:
        raise ValueError("TAP response size differs")
    rows = vot(data)
    if any(float(row[4]) > g_limit for row in rows.values()):
        raise ValueError("Magnitude limit violated")
    return {"id": meta["query"].removesuffix(".adql"), "centerRA": center_ra, "centerDec": center_dec,
            "radiusDeg": radius, "magnitudeHigh": g_limit, "querySha256": meta["querySha256"],
            "tapSha256": meta["sha256"], "count": len(rows),
            "archivedDr3ByMagnitude": summary(rows)}, rows


def main():
    source = exact((INSTALL/AP).read_bytes(), AP_PIN).decode("utf-8-sig")
    for expression in ("server.databaseFilePaths", "server.databaseHasMeanSpectrumData",
                       "server.databaseSpectrumStart", "server.databaseSpectrumStep",
                       "server.databaseSpectrumCount", "s[Gaia.sources_flux]"):
        if expression not in source:
            raise ValueError("Installed Gaia interface evidence differs")
    fields = {}
    with (ROOT / SPFC).open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != PIN:
            raise ValueError("Different SPFC archive")
        stream.seek(0)
        with ZipFile(stream) as z:
            meta = json.loads(z.read("gaia-verifica/acquisizione-gaia.json"))
            for field, definitions in (("Orion", meta["Orion"]["tiles"]), ("M20", meta["M20"]["tiles"])):
                total = {}
                cones = []
                for definition in definitions:
                    desc, rows = cone(z, definition)
                    cones.append(desc)
                    for key, row in rows.items():
                        if key in total and row != total[key]:
                            raise ValueError("Conflicting astrometry or flags across overlapping cones")
                        total[key] = row
                fields[field] = {
                    "distinctSources": len(total),
                    "duplicateSightings": sum(item["count"] for item in cones)-len(total),
                    "archivedDr3ByMagnitude": summary(total),
                    "cones": cones,
                }
    return {
        "schema": "BKL046_MARS_GAIA_DR3_ARCHIVE_CONES_V1",
        "sourceArchiveSha256": PIN, "installedGaiaReadOnlyExampleSha256": AP_PIN,
        "offlineSearchFootprints": fields,
        "nativeRequired": {
            "getInfo": ["isValid", "databaseFilePaths", "databaseHasMeanSpectrumData",
                        "databaseSpectrumStart", "databaseSpectrumStep", "databaseSpectrumCount"],
            "expectedSpectralGrid": {"startNm": 336.0, "stepNm": 2.0, "count": 343},
            "commands": ["get-info", "search"], "dataRelease": 4,
            "comparisonUnit": "Distinct positional matches per cone and magnitude interval, then actual image footprint and SPFC retained sources.",
            "scope": "Require pinned local XPSD set and record filters, overlaps, rejected ambiguous matches and truncation."
        },
        "localXpsdMembershipVerified": False, "admissionRequested": False, "scientificClosures": 0
    }


print(json.dumps(main(), indent=2, sort_keys=True, allow_nan=False))