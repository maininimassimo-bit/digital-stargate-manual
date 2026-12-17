"""Integration controls for recomputing covariance from the original XISF pixel stream."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys
import tempfile

import verifica as v

ROOT=Path(__file__).parent.parent
fixture=runpy.run_path(str(ROOT/"BKL051-F06-rilettura-originali-dose-20261206/collauda.py"))["fixture"]


def exact(a,b,scale,h=3,w=4):
    z=[[F(a[h0*w+x])-scale*b[h0*w+x] for x in range(w)] for h0 in range(h)]
    grand=sum(map(sum,z))/(w*h)
    row=[sum(r)/w for r in z]
    col=[sum(z[y][x] for y in range(h))/h for x in range(w)]
    z=[[z[y][x]-row[y]-col[x]+grand for x in range(w)] for y in range(h)]
    var=sum(x*x for r in z for x in r)/(h*w)
    result={}
    for name,key in v.LAGS.items():
        dy,dx=map(int,key.split(","))
        prediction=(F(-1,h-1) if dy else 1)*(F(-1,w-1) if dx else 1)
        result[name]=sum(z[y][x]*z[y+dy][x+dx] for y in range(h-dy) for x in range(w-dx))/((h-dy)*(w-dx))-prediction*var
    return result


def revise_pixel_values(root,cov,timing,inventory,old,counts):
    entry,=(r for r in inventory["originals"] if r["sha256"]==old)
    path=root/entry["name"]
    data=path.read_bytes()[:-24]+struct.pack("<12H",*counts)
    path.write_bytes(data)
    new=sha256(data).hexdigest()
    entry["sha256"]=new
    for s in cov["sessions"]:
        for p in s["flatPairs"]+s["darkPairs"]:
            p["frames"]=[new if h==old else h for h in p["frames"]]
    for s in timing["sessions"]:
        for p in s["pairs"]:
            for f in p["frames"]:
                if f["sha256"]==old:
                    f["sha256"]=new


def run(root,np):
    cov,timing,inventory=fixture(root)
    a=[9,14,16,19,14,10,20,13,16,24,17,18]
    b=[12,10,11,14,16,15,12,17,12,19,11,13]
    dark=cov["sessions"][0]["darkPairs"][0]["frames"][:]
    flat=cov["sessions"][0]["flatPairs"][0]["frames"][:]
    for pair in (dark,flat):
        revise_pixel_values(root,cov,timing,inventory,pair[0],a)
        revise_pixel_values(root,cov,timing,inventory,pair[1],b)
    report=v.recalculate(root,inventory,cov,timing,np)
    assert report["originalCount"]==32 and len(report["rows"])==16
    references={}
    for kind,scale in (("dark",F(1)),("flat",F(sum(a),sum(b)))):
        row,=[r for r in report["rows"] if (r["visit"],r["kind"],r["ordinal"])==(1,kind,1)]
        assert F(row["normalizationScaleExact"])==scale
        expected=exact(a,b,scale)
        for key,number in expected.items():
            assert abs(float(number)-row["lagPointCovarianceADU2"][key])<1e-12
        references[kind]={k:str(x) for k,x in expected.items()}
    discordances=report["suppliedPointIntervalDiscordances"]
    assert any(d["kind"]=="flat" and d["ordinal"]==1 and "scale" in d["fields"] for d in discordances)
    assert any(d["kind"]=="dark" and d["ordinal"]==1 and "horizontal1" in d["fields"] for d in discordances)
    # Verify a source payload swap is rejected rather than regenerated.
    file=root/inventory["originals"][-1]["name"]
    raw=file.read_bytes()
    file.write_bytes(raw[:-1]+bytes([1-raw[-1]]))
    try:
        v.recalculate(root,inventory,cov,timing,np)
    except ValueError as exc:
        assert str(exc)=="ORIGINAL_STREAM_DIFFERS"
    else:
        raise AssertionError("altered original was accepted")
    return {"schema":"BKL051_F06_EQUAL_DURATION_LAG_DOSE_PIXEL_FIXTURE_V1",
            "sourceFixturesSynthetic":True,"computedPairs":len(report["rows"]),"originals":report["originalCount"],
            "exactReferenceADU2":references,"allSixPointEstimatesMatchExactRationalOracle":True,
            "suppliedIntervalDiscordancesDetected":len(discordances),"modifiedXisfPayloadRejected":True,
            "physicalGainQualified":False,"admissionRequested":False,"scientificClosure":False}


if __name__=="__main__":
    sys.path.insert(0,sys.argv[1])
    import numpy as np
    with tempfile.TemporaryDirectory() as temp:
        result=run(Path(temp),np)
    with Path(sys.argv[2]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
