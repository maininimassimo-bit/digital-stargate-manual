from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from runpy import run_path
import re,json,sys,time
from urllib.parse import urlencode
from urllib.error import HTTPError,URLError
from urllib.request import urlopen


PIN="0331c5fab0a95270e88cac538496358ce8f98d65f89dc8f1fbd353dcdecaf7dc"

def request(folder,base,query,offline):
    q=folder/(base+".request.json")
    response=folder/(base+".json")
    raw=(json.dumps(query,sort_keys=True,indent=2)+"\n").encode()
    if q.exists():
        if q.read_bytes()!=raw:
            raise ValueError(f"Request differs: {base}")
    else:
        if offline:
            raise FileNotFoundError(q)
        with q.open("xb") as f:
            f.write(raw)
    if response.exists():
        payload=response.read_bytes()
    else:
        if offline:
            raise FileNotFoundError(response)
        for retry in range(4):
            try:
                with urlopen("https://mast.stsci.edu/api/v0/invoke",data=urlencode({"request":raw}).encode(),timeout=35) as stream:
                    payload=stream.read(25*1024**2+1)
                break
            except (HTTPError,URLError,TimeoutError) as exc:
                if retry==3 or isinstance(exc,HTTPError) and exc.code not in (408,429,500,502,503,504):
                    raise
                time.sleep(retry+1)
    if len(payload)>25*1024**2:
        raise ValueError(f"Response exceeds the byte bound: {base}")
    result=json.loads(payload)
    if result["status"]!="COMPLETE" or result["paging"]["page"]!=query["page"]:
        raise ValueError(f"Incomplete or unexpected response: {base}")
    if not response.exists():
        with response.open("xb") as f:
            f.write(payload)
    return result

def expand(root,ids,offline):
    batch,keys=ids
    results=[]
    for page in range(1,31):
        query=dict(service="Mast.Caom.Products",params=dict(obsid=",".join(keys)),format="json",pagesize=1000,page=page)
        result=request(root,f"{batch:03d}-{page:02d}",query,offline)
        if page==1:
            count=result["paging"]["rowsFiltered"]
            pages=max(1,result["paging"]["pagesFiltered"])
        if result["paging"]["rowsFiltered"]!=count or max(1,result["paging"]["pagesFiltered"])!=pages:
            raise ValueError(f"Pagination changed: {batch}")
        results.extend(result["data"])
        if page==pages:
            break
    if page!=pages or len(results)!=count:
        raise ValueError(f"Product listing incomplete: {batch} {len(results)} != {count}")
    return results

def main():
    root,previous,out=map(Path,sys.argv[1:4])
    offline="offline" in sys.argv[4:]
    helper=previous/"analizza.py"
    program=run_path(str(helper))
    if program["sha"](helper)!="844102a3a6bca726c53e2d9b8dc06f82f0917108ac496bf0b049224011152181":
        raise ValueError("Pinned catalog helper differs")
    pre=root/"preselezione.json"
    if program["sha"](pre)!=PIN:
        raise ValueError("Pinned association selection differs")
    candidates=json.loads(pre.read_bytes())["candidates"]
    ids=sorted({str(r["obsid"]) for v in candidates.values() for r in v["parents"] if r["obs_id"].endswith("0")},key=int)
    folder=root/"risposte"
    folder.mkdir(exist_ok=True)
    batches=list(enumerate((ids[i:i+20] for i in range(0,len(ids),20)),start=1))
    products=defaultdict(set)
    counts=Counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        for values in pool.map(lambda batch:expand(folder,batch,offline),batches):
            counts["productRows"]+=len(values)
            for row in values:
                obs=row["obs_id"]
                if not re.fullmatch(r"i[a-z0-9]{7}q",obs or ""):
                    continue
                if row["dataRights"]=="PUBLIC" and row["productFilename"]==f"{obs}_flc.fits":
                    if row["dataURI"]!=f"mast:HST/product/{obs}_flc.fits":
                        raise ValueError(f"Unexpected FLC address: {obs}")
                    products[obs[:6]].add(obs)
    counts["queriedAssociationIds"]=len(ids)
    counts["distinctListedFlc"]=sum(map(len,products.values()))
    groups={}
    for key,v in candidates.items():
        seen=products[v["visit"]]
        direct={r["obs_id"] for r in v["parents"] if r["obs_id"].endswith("q")}
        union=seen|direct
        groups[key]=dict(program=v["program"],target=v["target"],visit=v["visit"],catalogParents=v["parents"],
                         listedFlc=sorted(seen),direct=sorted(direct),minimumCountReached=len(union)>=9)
    counts["candidateGroupsAtLeastNine"]=sum(g["minimumCountReached"] for g in groups.values())
    counts["exposuresToCheck"]=len({s for g in groups.values() if g["minimumCountReached"] for s in g["listedFlc"]+g["direct"]})
    program["save"](out,dict(preselectionSha256=PIN,counts=counts,groups=groups,
                             captures={p.name:program["sha"](p) for p in sorted(folder.glob("*.json"))}))
    print(json.dumps(counts,sort_keys=True),flush=True)

if __name__=="__main__":
    main()
