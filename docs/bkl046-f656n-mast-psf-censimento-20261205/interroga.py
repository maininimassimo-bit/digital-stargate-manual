"""Count available WFC3 UVIS PSF metadata through the official MAST endpoint."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

URL = "https://mast.stsci.edu/api/v0/invoke"
SERVICE = "Mast.Catalogs.Filtered.Wfc3Psf.Uvis"


def query(filter_, columns, extra=None, page=1, size=20):
    filters = [{"paramName":"filter","values":[filter_]}] + (extra or [])
    request = {"service":SERVICE,"format":"json","pagesize":size,"page":page,
               "params":{"columns":columns,"filters":filters}}
    form = urllib.parse.urlencode({"request":json.dumps(request)}).encode()
    with urllib.request.urlopen(urllib.request.Request(URL,data=form),timeout=45) as response:
        raw = response.read()
    decoded = json.loads(raw)
    return raw, decoded


def main():
    out = Path(sys.argv[1])
    plans = {
        "F656N-count":("F656N","COUNT_BIG(*)",None),
        "F656N-sample":("F656N","rootname,target_name,date,mjd,exptime,chip,psf_ra,psf_dec,n_sat_pixels,iso_index",None),
        "F656N-all-columns":("F656N","*",None),
        "F656N-known-UVIS1":("F656N","*",[{"paramName":"rootname","values":["icaj04uuq"]}]),
        "official-example":("F814W","*",[{"paramName":"psf_x_center","values":[{"min":6,"max":18}]}]),
        "F606W-positive":("F606W","rootname,target_name,date,chip",[
            {"paramName":"rootname","values":["ibvd11a6q"]}]),
    }
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {name:pool.submit(query,*args) for name,args in plans.items()}
        for name,future in futures.items():
            raw,data = future.result()
            target = out/f"{name}.json"
            with target.open("xb") as f:
                f.write(raw)
            print(name,data.get("status"),data.get("paging"),len(data.get("data",[])),data.get("msg"))


if __name__ == "__main__":
    main()
