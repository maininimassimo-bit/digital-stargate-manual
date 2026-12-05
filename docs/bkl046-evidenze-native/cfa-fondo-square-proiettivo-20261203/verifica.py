"""Use exact rational Square footprints to probe CFA support and spatial correction."""
import hashlib
import itertools
import json
import math
from fractions import Fraction as Q
from pathlib import Path
import sys

parent, protocol_path, output = map(Path, sys.argv[1:])
p=json.loads(protocol_path.read_bytes())

def read(path, digest):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    return raw

src=parent/"oracolo.py"
scope={"__name__":"archived_square_oracle","__file__":str(src)}
exec(compile(read(src,p["oracleSource"]),str(src),"exec"),scope)
old=json.loads(read(parent/"protocollo.json",p["originalProtocol"]))
inverse,project,corners,clip,area=(scope[k] for k in ("inverse","project","corners","clip","area"))
encoded={**old["matrices"],"projectivePlusOffset":p["identities"]["projectivePlusOffset"]}
matrices=[tuple(map(Q,encoded[k])) for k in p["identities"]["phases"]]
gains=list(map(Q,p["exposureGains"]))
weights=list(map(Q,p["exposureWeights"]))
width=Q(p["outputPixelWidth"])
half=width/2
positions=[(Q(x)*width+5,Q(y)*width+5)
           for x,y in itertools.product(p["outputCenters"],repeat=2)]

def coefficients(m, center):
    x,y=center
    outline=[(x+u*half,y+v*half) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
    passed=[project(m,point,Q(0)) for point in outline]
    reverse=inverse(m)
    axes=list(zip(*passed))
    bounds=[range(math.floor(min(axis)+Q(1,2)),math.floor(max(axis)+Q(1,2))+1) for axis in axes]
    found={}
    for ix,iy in itertools.product(*bounds):
        assert 0<=ix<32 and 0<=iy<32
        poly=[project(reverse,pt,Q(0)) for pt in corners(ix,iy)]
        for ax,lim,sgn in ((0,x-half,1),(0,x+half,-1),(1,y-half,1),(1,y+half,-1)):
            poly=clip(poly,ax,lim,sgn)
        a=area(poly) if poly else Q(0)
        if a:
            found[ix,iy]=a
    assert sum(found.values())==width**2
    return found

def background(frame,x,y):
    return Q(frame+2,64)+Q(1+frame,521)*x-Q(3-frame,617)*y

def truth(ch,x,y):
    return Q("0.12")+Q("0.02")*"RGB".index(ch)+(x-11)**2/2467+(y-11)**2/3599

def var_raw(frame,ix,iy):
    return Q(2+frame+(ix+iy)%3,65536)

footprints=[dict() for _ in positions]
for index,center in enumerate(positions):
    for frame,m in enumerate(matrices):
        for (ix,iy),area_fraction in coefficients(m,center).items():
            footprints[index][frame,ix,iy]=weights[frame]*area_fraction

rows=[]
for pattern in p["patterns"]:
    for ch in "RGB":
        response=[]
        raw_errors=[]
        center_errors=[]
        retained=[]
        for index,(point,footprint) in enumerate(zip(positions,footprints,strict=True)):
            sub={key:w for key,w in footprint.items() if pattern[(key[2]%2)*2+key[1]%2]==ch}
            norm=sum(sub.values())
            if not norm:
                continue
            fixed={key:w/norm for key,w in sub.items()}
            corrected=Q(0)
            expected=Q(0)
            raw=Q(0)
            approximation=Q(0)
            for (f,ix,iy),w in fixed.items():
                px,py=project(inverse(matrices[f]),(ix,iy),Q(0))
                sample=truth(ch,px,py)
                pedestal=background(f,ix,iy)
                observed=gains[f]*sample+pedestal
                expected+=w*sample
                raw+=w*observed/gains[f]
                corrected+=w*(observed-pedestal)/gains[f]
                sx,sy=project(matrices[f],point,Q(0))
                approximation+=w*(observed-background(f,sx,sy))/gains[f]
            assert corrected==expected
            retained.append(index)
            response.append({key:w/gains[key[0]] for key,w in fixed.items()})
            raw_errors.append(raw-expected)
            center_errors.append(approximation-expected)
        assert response
        diagonal=sum(sum(w*w*var_raw(*key) for key,w in f.items()) for f in response)
        joint={}
        for f in response:
            for key,w in f.items():
                joint[key]=joint.get(key,Q(0))+w
        aperture=sum(w*w*var_raw(*key) for key,w in joint.items())
        assert aperture>=diagonal>0
        rows.append(dict(pattern=pattern,channel=ch,covered=len(retained),available=len(positions),
                         missing=sorted(set(range(len(positions)))-set(retained)),
                         maxAbsRawError=float(max(map(abs,raw_errors))),
                         maxAbsCenterSubtractionError=float(max(map(abs,center_errors))),
                         correctedError=0,apertureVarianceFullToDiagonal=float(aperture/diagonal)))

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema=p["schema"],rows=rows,protocolSha256=hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
                   exactAreaChecks=len(positions)*len(matrices),squareOnly=True,variable15Qualified=False,
                   empiricalNoiseQualified=False,nativeExecutions=0),
              stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
