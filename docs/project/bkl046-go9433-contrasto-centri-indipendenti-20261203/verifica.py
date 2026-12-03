from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

LOCAL_SCRIPT="a256fa49eacbb628aaf9c59edf734e14456cd4ee073f787293ab613da7361c04"
LOCAL_REPORT="62a590c70ae641f78231fef21dc4193661a33b72a01485aa121a614d002a8e2b"
FIT_SCRIPT="0a621b3703d97623d195f00e4235a8eff9e1f8ef21e910b8004895886e47b603"
FIT_REPORT="d882a44a1895be9cbbeae824fa0fb2b9f1ab6b82005f2ca0aebd2a3da582d7f7"


def check(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def append_once(raw,anchor,replacement):
    if raw.count(anchor)!=1:
        raise ValueError("Frozen experiment boundary changed")
    return raw.replace(anchor,replacement)


def astrometry(root,deps,scratch):
    folder=root/"BKL046-GO9433-registrazione-locale-20261203"
    baseline=json.loads(check(folder/"riscontro.json",LOCAL_REPORT))
    source=folder/"verifica.py"
    raw=check(source,LOCAL_SCRIPT).decode()
    raw=append_once(raw,'return {"train":len(train),"heldOut":len(tests),',
                       'return {"train":len(train),"heldOut":len(tests),'
                       '"globalOffsetPx":list(map(float,median)),')
    raw=append_once(raw,'extension=ext,exactBaselineReplayed=True,**row)',
                       'extension=ext,exactBaselineReplayed=True,originalOffsetPx=legacy["translationPx"],**row)')
    namespace={"__name__":"signed_center_forecasts","__file__":str(source)}
    exec(compile(raw,str(source),"exec"),namespace)
    with tempfile.TemporaryDirectory(prefix="GO9433-forecast-",dir=scratch) as name:
        path=Path(name)/"forecast.json"
        namespace["main"](root,deps,folder/"protocollo.json",path)
        replay=json.loads(path.read_bytes())
    indexed={}
    for row in replay["rows"]:
        global_xy=row.pop("globalOffsetPx")
        original_xy=row.pop("originalOffsetPx")
        for p in row["targetPredictions"]:
            uid=(row["exposure"],tuple(p["pair"]))
            if uid in indexed:
                raise ValueError("Duplicated forecast")
            shift_g=[a-b for a,b in zip(global_xy,original_xy,strict=True)]
            shift_l=[a+b for a,b in zip(shift_g,p["globalToLocalShiftPx"],strict=True)]
            indexed[uid]={"excludedGlobal":shift_g,"local24":shift_l}
    if replay!=baseline or len(indexed)!=66:
        raise ValueError("Frozen registration forecast replay differs")
    return indexed


def refit(root,deps,epsf,forecasts):
    import numpy as np
    folder=root/"BKL046-GO9433-flusso-componenti-20261203"
    baseline=json.loads(check(folder/"riscontro.json",FIT_REPORT))
    source=folder/"verifica.py"
    raw=check(source,FIT_SCRIPT).decode()
    tail='\nprint(json.dumps(dict(schema="BKL046_GO9433_PAIRED_COMPONENT_PHOTOMETRY_RESULT_V1",'
    if raw.count(tail)!=1:
        raise ValueError("Frozen photometry archive boundary differs")
    raw=raw[:raw.index(tail)]
    anchor='    fits_out[row["exposure"],tuple(row["pair"])] = calculations'
    raw=append_once(raw,anchor,anchor+'\n    other_centres(row,regions,near_both,calculations,estimate)')
    results=[]

    def other_centres(row,regions,common,initial,estimate):
        uid=(row["exposure"],tuple(row["pair"]))
        ref=initial["maskedUnion"]
        contrast=ref.get("longVsShortFluxRatioOfCompanionToPrimary")
        if contrast is None:
            raise ValueError("Missing contrast in archived common support")
        base=regions[1]
        short=np.asarray(ref["short"]["fluxElectrons"])
        fitted={"original":{"contrastOffset":contrast}}
        for name,value in forecasts[uid].items():
            dx,dy=value
            changed=dict(base)
            changed["centers"]=[pos+[dx,dy] for pos in base["centers"]]
            changed["offsets"]=[(x-dx,y-dy) for x,y in base["offsets"]]
            outcome=estimate(changed,common)
            result={"state":outcome["state"],"shiftPx":value}
            if outcome["state"]=="MEASURED":
                scale=np.asarray(outcome["fluxElectrons"])/short/34
                result.update(contrastOffset=float(scale[1]/scale[0]-1),
                              companionOffset=float(scale[1]-1),primaryOffset=float(scale[0]-1))
            fitted[name]=result
        results.append({"exposure":row["exposure"],"pair":row["pair"],
                        "saturation":bool(row["primaryCoreDq"]["centerPixelBits"]&256),"fit":fitted})

    namespace={"__name__":"fixed_pair_prediction","__file__":str(source),"other_centres":other_centres}
    previous=sys.argv
    try:
        sys.argv=[str(source),str(root),str(folder),str(deps),str(epsf)]
        exec(compile(raw,str(source),"exec"),namespace)
    finally:
        sys.argv=previous
    if namespace["examples"]!=baseline["rows"] or len(results)!=63:
        raise ValueError("Frozen photometry did not replay")
    return results


def main(root,deps,epsf,scratch,protocol,out):
    sys.path.insert(0,str(deps))
    import numpy as np
    forecasts=astrometry(root,deps,scratch)
    rows=refit(root,deps,epsf,forecasts)
    summaries={}
    for label,flag in (("primaryFullWell",True),("other",False)):
        section=[r for r in rows if r["saturation"]==flag]
        summaries[label]={}
        for mode in ("original","excludedGlobal","local24"):
            valid=[r for r in section if "contrastOffset" in r["fit"][mode]]
            values=np.asarray([r["fit"][mode]["contrastOffset"] for r in valid])
            grouped={}
            for r in valid:
                grouped.setdefault("/".join(map(str,r["pair"])),[]).append(r["fit"][mode]["contrastOffset"])
            summaries[label][mode]={"measured":len(valid),"failed":len(section)-len(valid),
                "p90AbsoluteOffset":float(np.percentile(abs(values),90)),
                "within10Percent":int((abs(values)<=.1).sum()),
                "pairMedianOffsets":{name:float(np.median(v)) for name,v in grouped.items()},
                "improvedRelativeToOriginal":sum(abs(r["fit"][mode]["contrastOffset"])<
                                                  abs(r["fit"]["original"]["contrastOffset"]) for r in valid)}
    report={"summary":summaries,"rows":rows,"protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
            "nativeExecutions":0,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
