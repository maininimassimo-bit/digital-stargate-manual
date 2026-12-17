from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
from pathlib import Path
import sys, time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

BANDS = ("F438W", "F606W", "F814W")
COLUMNS = "obsid,obs_id,proposal_id,target_name,filters,t_exptime,t_min,t_max,instrument_name,dataproduct_type,dataRights,s_ra,s_dec,project,s_region"
ENDPOINT = "https://mast.stsci.edu/api/v0/invoke"

def json_bytes(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def save(path, data):
    with path.open("xb") as f:
        f.write(data)

def get_page(query, path):
    body = json_bytes(query)
    qpath = path.with_suffix(".request.json")
    if qpath.exists():
        if qpath.read_bytes() != body:
            raise ValueError(f"Request differs: {qpath.name}")
    else:
        save(qpath, body)
    if path.exists():
        return json.loads(path.read_bytes())
    for attempt in range(4):
        try:
            with urlopen(ENDPOINT, data=urlencode({"request":body}).encode(), timeout=40) as response:
                raw = response.read(20*1024**2+1)
            if len(raw) > 20*1024**2:
                raise ValueError(f"Response too large: {path.name}")
            result = json.loads(raw)
            if result["status"] == "COMPLETE":
                save(path, raw)
                return result
            if result["status"] != "EXECUTING":
                raise ValueError(f"Request failed: {path.name}: {result['status']}")
        except (HTTPError, URLError, TimeoutError) as error:
            if attempt == 3 or isinstance(error, HTTPError) and error.code not in (408,429,500,502,503,504):
                raise
        time.sleep(2 + attempt)
    raise TimeoutError(path.name)

def survey(root, year):
    epoch = date(1858, 11, 17)
    lower = (date(year,1,1)-epoch).days
    upper = (date(year+1,1,1)-epoch).days
    filters = [dict(paramName=key, values=values) for key, values in (
        ("obs_collection", ["HST"]), ("instrument_name", ["WFC3/UVIS"]),
        ("dataproduct_type", ["image"]), ("dataRights", ["PUBLIC"]), ("filters", BANDS),
        ("t_min", [dict(min=lower, max=upper)]))]
    query = dict(service="Mast.Caom.Filtered", params=dict(columns=COLUMNS,filters=filters),
                 page=1, pagesize=10000, format="json")
    first = get_page(query,root/f"{year}-1.json")
    pages = first["paging"]["pagesFiltered"]
    rows = first["paging"]["rowsFiltered"]
    seen = set()
    for page in range(1,max(1,pages)+1):
        result = first if page==1 else get_page(dict(query,page=page),root/f"{year}-{page}.json")
        if result["paging"]["rowsFiltered"] != rows or result["paging"]["page"] != page:
            raise ValueError(f"Pagination changed: {year}/{page}")
        for row in result["data"]:
            if row["obsid"] in seen or not lower <= row["t_min"] <= upper:
                raise ValueError(f"Observation duplication or date mismatch: {year}/{page}")
            seen.add(row["obsid"])
    if len(seen) != rows:
        raise ValueError(f"Row count mismatch: {year}")
    print(year, rows, pages, flush=True)

def main():
    root = Path(sys.argv[1]) / "annuali"
    root.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as executor:
        list(executor.map(lambda year: survey(root,year),range(2009,2026)))

if __name__ == "__main__":
    main()

