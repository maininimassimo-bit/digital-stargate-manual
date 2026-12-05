import csv
from hashlib import sha256
import io
import json
from math import cos,radians
from pathlib import Path
import sys
root=Path(sys.argv[1])
raw=(root/"programma.csv").read_bytes()
rows=list(csv.DictReader(io.StringIO(raw.decode())))
if len(rows)!=26 or any(row["instrument_name"]!="MUSE" for row in rows):
    raise ValueError("Unexpected ESO query result")
anchor=(84.64284925734249,-69.10196717518609)
points=[(x/4,y/4,x*x+y*y) for x in range(-32,33) for y in range(-32,33) if x*x+y*y<=32**2]
def contains(x,y,xy):
    flag=False
    for (a,b),(c,d) in zip(xy,xy[1:]+xy[:1]):
        if (b>y)!=(d>y) and x<a+(y-b)*(c-a)/(d-b):
            flag=not flag
    return flag
def measure(ids):
    fields=(lambda k:k<=12**2,lambda k:k<=20**2,lambda k:k>=24**2)
    return [sum((x,y) in ids for x,y,k in points if filt(k))/sum(filt(k) for x,y,k in points) for filt in fields]
polygons={}
records=[]
for row in rows:
    geom,ref,*values=row["s_region"].split()
    if geom!="POLYGON" or ref!="J2000":
        raise ValueError(f"Unexpected footprint {geom} {ref}")
    sky=list(zip(*[iter(map(float,values))]*2,strict=True))
    xy=[((x-anchor[0])*3600*cos(radians(anchor[1])),(y-anchor[1])*3600) for x,y in sky]
    keep={(x,y) for x,y,_ in points if contains(x,y,xy)}
    polygons[row["dp_id"]]=keep
    record=dict(id=row["dp_id"],target=row["target_name"],time=row["t_min"],
                exposure=float(row["t_exptime"]),geometryFractions=measure(keep))
    records.append(record)
primary="ADP.2016-07-14T14:17:17.826"
pairs=[]
for row in records:
    if row["target"]=="30 Dor C":
        pa=polygons[row["id"]]
        pb=polygons[primary]
        pairs.append(dict(id=row["id"],individual=row["geometryFractions"],
                          unionWithA826=measure(pa|pb),overlapWithA826=measure(pa&pb)))
report=dict(schema="BKL046_30DOR_ESO_CUBE_GEOMETRY_V1",metadataSha256=sha256(raw).hexdigest(),
            field=anchor,regions=["r3","r5","annulus6to8"],onlyGeometry=True,
            reviewedDataset=primary,products=records,pairs=pairs,nativeExecutions=0)
(root/"geometria.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
for record in records:
    if any(record["geometryFractions"]):
        print(record)
for row in pairs:
    print(row)
