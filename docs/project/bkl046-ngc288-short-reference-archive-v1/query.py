from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json
import os
import sys

sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

base=Path(os.environ["NGC288_CATALOGUE"])
header=fits.getheader(r"O:\BKL046-NGC288-RAW-riferimenti-v1\j9l9abyoq_raw.fits")
ra,dec=header["RA_TARG"],header["DEC_TARG"]
query=dict(service="Mast.Caom.Filtered.Position",format="json",page=1,pagesize=10000,params={
    "columns":"*","position":f"{ra}, {dec}, 0.08",
    "filters":[dict(paramName=k,values=v) for k,v in (
        ("obs_collection",["HST"]),("instrument_name",["ACS/WFC"]),("filters",["F606W"]),
        ("calib_level",[2,3]),("dataproduct_type",["IMAGE"]))]})
data=urlencode({"request":json.dumps(query)}).encode("ascii")
(base/"request.json").write_text(json.dumps(query,indent=2)+"\n")
req=Request("https://mast.stsci.edu/api/v0/invoke",data=data,headers={"Accept":"application/json"})
with urlopen(req,timeout=40) as response:
    raw=response.read(16*1024*1024)
r=json.loads(raw)
if r.get("status")!="COMPLETE":
    raise RuntimeError((r.get("status"),r.get("msg")))
(base/"observations.json").write_bytes(raw)
print(json.dumps(dict(position=[ra,dec], rows=len(r["data"]),
                      pages=r.get("paging"), proposals=sorted({str(x["proposal_id"]) for x in r["data"]}))))
for x in r["data"]:
    print(x["obs_id"],x["proposal_id"],x["t_exptime"],x["dataRights"])
