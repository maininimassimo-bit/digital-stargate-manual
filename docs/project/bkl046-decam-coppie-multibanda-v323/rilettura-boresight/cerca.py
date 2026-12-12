from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import statistics
import sys
from urllib.request import Request, urlopen

ROOT=Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
from astropy.coordinates import Angle
from astropy.io import fits
import astropy.units as u
SCI=Path("U:/coordinatore-r4-bkl046/BKL046-DECam-90s-FITS-v1")
API="https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=250"
FIELD_LIST=("md5sum","archive_filename","instrument","proc_type","prod_type","proposal","dateobs_center",
            "exposure","ra_center","dec_center","ifilter","release_date","caldat")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

def doc(path,pin):
    return json.loads(pinned(path,pin))

def canonical(obj):
    return (json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()

def save(path,data):
    if path.exists():
        require(path.read_bytes()==data,f"Immutable bytes differ: {path}")
    else:
        with path.open("xb") as f:
            f.write(data)

plan=doc(ROOT/"protocollo.json","709596df1a7b10b0cf31dcd7c10234c126dac245186e1df8257bf3bae2527ac0")
input=doc(Path("U:/coordinatore-r4-bkl046/BKL046-DECam-90s-FITS-v1/acquisizione-parziale.json"),plan["rInputSha256"])
ap=doc(Path("O:/BKL046-DECam-aperture-pilota-v1/riscontro.json"),plan["apertureSha256"])
gaia=doc(Path("O:/BKL046-DECam-Gaia-astrometria-v1/riscontro.json"),plan["gaiaSha256"])
mode,out=sys.argv[1:]
require(mode in ("capture","replay"),"Unknown mode")

def scan(item):
    key,visit,center=item
    row=input["visits"][visit]["sci"]["identity"]
    data=input["visits"][visit]["sci"]
    science=SCI/data["file"]
    pinned(science,data["sha256"])
    with fits.open(science,memmap=True) as f:
        h=f[0].header
        center=[float(Angle(h["TELRA"],unit=u.hourangle).degree),float(Angle(h["TELDEC"],unit=u.deg).degree)]
        proposal=h["PROPID"]
    start=datetime.fromisoformat(row["DATE-OBS"]).replace(tzinfo=timezone.utc)
    midpoint=start+timedelta(seconds=row["EXPTIME"]/2)
    lo,hi=(start+timedelta(minutes=i) for i in (-20,20))
    date_window=[str(start.date()-timedelta(days=1)),str(start.date())]
    box=[(k,round(v-1.,5),round(v+1.,5)) for k,v in zip(("ra_center","dec_center"),center,strict=True)]
    payload={"outfields":list(FIELD_LIST),"search":[["instrument","decam"],["proc_type","instcal"],
             ["proposal",proposal],["caldat",*date_window],["dateobs_center",lo.isoformat(),hi.isoformat()],*[list(a) for a in box]]}
    request,reply=ROOT/(visit+".request.json"),ROOT/(visit+".reply.json")
    raw=canonical(payload)
    if mode=="capture":
        save(request,raw)
        if not reply.exists():
            req=Request(API,data=raw,headers={"Content-Type":"application/json","User-Agent":"DigitalStarGate/BKL046"})
            with urlopen(req,timeout=55) as response:
                data=response.read(12*1024*1024+1)
                require(len(data)<=12*1024*1024,"Capped response bytes")
            save(reply,data)
    require(request.read_bytes()==raw,"Query differs")
    answer=reply.read_bytes()
    results=json.loads(answer)
    require(isinstance(results,list) and 1<=len(results)<=250 and "HEADER" in results[0],"Incomplete or capped result")
    require(results[0]["PARAMETERS"]["json_payload"]==payload,"Query echo differs")
    require(all(r["instrument"]=="decam" and r["proc_type"]=="instcal" for r in results[1:]),"Unexpected collection")
    input_ids={item["archiveMd5"] for item in input["visits"][visit].values() if isinstance(item,dict) and "archiveMd5" in item}
    require(len(input_ids)==2,"Reference SCI/DQ IDs absent")
    positive=input_ids<={r["md5sum"] for r in results[1:]}
    filters=Counter()
    groups={}
    for product in results[1:]:
        filename=PurePosixPath(product["archive_filename"]).name
        m=re.fullmatch(r"(c4d_\d{6}_\d{6})_(ooi|ood)_([a-zA-Z0-9]+)_(v[0-9]+)\.fits\.fz",filename)
        if not m or product["prod_type"] not in ("image","dqmask"):
            continue
        tag,kind,band,version=m.groups()
        require(product["prod_type"]=={"ooi":"image","ood":"dqmask"}[kind],"Unexpected archive filename")
        filters[product["ifilter"]]+=1
        if tag==visit or band=="r" or product["ifilter"]==row["FILTER"]:
            continue
        epoch=datetime.fromisoformat(product["dateobs_center"].replace("Z","+00:00"))
        delta=(epoch-midpoint).total_seconds()
        if abs(delta)>20*60:
            continue
        require(re.fullmatch(r"[a-f0-9]{32}",product["md5sum"]) is not None,"Invalid archive object ID")
        id=(tag,band,version,product["proposal"],product["dateobs_center"],product["ifilter"],product["exposure"])
        groups.setdefault(id,{}).setdefault(product["prod_type"],{})[product["md5sum"]]=product
    candidates=[]
    unmatched=[]
    for group,products in sorted(groups.items()):
        multiplicity={n:len(products.get(n,{})) for n in ("image","dqmask")}
        if set(multiplicity.values())!={1}:
            unmatched.append({"identity":group,"products":multiplicity})
            continue
        science=next(iter(products["image"].values()))
        dq=next(iter(products["dqmask"].values()))
        require(science["md5sum"]!=dq["md5sum"],"SCI and DQ objects coincide")
        epoch=datetime.fromisoformat(science["dateobs_center"].replace("Z","+00:00"))
        candidates.append({"visit":group[0],"band":group[1],"version":group[2],
                           "secondsFromRMidpoint":(epoch-midpoint).total_seconds(),"science":science,"dq":dq})
    return visit,{"field":key,"pointingSky":center,"existingReferencePairRecovered":positive,"querySha256":sha256(raw).hexdigest(),
                  "resultSha256":sha256(answer).hexdigest(),"rows":len(results)-1,"filterProductCounts":dict(filters),
                  "candidates":candidates if positive else [],"unqualifiedCandidates":candidates if not positive else [],"unmatched":unmatched}

jobs=[]
for a,b in zip(ap["fields"],gaia["fields"],strict=True):
    require(a["field"]==b["field"],"Field differs")
    pos=[m["worldDeg"] for m in b["matches"] if m.get("strictSubset")]
    xy=[statistics.median(c) for c in zip(*pos,strict=True)]
    jobs.extend((a["field"],v["visit"],xy) for v in a["visits"])
with ThreadPoolExecutor(max_workers=3) as pool:
    execution=dict(pool.map(scan,jobs))
report={"schema":plan["schema"], "visits":execution,"sciencePixelsRead":False,"scientificClosures":0}
save(ROOT/out,canonical(report))
print(json.dumps({visit:{"rows":v["rows"],"candidates":[(c["visit"],c["band"],round(c["secondsFromRMidpoint"])) for c in v["candidates"]]}
                  for visit,v in execution.items()}))
