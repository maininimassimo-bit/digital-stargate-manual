from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

from mast import invoke

out = Path(sys.argv[1])
rows, query_hash = invoke(out, "GO9433", "Mast.Caom.Filtered", {"columns":"*","filters":[
    {"paramName":"obs_collection","values":["HST"]},
    {"paramName":"proposal_id","values":["9433"]},
]})
# The NGC104 pointing is the only NGC104 visit in the official visit status.
parents = [r for r in rows if r.get("instrument_name")=="ACS/WFC" and r.get("filters")=="F606W"
           and r.get("target_name","").replace(" ","").upper()=="NGC104"
           and r.get("dataRights")=="PUBLIC"]
if not parents:
    raise ValueError(f"No public target rows; {Counter((r.get('target_name'),r.get('filters')) for r in rows)}")
ids = sorted({str(r["obsid"]) for r in parents}, key=int)
products, product_hash = invoke(out, "NGC104-products", "Mast.Caom.Products", {"obsid":",".join(ids)})
files = sorted({r["productFilename"] for r in products if str(r.get("parent_obsid")) in ids
                and re.fullmatch(r"[a-z0-9]{9}_(flt|flc|raw)\.fits",r.get("productFilename") or "")})
result = {"proposal":9433,"catalogRows":len(rows),"parents":parents,"files":files,
          "archiveQuerySha256":query_hash,"productQuerySha256":product_hash,
          "externalCalibration":"ACS ISR 2004-01 Figure 8",
          "scientificClosures":0}
(out/"selection.json").write_text(json.dumps(result,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"parentCount":len(parents),"files":files}))