from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from urllib.request import Request,urlopen

root=Path(__file__).parent
endpoint="https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=250"
capture=sys.argv[1]=="capture"
out=sys.argv[2]
pin="eee6c177490f992516c0577ea9282123f1490f0f1853aacf86643d891d8e9668"

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def digest(raw):
    return sha256(raw).hexdigest()

def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

def read(path,sha):
    raw=Path(path).read_bytes()
    require(digest(raw)==sha,"Pin: "+str(path))
    return json.loads(raw)

def save(path,raw):
    with path.open("xb") as f:
        f.write(raw)

plan=read(root/"protocollo.json",pin)
gaia=read("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json",plan["gaiaSha256"])
baseline=read("O:/BKL046-DECam-controllo-campo-v336/riscontro.json",plan["v336Sha256"])

def lookup(field):
    target=plan["fields"][field]
    stars={r["gaiaId"] for r in baseline["train" if field=="NGC1291" else "test"]}
    points={s["sourceId"]:s["worldDeg"] for f in gaia["fields"] if f["field"]==field for s in f["matches"]
            if s.get("strictSubset") and s["sourceId"] in stars}
    require(set(points)==stars and len(stars)==9,"Frozen coordinates")
    ra,dec=(median(p[i] for p in points.values()) for i in (0,1))
    q={"outfields":["md5sum","archive_filename","original_filename","instrument","proc_type","prod_type",
                   "ifilter","exposure","ra_center","dec_center","caldat","EXPNUM","PHOTREF","MAGZERO","MAGZPT",
                   "PHOTFLAG","PLVER","AIRMASS"],
       "search":[["instrument","decam"],["proc_type","instcal"],["prod_type","image"],
                 ["ifilter","g DECam SDSS","contains"],["PHOTREF",target],["exposure",80,100],
                 ["caldat","2012-01-01","2025-12-31"],
                 ["ra_center",round(ra-2,5),round(ra+2,5)],["dec_center",round(dec-1.15,5),round(dec+1.15,5)]]}
    request,reply=(root/f"{field}.{suffix}.json" for suffix in ("request","reply"))
    raw=encode(q)
    if capture:
        save(request,raw)
        req=Request(endpoint,data=raw,headers={"Content-Type":"application/json","User-Agent":"DigitalStarGate/BKL046"})
        with urlopen(req,timeout=22) as response:
            result=response.read(4000001)
        require(len(result)<=4000000,"Response capped")
        save(reply,result)
    require(request.read_bytes()==raw,"Query replay differs")
    answer=reply.read_bytes()
    rows=json.loads(answer)
    require(isinstance(rows,list) and 1<=len(rows)<250,"Response shape or row cap")
    require(rows[0]["PARAMETERS"]["json_payload"]==q,"Archive echo differs")
    groups={}
    for row in rows[1:]:
        require(row["PHOTREF"]==target and row["ifilter"].split()[0]=="g" and
                row["prod_type"]=="image" and row["proc_type"]=="instcal" and
                row["instrument"]=="decam" and 80<=row["exposure"]<=100,"Selection changed")
        require(isinstance(row["EXPNUM"],int),"Missing exposure identity")
        groups.setdefault(row["EXPNUM"],[]).append(row)
    usable=sorted(n for n,variants in groups.items()
                  if any(x["MAGZERO"] is not None and x["PHOTFLAG"]==0 for x in variants))
    return dict(field=field,crossedPhotref=target,cohort=len(stars),center=[ra,dec],fileRows=len(rows)-1,
                exposures=len(groups),usableExposures=usable,requestSha256=digest(raw),
                replySha256=digest(answer),candidateIds=sorted(groups))

def main():
    with ThreadPoolExecutor(max_workers=2) as pool:
        result=list(pool.map(lookup,sorted(plan["fields"])))
    raw=encode(dict(schema="BKL046_DECAM_CROSS_FIELD_REFERENCE_DISCOVERY_RESULT_V1",planSha256=pin,
               fields=result,scientificClosures=0,ccdCoverageVerified=False))
    save(Path(out),raw)
    print(raw.decode())
main()