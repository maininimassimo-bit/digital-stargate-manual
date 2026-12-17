from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from urllib.request import Request,urlopen
from urllib.parse import urlencode

API="https://mast.stsci.edu/api/v0/invoke"
CENTRES={"NGC6752":(287.717,-59.985),"NGC6362":(262.98,-67.048),"NGC6121":(245.897,-26.526)}
def require(ok,reason):
    if not ok:
        raise RuntimeError(reason)

def invoke(out,label,service,params):
    req={"service":service,"params":params,"format":"json","pagesize":10000,"page":1}
    request=json.dumps(req,sort_keys=True,separators=(",",":")).encode()
    (out/f"{label}-request.json").write_bytes(request)
    url=API+"?"+urlencode({"request":request})
    for _ in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"DigitalStarGate HST study"}),timeout=25) as response:
                raw=response.read(12_000_001)
            doc=json.loads(raw)
            require(len(raw)<12_000_001,"BOUNDED_REPLY")
            if doc["status"]=="COMPLETE":
                require(doc.get("paging",{}).get("pagesFiltered",1) in (0,1),"PAGINATED_RESULT")
                (out/f"{label}-response.json").write_bytes(raw)
                return doc["data"],sha256(raw).hexdigest()
            require(doc["status"]=="EXECUTING",f"MAST_STATUS_{doc['status']}")
        except TimeoutError:
            pass
        time.sleep(1)
    raise RuntimeError(f"MAST_EXECUTION_TIMEOUT {label}")

def get_target(target,out):
    ra,dec=CENTRES[target]
    found,cone=invoke(out,target+"-cone","Mast.Caom.Cone",{"ra":ra,"dec":dec,"radius":0.07})
    parents={str(r["obsid"]):r for r in found
             if r["obs_collection"]=="HST" and r["instrument_name"]=="ACS/WFC" and r["filters"]=="F606W"
             and r["dataRights"]=="PUBLIC"}
    if not parents:
        return {"field":target,"coneSha256":cone,"coneRows":len(found),"parentGroups":0,"rootCount":0}
    require(len(parents)<=180,"UNEXPECTED_PARENT_COUNT")
    prods,pin=invoke(out,target+"-products","Mast.Caom.Products",{"obsid":",".join(sorted(parents,key=int))})
    visit=defaultdict(set)
    roots={}
    for row in prods:
        name=row.get("productFilename","")
        if not re.fullmatch(r"[a-z0-9]{9}_flc\.fits",name):
            continue
        parent=parents.get(str(row.get("parent_obsid")))
        if parent is None:
            continue
        root=name[:9]
        prop=str(parent["proposal_id"])
        if not prop.isdecimal():
            continue
        entry=roots.setdefault(root,{"proposal":prop,"parents":set()})
        require(entry["proposal"]==prop,"MIXED_PROPOSAL")
        entry["parents"].add(parent["obs_id"])
        visit[prop].add(root)
    return {"field":target,"center":CENTRES[target],"coneSha256":cone,"productSha256":pin,"coneRows":len(found),
            "parentGroups":len(parents),"rootCount":len(roots),"rootsByProposal":{p:sorted(v) for p,v in sorted(visit.items())}}

if __name__=="__main__":
    out=Path(sys.argv[1])
    with ThreadPoolExecutor(max_workers=3) as pool:
        report=list(pool.map(lambda target:get_target(target,out), sorted(CENTRES)))
    print(json.dumps({"radiusDeg":0.07,"scope":"Public HST ACS/WFC F606W cone and product expansion before pixel or header evaluation",
                      "fields":report,"scientificClosures":0},indent=2))