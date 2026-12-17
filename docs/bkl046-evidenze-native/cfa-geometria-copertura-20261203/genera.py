import hashlib
import itertools
import json
from pathlib import Path
import sys
import zipfile


GENERATOR = "73c32c79e71f130b7659f116415bf645615de509b8f2c64b3cd367dd10766e9a"
POINTS = ((7,8),(10,9),(13,14),(15,12),(18,21),(20,17),(23,19),(24,24))
PATTERN = "RGGB"
PHASES = tuple(itertools.product((1,3,5,7), repeat=2))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def value(x,y,color):
    number = "RGB".index(color)
    return (35 + (23*x+61*y+11*x*y+17*x*x+5*y*y+79*number)%181)/256


def predict(points, *, transpose, flip_x, flip_y, sx, sy):
    predictions=[]
    for px,py in points:
        x,y=(py,px) if transpose else (px,py)
        if flip_x:
            x=31-x
        if flip_y:
            y=31-y
        channels={key:[] for key in "RGB"}
        for dx,dy in PHASES:
            nx=2*x-1-sx*dx
            ny=2*y-1-sy*dy
            if nx%4 or ny%4:
                continue
            det_x,det_y=nx//4,ny//4
            if not (0<=det_x<16 and 0<=det_y<16):
                continue
            band=PATTERN[(det_y%2)*2+det_x%2]
            channels[band].append(value(det_x,det_y,band))
        if [len(v) for v in channels.values()]!=[1,2,1]:
            raise ValueError("Sampling point lacks full RGB coverage")
        predictions.extend(sum(v)/len(v) for v in channels.values())
    return predictions


def main():
    directory, generator = map(Path,sys.argv[1:])
    raw=generator.read_bytes()
    if sha(raw)!=GENERATOR:
        raise ValueError("Frozen FITS/XDRZ writer changed")
    helpers={"__name__":"pinned_cfa_input_generator"}
    exec(compile(raw,str(generator),"exec"),helpers)
    hypotheses=[]
    for t,fx,fy,sx,sy in itertools.product((False,True),(False,True),(False,True),(1,-1),(1,-1)):
        settings=dict(transpose=t,flip_x=fx,flip_y=fy,sx=sx,sy=sy)
        hypotheses.append(dict(**settings,values=predict(POINTS,**settings)))
    max_differences=[max(abs(a-b) for a,b in zip(u["values"],v["values"],strict=True))
                     for u,v in itertools.combinations(hypotheses,2)]
    minimum=min(max_differences)
    if minimum<=.02:
        raise ValueError("Geometry hypotheses too close")
    frozen=dict(schema="BKL046_CFA_GEOMETRY_PROBE_V1",points=POINTS,hypotheses=hypotheses,
                minPairSeparation=minimum,absoluteTolerance=1e-6,
                expectedAfterQualification=dict(transpose=False,flip_x=False,flip_y=False,sx=1,sy=1))
    candidates={}
    for i,(dx,dy) in enumerate(PHASES):
        stem=f"frame-{i:02d}"
        fine=[value(x,y,PATTERN[(y%2)*2+x%2]) for y,x in itertools.product(range(16),repeat=2)]
        rgb=[[value(x,y,c) for y,x in itertools.product(range(16),repeat=2)] for c in "RGB"]
        candidates[stem+"-rgb.fits"]=helpers["fits"](rgb)
        candidates[stem+"-cfa.fits"]=helpers["fits"]([fine],PATTERN)
        candidates[stem+".xdrz"]=helpers["sidecar"](stem,PATTERN,dx,dy,1)

    frozen_raw=(json.dumps(frozen,indent=2,allow_nan=False)+"\n").encode()
    candidates["geometry.json"]=frozen_raw
    manifest={"files":{name:sha(content) for name,content in sorted(candidates.items())},
              "nativeExecutions":0,"sidecarPaths":"relative"}
    candidates["manifest.json"]=(json.dumps(manifest,indent=2)+"\n").encode()
    output=directory/"geometria.zip"
    with zipfile.ZipFile(output,"x") as archive:
        for name,data in sorted(candidates.items()):
            info=zipfile.ZipInfo(name,(2026,12,3,0,0,0))
            archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(output) as archive:
        if sorted(archive.namelist())!=sorted(candidates):
            raise ValueError("Archive inventory differs")
        for name,pin in manifest["files"].items():
            if sha(archive.read(name))!=pin:
                raise ValueError("Archive member differs")
    report=dict(archiveSha256=sha(output.read_bytes()),hypotheses=len(hypotheses),comparedPairs=len(max_differences),
                minPairSeparation=minimum,points=len(POINTS),nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main()
