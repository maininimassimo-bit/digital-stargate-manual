"""Retrieve and validate the HLA to MAST lineage and original ACS science headers."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from astropy.coordinates import SkyCoord
from astropy.io.fits import Header
from astropy.wcs import WCS


ROOT = Path(__file__).resolve().parent
BLOCK = 2880
END = b"END" + b" "*77


def exact_header(raw):
    for i in range(0, len(raw), 80):
        if raw[i:i + 80] == END:
            length = BLOCK * math.ceil((i + 80) / BLOCK)
            if length <= len(raw):
                return raw[:length]
    raise ValueError("Missing complete FITS header")


def read_header(url, offset, identity):
    stop = offset + 10*BLOCK - 1
    fields = {"Range": f"bytes={offset}-{stop}"}
    if identity:
        fields["If-Match"] = identity[0]
    with urlopen(Request(url, headers=fields), timeout=12) as result:
        content_range = result.headers.get("Content-Range", "")
        match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", content_range)
        etag = result.headers.get("ETag")
        if result.status != 206 or not match or not etag or etag.startswith("W/"):
            raise ValueError("Unbound byte range")
        begin, end, size = map(int, match.groups())
        if (begin, end) != (offset, stop) or (identity and identity != (etag, size)):
            raise ValueError("MAST object differs across range requests")
        raw = result.read(10*BLOCK + 1)
        if len(raw) != 10*BLOCK:
            raise ValueError("MAST range size differs")
    exact = exact_header(raw)
    return exact, Header.fromstring(exact.decode("ascii")), (etag, size)


def visit_rows():
    raw = (ROOT / "Orion-13419-esposizioni.xml").read_bytes()
    if sha256(raw).hexdigest() != "15cdcd5439170917a4bb3e74ef6ffcfbe610ceb45e748d7096c31ffb4a584eb4":
        raise ValueError("HLA exposure roster differs")
    tree = ET.fromstring(raw)
    columns = [field.attrib["name"] for field in tree.findall(".//{*}FIELD")]
    rows = (dict(zip(columns, (item.text for item in row), strict=True)) for row in tree.findall(".//{*}TR"))
    selected = [row for row in rows if row["Detector"] == "ACS/WFC" and row["Level"] == "1"
                and row["VisitNum"] in ("02", "04", "06") and row["Spectral_Elt"] in ("F658N", "F660N")]
    if len(selected) != 12:
        raise ValueError("Invalid 13419 exposure matrix")
    return selected


def retrieve(row):
    dataset = row["Dataset"]
    hla = exact_header((ROOT / f"{dataset}.header.bin").read_bytes())
    header = Header.fromstring(hla.decode("ascii"))
    match = re.fullmatch(r"(jcaz[a-z0-9]{5}_flc\.fits)\[sci,1\]", header["D001DATA"])
    if not match or header["D002DATA"] != match[1] + "[sci,2]":
        raise ValueError(f"Unpaired SCI chips in {dataset}")
    name = match[1]
    url = "https://mast.stsci.edu/api/v0.1/Download/file?" + urlencode({"uri": f"mast:HST/product/{name}"})
    data = {}
    offset = 0
    identity = None
    for _ in range(9):
        raw, current, identity = read_header(url, offset, identity)
        ext = current.get("EXTNAME", "PRIMARY").strip()
        if ext == "PRIMARY" or ext == "SCI":
            label = ext if ext == "PRIMARY" else f"SCI{current['EXTVER']}"
            out = ROOT / f"{name}.{label}.bin"
            with out.open("xb") as stream:
                stream.write(raw)
            data[label] = {"header": current, "offset": offset, "file": out.name,
                           "sha256": sha256(raw).hexdigest()}
        if set(data) == {"PRIMARY", "SCI1", "SCI2"}:
            break
        ndim = current["NAXIS"]
        pixels = math.prod(current[f"NAXIS{index}"] for index in range(1, ndim+1)) if ndim else 0
        nbytes = (pixels + current.get("PCOUNT", 0))*current.get("GCOUNT", 1)*abs(current["BITPIX"])//8
        offset += len(raw) + BLOCK * math.ceil(nbytes/BLOCK)
    if len(data) != 3:
        raise ValueError("Missing original SCI extension")
    primary = data["PRIMARY"]["header"]
    if (primary["PROPOSID"] != 13419 or str(primary["ROOTNAME"]).lower() + "_flc.fits" != name
            or row["Spectral_Elt"] not in (primary["FILTER1"], primary["FILTER2"])
            or float(row["ExpTime"]) != primary["EXPTIME"]):
        raise ValueError("HLA and MAST acquisition metadata disagree")
    for field in data.values():
        field.pop("header")
    return {"dataset": dataset, "visit": row["VisitNum"], "filter": row["Spectral_Elt"],
            "exposureSeconds": primary["EXPTIME"], "source": url, "etag": identity[0],
            "bytes": identity[1], "headers": data, "hlaSha256": sha256(hla).hexdigest()}


def approximate_positions(receipts):
    inventory = json.loads((ROOT / "riscontro.json").read_bytes())
    pairs = [row for row in inventory["targets"]["Orion"]["pairs"]
             if all(name.startswith("hst_13419") for name in row["datasets"])]
    output = []
    for pair in pairs:
        center = SkyCoord(*pair["commonGridCentroidDegrees"], unit="deg")
        visits = {name.split("_")[2] for name in pair["datasets"]}
        points = []
        for receipt in receipts:
            if receipt["visit"] not in visits:
                continue
            for chip in ("SCI1", "SCI2"):
                field = receipt["headers"][chip]
                raw = (ROOT / field["file"]).read_bytes()
                if sha256(raw).hexdigest() != field["sha256"]:
                    raise ValueError("Captured SCI header differs")
                header = Header.fromstring(raw.decode("ascii"))
                for key in list(header):
                    if key.startswith(("CPDIS", "DP1", "DP2", "D2IM", "DET2IM")):
                        del header[key]
                x, y = map(float, WCS(header).celestial.world_to_pixel(center))
                if 0 <= x < header["NAXIS1"] and 0 <= y < header["NAXIS2"]:
                    points.append({"dataset": receipt["dataset"], "ccdchip": header["CCDCHIP"], "pixel": [x, y]})
        output.append({"visits": sorted(visits), "skyDegrees": pair["commonGridCentroidDegrees"],
                       "candidatePositions": points})
    return output


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts = list(pool.map(retrieve, visit_rows()))
    report = {"exposureReceipts": receipts, "overlapCentroids": approximate_positions(receipts),
              "approximateSipWcsWithoutLookupTables": True, "pixelsReadForPhotometry": False}
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
