from hashlib import sha256
import json,sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

root=Path(sys.argv[1])
p=(root/"protocollo.json").read_bytes()
spec=json.loads(p)
centers=[[row["s_ra"],row["s_dec"]] for f in spec["selected"] for row in f["rows"] if row["filters"]=="F606W"]
ra=sum(x[0] for x in centers)/len(centers)
dec=sum(x[1] for x in centers)/len(centers)
plan={"protocolSha256":sha256(p).hexdigest(),"crossmatchArcsec":0.3,"ambiguityArcsec":1.2,
      "minimumProperMotionSignalToNoise":5,"maximumRUWE":1.4,"requireFinitePMAndPMErrors":True,
      "center":[ra,dec],"coneRadiusDeg":0.10,"manageRepeatedStars":"report Gaia source IDs across pointings; no pooled independent-star inference"}
plan_raw=(json.dumps(plan,indent=2,sort_keys=True)+"\n").encode()
q=dict(service="Mast.Catalogs.GaiaDR3.Cone",params=dict(ra=ra,dec=dec,radius=.10),format="json",page=1,pagesize=10000)
body=(json.dumps(q,sort_keys=True)+"\n").encode()
for name,b in (("gaia-protocollo.json",plan_raw),("gaia-query.json",body)):
    with (root/name).open("xb") as f:
        f.write(b)
with urlopen("https://mast.stsci.edu/api/v0/invoke",data=urlencode({"request":body}).encode(),timeout=30) as response:
    raw=response.read(16*1024**2+1)
result=json.loads(raw)
if result["status"]!="COMPLETE" or len(raw)>16*1024**2 or result["paging"]["pagesFiltered"]>1:
    raise ValueError("Incomplete Gaia response")
with (root/"gaia-catalogo.json").open("xb") as f:
    f.write(raw)
print(len(result["data"]), sorted(result["data"][0]))

