"""Compare FLC-ERR and unit-variance drizzle simulations with identical draws."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

null,previous,matched,baseline,plan,runtime,engine,archive,output=map(Path,sys.argv[1:])
pins={
    "misura.py":"2c425ccf32033e1d36bbae469e8aa0eec1f789036a38e39cd57f9cb9a65e2ebe",
    "riscontro.json":"8601d3f317a1a9ac2cab1ac0654049f6cabbc7ee006b10b3154f70cec8d2c939",
}


def pinned(name):
    raw=(null/name).read_bytes()
    if sha256(raw).hexdigest()!=pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def exact_replace(source, token, replacement):
    if source.count(token)!=1:
        raise ValueError("Frozen instrumentation point differs")
    return source.replace(token,replacement)


def instrument_loader(source):
    return exact_replace(source,nested,nested+"\nsource=exact_replace(source,stamp,stamp+err_code)")


original=json.loads(pinned("riscontro.json"))
program=pinned("misura.py").decode()
# Instrument the pinned FLC loader only after that loader's own source check.
stamp='weights=usable.astype("float32"),sky=np.stack([east.arcsec,north.arcsec],axis=-1),center=center)'
err_code="""
            err=hd["ERR",scan["chip"]]
            if err.header["BUNIT"].strip().upper()!="ELECTRONS":
                raise ValueError("Unexpected ERR units")
            error=np.asarray(err.section[index],dtype=np.float64)*err.header.get("BSCALE",1)+err.header.get("BZERO",0)
            sigma=error/stamp[name]["exposure"]
            if sigma.shape!=value.shape or not np.all(np.isfinite(sigma[usable])&(sigma[usable]>0)):
                raise ValueError("Missing or nonpositive ERR on frozen DQ support")
            stamp[name]["rateSigma"]=np.where(usable,sigma,1.)"""
nested='source=read(driver,plan["baselineDriverSha256"]).decode("ascii")'
previous_fragment='source=read(previous/"misura.py","driver").decode()'
program=exact_replace(program,previous_fragment,
                      previous_fragment+'\nsource=instrument_loader(source)')
program=exact_replace(program,'{"__file__":str(previous/"misura.py"),"compare":compare}',
                      '{"__file__":str(previous/"misura.py"),"compare":compare,'
                      '"exact_replace":exact_replace,"stamp":stamp,"err_code":err_code}')
program=exact_replace(program,'counts=(frame["exposure"]*unit_rate).astype("float32")',
                      'counts=(frame["exposure"]*frame["rateSigma"]*unit_rate).astype("float32")')
scope=dict(__file__=str(null/"misura.py"),exact_replace=exact_replace,instrument_loader=instrument_loader,stamp=stamp,err_code=err_code)
args=sys.argv
with TemporaryDirectory(dir=output.parent) as temp:
    generated=Path(temp)/"err.json"
    try:
        sys.argv=[str(null/"misura.py"),*(str(value) for value in (previous,matched,baseline,plan,runtime,engine,archive,generated))]
        exec(compile(program,str(null/"misura.py"),"exec"),scope)
    finally:
        sys.argv=args
    err=json.loads(generated.read_bytes())

if len(original["cases"])!=len(err["cases"]) or len(err["cases"])!=24:
    raise ValueError("Frozen simulation roster differs")
comparison={}
for unit,propagated in zip(original["cases"],err["cases"],strict=True):
    identity=("source","filter","visit","pair","scaleArcsec","seed","sharedPixels")
    if any(unit[key]!=propagated[key] for key in identity):
        raise ValueError("Frozen simulation context differs")
    for lag,x in unit["lags"].items():
        y=propagated["lags"][lag]
        if x["observedDelta"]!=y["observedDelta"] or len(x["drawDeltas"])!=len(y["drawDeltas"]) or len(y["drawDeltas"])!=128:
            raise ValueError("Frozen observed or simulated endpoint differs")
        key=f"{unit['scaleArcsec']}/{lag}"
        comparison.setdefault(key,[]).append((x,y))

summary={}
for key,values in comparison.items():
    pairs=[median(b-a for a,b in zip(x["drawDeltas"],y["drawDeltas"],strict=True)) for x,y in values]
    summary[key]=dict(n=len(values),unitWithin=sum(x["observedWithin"] for x,_ in values),
        errWithin=sum(y["observedWithin"] for _,y in values),
        errBelow=sum(y["observedDelta"]<y["p05"] for _,y in values),
        errAbove=sum(y["observedDelta"]>y["p95"] for _,y in values),
        errMedianOfMedians=median(y["median"] for _,y in values),
        medianPairedShift=median(pairs),pairedShiftRange=[min(pairs),max(pairs)])
report=dict(schema="BKL046_N11B_DRIZZLE_ERR_INPUT_NOISE_V1",pins=pins,summary=summary,
            cases=err["cases"],simulationsPerContext=128,uniqueExposurePairs=4,
            simulationSeedPreserved=True,priorEmpiricalByteReproduced=err["priorByteReproduced"],
            fixedDqAndOutputSupport=True,inputCovarianceAssumption="independent with per-pixel FLC ERR",
            physicalDetectorCalibrated=False,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")