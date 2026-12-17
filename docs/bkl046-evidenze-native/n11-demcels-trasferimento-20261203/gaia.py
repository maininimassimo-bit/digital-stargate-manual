from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen
root=Path(sys.argv[1])
centers=json.loads((root/"protocollo.json").read_bytes())["centers"]
def fetch(item):
    key,(ra,dec)=item
    query=dict(service="Mast.Catalogs.GaiaDR3.Cone",params=dict(ra=ra,dec=dec,radius=12/3600),
               format="json",pagesize=1000,page=1)
    data=json.dumps(query,sort_keys=True,separators=(",",":")).encode()
    (root/(key+"-gaia-query.json")).write_bytes(data)
    req=Request("https://mast.stsci.edu/api/v0/invoke",urlencode({"request":data.decode()}).encode("ascii"))
    with urlopen(req,timeout=18) as reply:
        raw=reply.read(2*1024*1024)
    parsed=json.loads(raw)
    if parsed["status"]!="COMPLETE" or parsed["paging"]["rowsFiltered"]!=len(parsed["data"]):
        raise ValueError(f"Incomplete Gaia result {key}")
    name=key+"-gaia-response.json"
    (root/name).write_bytes(raw)
    return key,dict(file=name,sha256=sha256(raw).hexdigest(),rows=len(parsed["data"]))
with ThreadPoolExecutor(max_workers=4) as pool:
    records=dict(pool.map(fetch,centers.items()))
(root/"gaia.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
print(records)
