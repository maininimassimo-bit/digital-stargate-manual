from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

root = Path(sys.argv[1])
targets = {"u5bd0305r": "24615581", "u5bd0306m": "24615582",
           "hst_8163_03_wfpc2_pc_f656n_u5bd03": "207453038",
           "hst_8163_01_wfpc2_pc_f656n_u5bd01": "207455280"}

def products(item):
    name, obsid = item
    query = dict(service="Mast.Caom.Products", params=dict(obsid=obsid),
                 format="json", pagesize=1000, page=1)
    raw = json.dumps(query, sort_keys=True, separators=(",",":")).encode()
    endpoint = "https://mast.stsci.edu/api/v0/invoke"
    req = Request(endpoint, urlencode({"request":raw.decode()}).encode("ascii"))
    (root/(name+"-request.json")).write_bytes(raw)
    with urlopen(req, timeout=22) as response:
        payload = response.read(4*1024*1024+1)
    if len(payload) > 4*1024*1024:
        raise ValueError("metadata reply too large")
    doc = json.loads(payload)
    if doc.get("status") != "COMPLETE" or doc["paging"]["rowsFiltered"] != len(doc["data"]):
        raise ValueError(f"Incomplete products for {name}")
    (root/(name+"-response.json")).write_bytes(payload)
    rows = [dict(filename=r["productFilename"], label=r["productSubGroupDescription"],
                 size=r["size"], uri=r["dataURI"], type=r["productType"])
            for r in doc["data"] if str(r["productFilename"]).endswith(".fits")]
    return name, dict(sha256=sha256(payload).hexdigest(), products=rows)

with ThreadPoolExecutor(max_workers=4) as executor:
    report = dict(executor.map(products, targets.items()))
(root/"prodotti.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
for name, entry in report.items():
    print(name, [(r["filename"],r["label"],r["size"]) for r in entry["products"]])
