import csv
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from pathlib import Path
from xml.etree import ElementTree as ET

POS = {418: (181.36450766713503, 30.102226978621747),
       612: (180.80881976105175, 30.1305369388071)}
RADIUS = 10 / 3600
TAP = "https://datalab.noirlab.edu/tap/sync"
SDSS = "https://skyserver.sdss.org/dr18/SkyServerWS/SearchTools/SqlSearch"
LAMOST = "https://www.lamost.org/dr12/v2.0/voservice/conesearch"
root = Path(sys.argv[1])
root.mkdir(parents=True, exist_ok=True)
mode = sys.argv[2]

def specs(source, ra, dec):
    desi = (f"SELECT TOP 32 targetid,mean_fiber_ra,mean_fiber_dec,survey,program,healpix,spectype,zwarn,tsnr2_bgs_b "
            f"FROM desi_dr1.zpix WHERE mean_fiber_ra BETWEEN {ra-.004} AND {ra+.004} "
            f"AND mean_fiber_dec BETWEEN {dec-RADIUS} AND {dec+RADIUS}")
    sdss = (f"SELECT TOP 32 s.specObjID,s.ra,s.dec,s.class,s.zWarning,s.plate,s.mjd,s.fiberID,s.run2d "
            f"FROM dbo.fGetNearbySpecObjEq({ra},{dec},{10/60}) AS n JOIN SpecObjAll AS s ON s.specObjID=n.specObjID")
    return [
        (source, "DESI-box", TAP, {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "votable", "QUERY": desi}, "xml"),
        (source, "SDSS", SDSS, {"format": "csv", "cmd": sdss}, "csv"),
        (source, "LAMOST", LAMOST, {"RA": ra, "DEC": dec, "SR": RADIUS}, "xml"),
    ]

def query(task):
    source, survey, service, params, ext = task
    path = root / f"{survey.lower()}-{source}.{ext}"
    url = service + "?" + urllib.parse.urlencode(params)
    if mode == "acquire" and not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "DigitalStarGate catalogue audit/1.0"})
        with urllib.request.urlopen(req, timeout=22) as remote:
            raw = remote.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("Oversized catalogue response")
        with path.open("xb") as file:
            file.write(raw)
    else:
        raw = path.read_bytes()
    if ext == "xml":
        xml = ET.fromstring(raw)
        statuses = [e.get("value") for e in xml.findall(".//{*}INFO") if e.get("name") == "QUERY_STATUS"]
        if any(s not in {"OK"} for s in statuses) or xml.findall(".//{*}INFO[@name='Error']"):
            raise ValueError(f"Catalogue rejected query: {statuses}")
        table = xml.find(".//{*}TABLE")
        fields = [e.get("name") or e.get("ID") for e in table.findall("{*}FIELD")]
        if not fields:
            raise ValueError("No TABLE fields")
        records = [dict(zip(fields, (e.text for e in row), strict=True)) for row in table.findall(".//{*}TR")]
    else:
        lines = [line for line in raw.decode("utf-8-sig").splitlines() if not line.startswith("#")]
        table = csv.DictReader(StringIO("\n".join(lines)))
        if not table.fieldnames:
            raise ValueError("Unrecognized SDSS result")
        if not {"specobjid", "ra", "dec"}.issubset({h.lower() for h in table.fieldnames}):
            raise ValueError("Missing SDSS fields")
        records = list(table)
    return {"source": source, "survey": survey, "url": url, "sha256": hashlib.sha256(raw).hexdigest(),
            "total": len(records), "records": records}

tasks = [task for i, coords in POS.items() for task in specs(i, *coords)]
reports = []
with ThreadPoolExecutor(max_workers=6) as pool:
    jobs = [(task, pool.submit(query, task)) for task in tasks]
    for task, job in jobs:
        try:
            reports.append(job.result())
        except (OSError, ValueError, ET.ParseError, AttributeError) as err:
            reports.append({"source": task[0], "survey": task[1], "error": str(err)})
print(json.dumps({"centersICRS": POS, "radiusArcsec": 10, "queries": reports}, indent=2))
