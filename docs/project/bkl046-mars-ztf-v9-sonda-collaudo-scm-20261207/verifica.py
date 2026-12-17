"""Select a unique native-coordinate convention from raw observations."""
from hashlib import sha256
import json
from math import asin,cos,isfinite,radians,sin,sqrt
from pathlib import Path

HERE=Path(__file__).parent
STATIC_SHA256="974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"
OPERATION="BKL046_MARS_ZTF_ORIENTATION_ONLY"
MODES=("direct","flipX","flipY","flipXY")
OFFSETS=(0,0.5)
FIELDS=("Orion","M20")


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def frames():
    raw=(HERE/"piano-statico.json").read_bytes()
    need(sha256(raw).hexdigest()==STATIC_SHA256,"ZTF_ORIENTATION_REFERENCE_PIN")
    return json.loads(raw)["fields"]


def pixels(x,y,width,height,mode):
    return width-1-x if "X" in mode else x, height-1-y if "Y" in mode else y


def separation(first,second):
    a,d=map(radians,first)
    b,e=map(radians,second)
    h=sin((d-e)/2)**2+cos(d)*cos(e)*sin((a-b)/2)**2
    return 2*asin(sqrt(min(1,max(0,h))))*180*3600/3.141592653589793


def verify_observations(observed,*,expected_scope,expected_pid,max_arcsec):
    need(type(observed) is dict and set(observed)=={"schema","scope","pid","fields"} and
         observed["schema"]=="BKL046_ZTF_ORIENTATION_OBSERVATIONS_V1" and observed["scope"]==expected_scope and
         expected_scope["operation"]==OPERATION and type(observed["pid"]) is int and observed["pid"]==expected_pid>0 and
         type(max_arcsec) in (int,float) and isfinite(max_arcsec) and max_arcsec>0 and
         set(observed["fields"])==set(FIELDS),"ZTF_ORIENTATION_OBSERVATION_SCOPE")
    references=frames()
    output={}
    for field in FIELDS:
        ref=references[field]["reference"]
        row=observed["fields"][field]
        need(type(row) is dict and set(row)=={"width","height","input","modes"} and
             (row["width"],row["height"])==(ref["width"],ref["height"]) and
             row["input"]=={"sha256":ref["input"]["sha256"],"byteLength":ref["input"]["byteLength"]} and
             set(row["modes"])==set(MODES),"ZTF_ORIENTATION_OBSERVATION_FIELD")
        candidates=[]
        for mode in MODES:
            samples=row["modes"][mode]
            need(type(samples) is list and len(samples)==len(ref["sentinels"]),
                 "ZTF_ORIENTATION_OBSERVATION_SAMPLES")
            drifts=[[],[]]
            matches=True
            for sample,sentinel in zip(samples,ref["sentinels"],strict=True):
                x,y,value,ra,dec=sentinel
                expected=pixels(x,y,ref["width"],ref["height"],mode)
                need(type(sample) is dict and set(sample)=={"x","y","sample","world"} and
                     (sample["x"],sample["y"])==expected and type(sample["sample"]) in (int,float) and
                     isfinite(sample["sample"]) and type(sample["world"]) is list and len(sample["world"])==2,
                     "ZTF_ORIENTATION_OBSERVATION_SAMPLE")
                matches=matches and sample["sample"]==value
                for index,world in enumerate(sample["world"]):
                    need(type(world) is list and len(world)==2 and all(type(v) in (int,float) and isfinite(v) for v in world)
                         and 0<=world[0]<360 and abs(world[1])<=90,"ZTF_ORIENTATION_OBSERVATION_WCS")
                    drifts[index].append(separation(world,(ra,dec)))
            if matches:
                candidates.extend(dict(transform=mode,pixelCenterOffset=offset,observedMaxArcsec=max(values))
                                  for offset,values in zip(OFFSETS,drifts,strict=True) if max(values)<=max_arcsec)
        need(len(candidates)==1,"ZTF_ORIENTATION_OBSERVATION_NONUNIQUE")
        output[field]=candidates[0]
    return output
