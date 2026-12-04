"""Reconcile ESO holdings and adjudicate the optical MAST candidate's footprint."""
import csv
from hashlib import sha256
import json
from math import cos,radians,hypot
from pathlib import Path
import sys

root,previous=map(Path,sys.argv[1:])
old_pin="428e9c2f75ec407d41c284581da7393f14422ca7846eb72b51eb648ec9366598"


def table(path,pin=None):
    raw=path.read_bytes()
    h=sha256(raw).hexdigest()
    if pin and h!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return list(csv.DictReader(raw.decode("utf-8-sig").splitlines())),h


prior,_=table(previous,old_pin)
current,eso_sha=table(root/"eso-new.csv")
mast,mast_sha=table(root/"mast-tap-both-bands.csv")
before={x["obs_publisher_did"] for x in prior}
after={x["obs_publisher_did"] for x in current}
if len(before)!=len(prior) or len(after)!=len(current) or len(current)!=20 or before!=after:
    raise ValueError("ESO holdings differ from the original 20 products")
if len(mast)!=1 or mast[0]["obs_id"]!="obb642tmq":
    raise ValueError("Optical holding differs from archive audit")

ra,dec=77.16764207754,-68.75697328359
tokens=mast[0]["s_region"].split()
if tokens[0]!="POLYGON" or len(tokens[1:])%2:
    raise ValueError("Unsupported STC-S footprint")
coords=list(zip(map(float,tokens[1::2]),map(float,tokens[2::2])))
if coords[0]!=coords[-1]:
    coords.append(coords[0])
xy=[((r-ra)*cos(radians(dec))*3600,(d-dec)*3600) for r,d in coords]
edges=list(zip(xy[:-1],xy[1:]))
area=sum(x*v-u*y for (x,y),(u,v) in edges)
inside=all((x*v-u*y)*area>=0 for (x,y),(u,v) in edges)


def distance(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0.,min(1.,-(a[0]*dx+a[1]*dy)/(dx*dx+dy*dy)))
    return hypot(a[0]+t*dx,a[1]+t*dy)


dist=min(distance(a,b) for a,b in edges)
if inside or dist<3:
    raise ValueError("MAST product needs direct slit review")

routes=json.loads((root/"riscontro-accessi.json").read_bytes())
fits_count=sum(row.get("fits") is True for row in routes.values())
if fits_count or len(routes)!=11:
    raise ValueError("Archive access conclusion changed")
report={
    "schema":"BKL046_NGC1850_617_INDEPENDENT_ARCHIVE_FOOTPRINT_V1",
    "target":{"publishedSourceId":617,"ra":ra,"dec":dec},
    "eso":{"tableSha256":eso_sha,"oldTableSha256":old_pin,"products":len(after),
           "additionalProductIds":sorted(after-before),"sameProductIds":before==after},
    "mast":{"tableSha256":mast_sha,"candidatesCoveringBothWavelengthRanges":len(mast),
            "candidate":mast[0],"targetInsideSlit":inside,
            "projectedDistanceToSlitArcseconds":dist},
    "cdsAlternativeRoutes":len(routes),"cdsFitsRetrieved":fits_count,
    "geminiCompletenessEstablished":False,"independentSpectrumVerified":False,
    "nativePixInsightRuns":0,"scientificClosures":0,
}
with (root/"riscontro-copertura.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True),file=out)
print(json.dumps(report))