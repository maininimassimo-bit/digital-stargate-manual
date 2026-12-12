from collections import Counter
import json
from pathlib import Path
import re
import sys
from mast import invoke

out=Path(sys.argv[1])
rows,pin=invoke(out,"CAL9018","Mast.Caom.Filtered",{"columns":"*","filters":[
    {"paramName":"obs_collection","values":["HST"]},{"paramName":"proposal_id","values":["9018"]}]})
parents={str(r["obsid"]):r for r in rows if r.get("instrument_name")=="ACS/WFC" and r.get("filters")=="F606W"
         and r.get("dataRights")=="PUBLIC" and r.get("s_ra") is not None
         and abs(r["s_ra"]-5.66)<0.6 and abs(r["s_dec"]+72.07)<.2}
if not parents or len(parents)>75:
    raise ValueError(f"{len(parents)} matching parents out of {len(rows)}")
ids=",".join(sorted(parents,key=int))
products,products_pin=invoke(out,"CAL9018-selected-products","Mast.Caom.Products",{"obsid":ids})
files={}
for row in products:
    name=row.get("productFilename") or ""
    if str(row.get("parent_obsid")) in parents and re.fullmatch(r"[a-z0-9]{9}_(flt|crj|asn)\.fits",name):
        uri=row.get("dataURI")
        if files.setdefault(name,uri)!=uri:
            raise ValueError(f"Conflicting URI {name}")
result={"proposal":9018,"catalogRows":len(rows),"parents":[parents[i] for i in ids.split(",")],"files":files,
        "archiveQuerySha256":pin,"productQuerySha256":products_pin}
(out/"selection.json").write_text(json.dumps(result,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"parents":len(parents),"productsBySuffix":Counter(n.split("_")[1] for n in files),
                  "parentIds":[r["obs_id"] for r in parents.values()]}))