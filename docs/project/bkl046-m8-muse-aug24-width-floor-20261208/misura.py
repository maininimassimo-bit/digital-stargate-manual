"""Measure whether the original lower width limit censored the August 24 cores."""
from hashlib import sha256
import json
from math import log,sqrt
from pathlib import Path
import sys

PIN="fe7c452833f3db0a8c3e5dad1c30d8ef8e9d80bd16c7fd336e77747467d14d9a"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime,parent,transfer,cubes,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    prior=json.loads(read(transfer/"riscontro.json",policy["transferReportSha256"]))
    base=json.loads(read(transfer/"protocollo.json",policy["transferProtocolSha256"]))
    code=read(transfer/"misura.py",policy["transferCodeSha256"]).decode()
    before={entry["sourceId"]:entry["nominal"] for entry in prior["rows"]}
    for old,new in [
        ("from seleziona import PIN,read","PIN=base_pin"),
        ('    cfg["centroidGridArcsec"]=[round(i*step,3) for i in range(-radius,radius+1)]',
         '    cfg["centroidGridArcsec"]=[round(i*step,3) for i in range(-radius,radius+1)]\n'
         '    cfg["sigmaGridArcsec"]=expanded_grid'),
        ('            a,b=profiles(anchor),profiles(shifted)','            a,b=nominal_before[sid],profiles(shifted)'),
    ]:
        assert code.count(old)==1,old
        code=code.replace(old,new)
    scope=dict(__file__=str(transfer/"misura.py"),__name__="m8_width",read=read,base_pin=policy["transferProtocolSha256"],
               expanded_grid=policy["expandedSigmaGridArcsec"],nominal_before=before)
    exec(compile(code,scope["__file__"],"exec"),scope)

    sys.path.insert(0,str(runtime))
    import numpy as np
    core_path=parent/"misura.py"
    core=dict(__name__="m8_fixed_core",__file__=str(core_path))
    exec(compile(read(core_path,base["coreCodeSha256"]),core["__file__"],"exec"),core)
    cfg=json.loads(read(parent/"protocollo.json",base["corePolicySha256"]))
    cfg["centroidGridArcsec"]=[-.15,-.075,0,.075,.15]
    cfg["sigmaGridArcsec"]=policy["expandedSigmaGridArcsec"]
    scale=.2
    field=(np.arange(71)-35)*scale
    x,y=np.meshgrid(field,field)
    sub=(np.arange(9)+.5)/9-.5
    radii=(x[...,None,None]+sub[None,None,:,None]*scale-.075)**2+(y[...,None,None]+sub[None,None,None,:]*scale+.075)**2
    synthetic=[]
    for expected in policy["syntheticSigmaArcsec"]:
        data=1.5+.13*x-.18*y+.06*np.sin(15*x+3*y)+24*np.exp(-.5*radii/expected**2).mean(axis=(-2,-1))
        fit=core["measure"](np,data,np.ones_like(data,dtype=bool),(35,35),scale,cfg)
        measured=fit["gaussianFwhmArcsec"]/sqrt(8*log(2))
        assert fit["status"]=="EVALUATED" and abs(measured-expected)<=policy["syntheticRecoveryToleranceSigmaArcsec"]
        synthetic.append(dict(inputSigmaArcsec=expected,recoveredSigmaArcsec=measured,fit=fit))

    draft=output.with_suffix(".raw.json")
    scope["main"](runtime,parent,cubes,draft)
    after=json.loads(draft.read_bytes())
    assert after["testedSources"]==prior["testedSources"]==len(before)
    assert prior["fixedEastNorthArcsec"]==after["fixedEastNorthArcsec"]
    assert [r["sourceId"] for r in prior["rows"]]==[r["sourceId"] for r in after["rows"]]
    result=dict(after,schema="BKL046_M8_MUSE_WIDTH_FLOOR_DIAGNOSTIC_V1",protocolSha256=PIN,synthetic=synthetic,
                previousShifted=[dict(sourceId=row["sourceId"],profiles=row["shifted"]) for row in prior["rows"]],
                expandedSigmaGridArcsec=policy["expandedSigmaGridArcsec"],sameHeldSources=True,
                priorWidthThresholdRelaxed=True)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))