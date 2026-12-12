"""Predict CFA Square samples for explicit projective direction and origin hypotheses."""
from hashlib import sha256
import itertools
import json
import math
from fractions import Fraction as Q
import struct
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

fixture, oracle, prediction, report=map(Path,sys.argv[1:])

def digest(raw):
    return sha256(raw).hexdigest()

fixture_sha="47581e2337bd18aa047e7bd95bfb796f98da930a770d426ee5e16cf005a90728"
oracle_sha="713f1271c3c56f709cc23d55b1cbe13565b8b04c39e11bc907af3e205f5687c8"
assert digest(fixture.read_bytes())==fixture_sha
raw=oracle.read_bytes()
assert digest(raw)==oracle_sha
model={"__name__":"archived_square","__file__":str(oracle)}
exec(compile(raw,str(oracle),"exec"),model)
project,inverse,clip,area=(model[key] for key in ("project","inverse","clip","area"))
ns="{http://www.pixinsight.com/xdrz}"
origins=(Q(0),Q(1,2),-Q(1,2))
axis=(16,17,23,24,28,29,30,31,34,41)
points=list(itertools.product(axis,repeat=2))

def footprints(m,shift,ox,oy):
    x,y=Q(ox,2),Q(oy,2)
    dx=dy=Q(1,2)
    ring=[(x,y),(x+dx,y),(x+dx,y+dy),(x,y+dy)]
    source=[project(m,p,shift) for p in ring]
    axes=list(zip(*source))
    candidates=[range(max(0,math.floor(min(a))),min(31,math.floor(max(a)))+1) for a in axes]
    reverse=inverse(m)
    result=[]
    for ix,iy in itertools.product(*candidates):
        poly=[project(reverse,p,shift) for p in ((ix,iy),(ix+1,iy),(ix+1,iy+1),(ix,iy+1))]
        for ax,bound,sign in ((0,x,1),(0,x+dx,-1),(1,y,1),(1,y+dy,-1)):
            poly=clip(poly,ax,bound,sign)
        overlap=area(poly) if poly else Q(0)
        if overlap:
            result.append((ix,iy,overlap))
    assert sum(a for _,_,a in result)==Q(1,4)
    return result

def decode(blob):
    assert blob[:8]==b"XISF0100"
    length,reserved=struct.unpack_from("<II",blob,8)
    assert reserved==0 and len(blob)==8192 and length<4080
    xt=ET.fromstring(blob[16:16+length]).find("{http://www.pixinsight.com/xisf}Image")
    assert xt.attrib["geometry"]=="32:32:1" and xt.attrib["location"]=="attachment:4096:4096"
    return list(map(Q,struct.unpack_from("<1024f",blob,4096)))

with zipfile.ZipFile(fixture) as z:
    names=z.namelist()
    manifest=json.loads(z.read("manifest.json"))
    assert set(names)==set(manifest)|{"manifest.json"} and len(set(names))==len(names)
    parts={}
    for name,pin in manifest.items():
        blob=z.read(name)
        assert len(blob)==pin["bytes"] and digest(blob)==pin["sha256"]
        parts[name]=blob
