from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import sys

CODE="0a621b3703d97623d195f00e4235a8eff9e1f8ef21e910b8004895886e47b603"
RESULT="d882a44a1895be9cbbeae824fa0fb2b9f1ab6b82005f2ca0aebd2a3da582d7f7"


def check(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def main(archive, photometry, deps, epsf, protocol, output):
    sys.path.insert(0,str(deps))
    import numpy as np
    settings=json.loads(protocol.read_bytes())
    original=json.loads(check(photometry/"riscontro.json",RESULT))
    source=photometry/"verifica.py"
    raw=check(source,CODE).decode()
    anchor='    fits_out[row["exposure"],tuple(row["pair"])] = calculations'
    tail='\nprint(json.dumps(dict(schema="BKL046_GO9433_PAIRED_COMPONENT_PHOTOMETRY_RESULT_V1",'
    if raw.count(anchor)!=1 or raw.count(tail)!=1:
        raise ValueError("Frozen component photometry boundary differs")
    raw=raw[:raw.index(tail)].replace(anchor,anchor+
        '\n    profile(row,regions,near_both,wings,calculations,estimate)')
    results=[]

    def profile(row,regions,union,wings,initial,estimate):
        radius=row["heldOutRegistrationP90Px"]
        if not (0<radius<.75):
            raise ValueError("Unexpected registration scale")
        item=regions[1]
        variants={}
        for support,keep in (("maskedUnion",union),("maskedWings",wings)):
            baseline=initial[support]
            ratio=baseline.get("longVsShortFluxRatioOfCompanionToPrimary")
            if ratio is None:
                variants[support]={"baselineState":"UNMEASURED"}
                continue
            short=np.asarray(baseline["short"]["fluxElectrons"])
            curves={}
            for name in ("coherent","companionOnly"):
                curves[name]=[]
                for scale in (.5,1.):
                    offsets=[scale*radius*np.asarray([np.cos(np.deg2rad(t)),np.sin(np.deg2rad(t))])
                             for t in settings["directionsDeg"]]
                    values=[]
                    for shift in offsets:
                        shifts=(shift,shift) if name=="coherent" else (np.zeros(2),shift)
                        altered=dict(item)
                        altered["centers"]=[pos+d for pos,d in zip(item["centers"],shifts,strict=True)]
                        altered["offsets"]=[(dx-d[0],dy-d[1]) for (dx,dy),d in zip(item["offsets"],shifts,strict=True)]
                        fitted=estimate(altered,keep)
                        if fitted["state"]!="MEASURED":
                            values.append(None)
                            continue
                        rates=np.asarray(fitted["fluxElectrons"])/short/34
                        values.append(float(rates[1]/rates[0]-1))
                    valid=[value for value in values if value is not None]
                    levels=[ratio,*valid]
                    envelope=[min(levels),max(levels)]
                    curves[name].append({"relativeRadius":scale,"validProbes":len(valid),
                        "envelope":envelope,"maxAbsoluteChange":max(abs(v-ratio) for v in envelope),
                        "bracketsZero":envelope[0]<=0<=envelope[1]})
            variants[support]={"baselineState":"MEASURED","baseline":ratio,"profile":curves}
        results.append({"exposure":row["exposure"],"pair":row["pair"],
                        "saturation":bool(row["primaryCoreDq"]["centerPixelBits"]&256),
                        "registrationScalePx":radius,"fits":variants})

    namespace={"__name__":"fixed_pair_registration_stress","__file__":str(source),"profile":profile}
    previous=sys.argv
    try:
        sys.argv=[str(source),str(archive),str(photometry),str(deps),str(epsf)]
        exec(compile(raw,str(source),"exec"),namespace)
    finally:
        sys.argv=previous
    if len(results)!=63 or namespace["examples"]!=original["rows"]:
        raise ValueError("Archived component photometry did not replay")
    summary={}
    for cohort,choice in (("primaryFullWell",True),("other",False)):
        section=[r for r in results if r["saturation"]==choice]
        summary[cohort]={}
        for support in ("maskedUnion","maskedWings"):
            rows=[r["fits"][support] for r in section if r["fits"][support]["baselineState"]=="MEASURED"]
            groups={}
            for name in ("coherent","companionOnly"):
                groups[name]=[]
                for i in range(2):
                    measures=[row["profile"][name][i] for row in rows]
                    groups[name].append({"measured":len(rows),
                        "validProbes":sum(m["validProbes"] for m in measures),
                        "bracketsZero":sum(m["bracketsZero"] for m in measures),
                        "p90MaxAbsoluteChange":float(np.percentile([m["maxAbsoluteChange"] for m in measures],90))})
            summary[cohort][support]=groups
    report={"rows":results,"summary":summary,"baselineMatched":True,
            "protocolSha256":sha256(protocol.read_bytes()).hexdigest(),"nativeExecutions":0,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
