from collections import Counter,defaultdict
import hashlib
import io
from itertools import combinations
import json
import math
from pathlib import Path
import re
import sys
import warnings

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits
import numpy as np


def pinned(path,expected):
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=expected:
        raise ValueError(f"Changed source {path.name}")
    return b


def polygon(s):
    if not s.startswith("POLYGON ") or s.count("POLYGON")!=1:
        raise ValueError("Footprint cannot be interpreted")
    x=[float(v) for v in s[8:].split()]
    if len(x)<6 or len(x)%2:
        raise ValueError("Invalid footprint")
    return np.array(x).reshape(-1,2)


def contains(vertices,x,y):
    a=np.zeros(x.shape,dtype=bool)
    for (xa,ya),(xb,yb) in zip(vertices,np.roll(vertices,-1,axis=0),strict=True):
        if ya!=yb:
            a^=((ya>y)!=(yb>y))&(x<xa+(xb-xa)*(y-ya)/(yb-ya))
    return a


def overlap(a,b,step):
    a,b=polygon(a),polygon(b)
    origin=a[0]
    scale=np.array([math.cos(math.radians(origin[1])),1])*3600
    a,b=(a-origin)*scale,(b-origin)*scale
    bounds=np.concatenate((a,b))
    lo,hi=np.floor(bounds.min(axis=0)),np.ceil(bounds.max(axis=0))
    x,y=np.meshgrid(*(np.arange(l+step/2,h,step) for l,h in zip(lo,hi,strict=True)))
    if x.size>5000000:
        raise ValueError("Excessive footprint grid")
    i,j=contains(a,x,y),contains(b,x,y)
    union=int((i|j).sum()); both=int((i&j).sum())
    return dict(intersectionCells=both,unionCells=union,
                fractionOfSmallerFootprint=both/min(int(i.sum()),int(j.sum())),intersectionOverUnion=both/union)


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    inp={n:json.loads(pinned(root/n,h)) for n,h in cfg["pins"].items()}
    for name in ("mast.json","products.json"):
        m=inp[name]
        if m["status"]!="COMPLETE" or m["paging"]["rowsFiltered"]!=len(m["data"]):
            raise ValueError("Incomplete MAST result")
    assoc={str(r["obsid"]):r for r in inp["mast.json"]["data"] if r["target_name"] in cfg["targets"]
           and r["dataRights"]=="PUBLIC" and re.fullmatch(r"j[a-z0-9]{8}",r["obs_id"])}
    roster={p["productFilename"]:assoc[str(p["parent_obsid"])] for p in inp["products.json"]["data"]
            if str(p["parent_obsid"]) in assoc and p["dataRights"]=="PUBLIC" and p["productSubGroupDescription"]=="FLC"
            and re.fullmatch(r"j[a-z0-9]{8}_flc\.fits",p["productFilename"])}
    records=inp["manifest.json"]
    if (len(assoc)!=cfg["expectedAssociations"] or len(roster)!=cfg["expectedFrames"] or
        len(records)!=len(roster) or set(roster)!={r["file"] for r in records}):
        raise ValueError("Unexpected exposure roster")
    groups=defaultdict(list)
    for row in records:
        reference=roster[row["file"]]
        b=pinned(root/"headers"/(row["root"]+".bin"),row["sha256"])
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message="File may have been truncated.*")
            h=fits.getheader(io.BytesIO(b),ext=0)
        if (h["ROOTNAME"]!=row["root"] or h["PROPOSID"]!=10775 or h["CCDGAIN"]!=2 or h["SUBARRAY"]
            or h["EXPTIME"]!=row["seconds"] or h["PA_V3"]!=row["orientation"]
            or h["EXPSTART"]!=row["mjd"] or reference["obs_id"]!=row["association"]):
            raise ValueError(f"Exposure header identity changed {row['root']}")
        groups[row["association"]].append(row)
    visits=[]
    for key,rr in sorted(groups.items()):
        positive=sorted((r for r in rr if r["seconds"]>0),key=lambda x:(x["seconds"],x["mjd"],x["root"]))
        short=positive[0]
        durations=Counter(v["seconds"] for v in rr)
        longer=[r["root"] for r in positive if r["seconds"]/short["seconds"]>=cfg["minimumLongToShortRatio"]]
        visits.append(dict(target=rr[0]["target"],association=key,short=short,
                           validLongRoots=longer,durations={str(k):v for k,v in sorted(durations.items())}))
    by_assoc={v["obs_id"]:v for v in assoc.values()}
    candidates=[]
    for a,b in combinations(visits,2):
        if a["target"]!=b["target"]:
            continue
        i,j=a["short"],b["short"]
        days=abs(i["mjd"]-j["mjd"])
        roll=abs((i["orientation"]-j["orientation"]+180)%360-180)
        sampled=overlap(by_assoc[a["association"]]["s_region"],by_assoc[b["association"]]["s_region"],cfg["gridArcsec"])
        merits=(i["seconds"]<=cfg["maximumLongShortSeconds"] and i["seconds"]==j["seconds"]
                 and bool(a["validLongRoots"] or b["validLongRoots"])
                 and sampled["fractionOfSmallerFootprint"]>=cfg["minimumCommonFootprintFraction"])
        candidates.append(dict(target=a["target"],associations=[a["association"],b["association"]],
                               shortRoots=[i["root"],j["root"]],elapsedDays=days,rollDifferenceDeg=roll,
                               sampledAssociationOverlap=sampled,passesMetadataScreen=merits))
    candidates.sort(key=lambda x:(not x["passesMetadataScreen"],x["elapsedDays"]))
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),visits=visits,
                       pairs=candidates,qualifiedShortPixels=0,scientificClosures=0,nativeExecutions=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
