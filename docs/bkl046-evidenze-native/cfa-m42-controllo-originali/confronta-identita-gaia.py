"""Adjudicate previous feature pairs against the independent Gaia identities."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
from math import hypot
import sys

root=Path(sys.argv[1])


def load(name, pin=None):
    raw=(root/name).read_bytes()
    actual=sha256(raw).hexdigest()
    if pin and actual!=pin:
        raise ValueError(f"Pin differs: {name}")
    return json.loads(raw),actual


old,old_pin=load("riscontro-stelle-ripartite.json",
                 "5c5018331e7cb353ce4d1155b103b8d46c27d67dca4b93550af9916a74d8d9d3")
gaia,gaia_pin=load("riscontro-gaia-dr3-avanzato.json")
base,_=load("riscontro-gaia-dr3.json")
for original,repeat in zip(base["results"],gaia["results"],strict=True):
    reduced=[{key:value for key,value in m.items() if key!="xyGreen"} for m in repeat["matches"]]
    if repeat["name"]!=original["name"] or reduced!=original["matches"]:
        raise ValueError("Detector-coordinate extension changed the Gaia result")
if old["manifestSha256"]!=gaia["manifestSha256"]:
    raise ValueError("Different capture population")


def anchor(x,y,stars,radius):
    nearby=[m["sourceId"] for m in stars if hypot(x-m["xyGreen"][0],y-m["xyGreen"][1])<=radius]
    return nearby[0] if len(nearby)==1 else None


ref=gaia["results"][0]["matches"]
result={}
for radius in (.75,1.25,2.0):
    totals=Counter()
    for before,after in list(zip(old["results"],gaia["results"],strict=True))[1:]:
        if before["name"]!=after["name"]:
            raise ValueError("Unpaired source frame")
        for x,y,tx,ty,_,iy,ix in before["matchedCoordinatesGreenXY"]:
            if (iy+ix)%2==0:
                continue
            one=anchor(x,y,ref,radius)
            other=anchor(tx,ty,after["matches"],radius)
            if one is None and other is None:
                totals["neitherIdentified"]+=1
            elif one is None or other is None:
                totals["oneIdentified"]+=1
            elif one==other:
                totals["sameGaiaId"]+=1
            else:
                totals["differentGaiaIds"]+=1
    result[str(radius)]={k:totals[k] for k in ("neitherIdentified","oneIdentified","sameGaiaId","differentGaiaIds")}

common=set.intersection(*(set(m["sourceId"] for m in row["matches"]) for row in gaia["results"]))
report={
    "schema":"BKL046_M42_GAIA_DR3_PAIR_IDENTITY_AUDIT_V1",
    "previousPairReceiptSha256":old_pin,"gaiaReceiptSha256":gaia_pin,
    "cameraFrames":len(gaia["results"]),"gaiaCommonAcrossFrames":len(common),
    "gaiaHoldoutUniqueMatchRange":[min(r["uniqueNear"] for r in gaia["results"]),
                                  max(r["uniqueNear"] for r in gaia["results"])],
    "gaiaHoldoutSpatialCellRange":[min(r["holdoutCells"] for r in gaia["results"]),
                                  max(r["holdoutCells"] for r in gaia["results"])],
    "gaiaResidualP90SensorPxRange":[min(r["residualP90SensorPx"] for r in gaia["results"]),
                                  max(r["residualP90SensorPx"] for r in gaia["results"])],
    "largestNegativeCount":max(max(r["negativeShiftMatches"]) for r in gaia["results"]),
    "identityByRadiusGreenGridPx":result,
}
with (root/"riscontro-incrocio-identita-gaia.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True),file=out)
print(json.dumps(report))