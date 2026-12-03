from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import ZipFile


RECEIPT_SHA256 = "2659d034914bfa1b67a9756a7ce815e6ed9ff91df53a8f9d8cb6dcf8aad9be19"
ENDPOINT = "https://mast.stsci.edu/api/v0/invoke"
RADIUS = .05
FILTERS = frozenset({"F336W","F390M","F390W","F438W","F606W"})


def find(row, output, mode):
    ordinal = row["sourceRowIndex"]
    ra, dec = row["positionMagnitudeFlags"][:2]
    frame = {"service":"Mast.Caom.Filtered.Position", "format":"json", "pagesize":500, "page":1,
             "params":{"columns":"*", "position":f"{ra:.10f}, {dec:.10f}, {RADIUS}",
                       "filters":[{"paramName":"obs_collection","values":["HST"]},
                                  {"paramName":"instrument_name","values":["WFC3/UVIS"]}]}}
    path = output / f"mast-{ordinal:03}.json"
    if mode == "acquire" and not path.exists():
        body = urlencode({"request":json.dumps(frame, separators=(",",":"))}).encode()
        with urlopen(ENDPOINT, data=body, timeout=25) as resp:
            raw = resp.read(2_000_001)
    else:
        raw = path.read_bytes()
    if len(raw) > 2_000_000:
        raise ValueError(f"Oversize response for row {ordinal}")
    response = json.loads(raw)
    if response.get("status") != "COMPLETE" or "data" not in response:
        raise ValueError(f"Unsuccessful response for row {ordinal}: {response.get('status')}")
    rows = response["data"]
    if len(rows) >= 500 or int(response.get("paging",{}).get("pagesFiltered",1)) > 1:
        raise ValueError(f"Incomplete pagination for row {ordinal}")
    filters_observed = sorted(set(str(item.get("filters","")) for item in rows))
    chosen = []
    for item in rows:
        names = {x.strip() for x in str(item.get("filters","")).split(";")}
        if item.get("dataproduct_type") == "image" and FILTERS.intersection(names):
            chosen.append({key:item.get(key) for key in
                           ("obs_id","obsid","filters","dataRights","t_min","t_max","t_exptime",
                            "s_region","s_ra","s_dec","calib_level")})
    if mode == "acquire" and not path.exists():
        with path.open("xb") as file:
            file.write(raw)
    return dict(nativeRow=ordinal, targetRa=ra, targetDec=dec, pin=sha256(raw).hexdigest(),
                wfc3UvisResults=len(rows), listedPassbands=filters_observed, candidateImages=chosen)


def main():
    archive, root = map(Path, sys.argv[1:3])
    mode = sys.argv[3]
    if mode not in {"acquire","replay"}:
        raise ValueError("Expected acquire or replay")
    with ZipFile(archive) as file:
        raw = file.read("originali/0461.json")
    if sha256(raw).hexdigest() != RECEIPT_SHA256:
        raise ValueError("Frozen source differs")
    inputs = json.loads(raw)["negativeSources"]
    with ThreadPoolExecutor(max_workers=4 if mode=="acquire" else 1) as pool:
        rows = list(pool.map(lambda row:find(row,root,mode),inputs))
    print(json.dumps(dict(schema="BKL046_WFC3_ARCHIVE_COVERAGE_FOR_XP_NEGATIVE_CASES_V1",
                          sourceArchiveMemberSha256=RECEIPT_SHA256, service=ENDPOINT,
                          searchRadiusDegrees=RADIUS, targetCount=len(rows),
                          rowsWithWfc3Uvis=sum(row["wfc3UvisResults"]>0 for row in rows),
                          rowsWithComparedPassband=sum(bool(row["candidateImages"]) for row in rows),
                          rowsWithF390WorM=sum(any("F390W" in c["filters"] or "F390M" in c["filters"]
                                                for c in row["candidateImages"]) for row in rows),
                          rows=rows, measuredImagePhotometry=False, scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