protocol=json.loads(parts["protocollo.json"])
assert digest(parts["protocollo.json"])=="accda5f638df397a7489a02834c982667e59ede4fe2ec3013a1f602bc8c67880"
cases=[c for c in json.loads(parts["casi.json"]) if c["kernel"]=="Square"]
assert len(cases)==24
geometry={}
predictions={}
exact_partitions=0
for case in cases:
    pattern,scene,geom=(case[key] for key in ("pattern","scene","geometry"))
    imgs=[]
    matrices=[]
    for side in case["sidecars"]:
        node=ET.fromstring(parts[side])
        cfa=node.find(ns+"CFASourceImage")
        assert cfa is not None and cfa.attrib["pattern"]==pattern
        imgs.append(decode(parts[cfa.text]))
        matrices.append(tuple(map(Q,node.findtext(ns+"AlignmentMatrix").split(","))))
    assert matrices==[tuple(map(Q,row)) for row in protocol["transforms"][geom]]
    key=f"{pattern}/{scene}/{geom}"
    predictions[key]={}
    for direction,origin in itertools.product(("stored","inverse"),origins):
        gkey=(geom,direction,origin)
        if gkey not in geometry:
            mats=matrices if direction=="stored" else [inverse(m) for m in matrices]
            geometry[gkey]=[[footprints(m,origin,x,y) for m in mats] for x,y in points]
            exact_partitions+=len(points)*len(mats)
        values=[]
        for (x,y),frames in zip(points,geometry[gkey],strict=True):
            sums={c:[Q(0),Q(0)] for c in "RGB"}
            for frame,positions in enumerate(frames):
                for ix,iy,a in positions:
                    c=pattern[2*(iy%2)+ix%2]
                    sums[c][0]+=a
                    sums[c][1]+=a*imgs[frame][32*iy+ix]
                if geom=="translation":
                    m=matrices[frame] if direction=="stored" else inverse(matrices[frame])
                    dx,dy=m[2]/m[8],m[5]/m[8]
                    assert positions==[(math.floor(Q(2*x+1,4)+dx),math.floor(Q(2*y+1,4)+dy),Q(1,4))]
            values.append([[float(a*4),float(f/a) if a else None] for a,f in sums.values()])
        label=f"{direction}:{origin}"
        predictions[key][label]=values

floors=[]
for pattern in protocol["patterns"]:
    for geom in protocol["geometricConditions"]:
        refs=predictions[f"{pattern}/flat/{geom}"]
        impulses=predictions[f"{pattern}/blueImpulse/{geom}"]
        for label, rows in refs.items():
            nblue=0
            for before,after in zip(rows,impulses[label],strict=True):
                for c,((w0,v0),(w1,v1),flat) in enumerate(zip(before,after,(.125,.25,.375),strict=True)):
                    assert w0==w1 and v0==(flat if w0 else None)
                    if c!=2:
                        assert v0==v1
                    elif w0 and v1!=v0:
                        assert v1>v0
                        nblue+=1
            assert nblue>0
        if geom=="projective":
            gradients=predictions[f"{pattern}/spatialGradient/{geom}"]
            distances=[]
            for first,second in itertools.combinations(gradients,2):
                distance=max(abs(k[1]-j[1])
                          for a,b in zip(gradients[first],gradients[second],strict=True)
                          for k,j in zip(a,b,strict=True) if k[0]>0 and j[0]>0)
                distances.append(distance)
            floor=min(distances)
            assert floor>2*protocol["controls"]["flatAbsoluteTolerance"]
            floors.append(dict(pattern=pattern,minimumPairwiseMaximumSampleDifference=floor))

samples=json.dumps(dict(coordinates=points, order="RGB", slots=["normalizedAreaSupport","sampleOrNull"],
                        predictions=predictions),sort_keys=True,separators=(",",":"),allow_nan=False).encode()
with zipfile.ZipFile(prediction,"x") as z:
    z.writestr(zipfile.ZipInfo("predictions.json",(2026,1,1,0,0,0)),samples,
               compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with zipfile.ZipFile(prediction) as z:
    assert z.read("predictions.json")==samples and z.testzip() is None
result=dict(schema="BKL046_CFA_SQUARE_FIXTURE_REFERENCE_V1",fixtureSha256=fixture_sha,oracleSha256=oracle_sha,
            predictionArchiveSha256=digest(prediction.read_bytes()),predictionPayloadSha256=digest(samples),
            geometries=2,exactPartitions=exact_partitions,points=len(points),cases=len(cases),hypotheses=6,
            projectiveDiscrimination=floors,blueIsolatedExactly=True,nativeConventionDetermined=False,
            variable15Qualified=False,nativeExecutions=0)
with report.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(result,f,sort_keys=True,indent=2,allow_nan=False)
    f.write("\n")
