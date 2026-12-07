"""Hold each M20 night out of a donor-night background reference."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


ENGINE="BKL046-ZTF-M20-Fondo-Diffuso-Maschera-Nota-20261207"
PINS={
    "controlla.py":"abca8b703840e4f8e58ad4b22143781f8f101aadcef0a8df07162067dd60cb8f",
    "riscontro.json":"a842033ce40af3c3be9a6e0905381f5621744b999e5992ee7e8587167783eb03",
}
SITE='                        rows.append(dict(mode=mode,case=pattern,amplitude=amplitude,night=visit[0],'
CAPTURE='                        held_donors(np,residual,design,original,hold,aperture,zero,masks,total,scores,size,mode,key)\n'


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[path.name],"SOURCE_PIN:"+path.name)
    return raw


def compare(root,work):
    reference=json.loads(pinned(root/ENGINE/"riscontro.json"))
    need(reference["maskUsesKnownInjection"] and not reference["productionRuleQualified"],"MASK_SCOPE")
    script=root/ENGINE/"controlla.py"
    source=pinned(script).decode("utf-8-sig")
    need(source.count(SITE)==1,"CONTROL_SITE")
    detailed=[]

    def held_donors(np,residual,design,original,hold,aperture,zero,masks,total,scores,size,mode,key):
        other=[index for index in range(len(original)) if index!=hold]
        need(len(other)==3,"TRAINING_SCOPE")
        donors=original[other]
        map_by_rule={"median":np.median(donors,axis=0),"mean":np.mean(donors,axis=0)}
        measured={}
        for rule,model in map_by_rule.items():
            differential=original[hold]-model
            baseline=residual(differential,design,zero)
            measured[rule]={}
            for name,mask in masks.items():
                masked=residual(differential,design,mask)
                need(masked is not None and baseline is not None,"TRAINING_SUPPORT")
                offset=float((masked-baseline)[aperture].sum())/total
                masked_template=residual(model,design,mask)
                unmasked_template=residual(model,design,zero)
                term=float((masked_template-unmasked_template)[aperture].sum())/total
                previous=scores[name]
                need(abs(offset+term-previous["offsetFromUnmasked"])<1e-10,"OFFSET_DECOMPOSITION")
                measured[rule][name]=dict(offset=offset,templateTerm=term,previousOffset=previous["offsetFromUnmasked"],
                    recoveredSignal=previous["recoveredSignal"],
                    stable=abs(offset)<=.05,previousStable=abs(previous["offsetFromUnmasked"])<=.05,
                    recoveredAndStable=previous["recoveredSignal"] and abs(offset)<=.05)
        detailed.append(dict(size=size,mode=mode,key=key,models=measured))

    namespace={"__name__":"m20_donor_reference","held_donors":held_donors}
    exec(compile(source.replace(SITE,CAPTURE+SITE),str(script),"exec"),namespace)
    original=namespace["main"](root,work)
    need(original==reference,"UNCHANGED_KNOWN_MASK_REPLAY")
    summary={}
    for size,report in reference["samples"].items():
        summary[size]={}
        for mode in ("ellipse30","ellipse120","circle"):
            rows=[row for row in detailed if str(row["size"])==size and row["mode"]==mode]
            need(len(rows)==report["sharedCases"],"DONOR_REPORT_ROSTER")
            summary[size][mode]={}
            for rule in ("median","mean"):
                variants={}
                for mask in ("apertureOnly","threeSigma"):
                    observations=[row["models"][rule][mask] for row in rows]
                    variants[mask]=dict(paired=len(rows),
                        medianAbsoluteOffset=median(abs(record["offset"]) for record in observations),
                        previousMedianAbsoluteOffset=median(abs(record["previousOffset"]) for record in observations),
                        offsetImproved=sum(abs(record["offset"])<abs(record["previousOffset"])-1e-12
                                           for record in observations),
                        stable=sum(record["stable"] for record in observations),
                        previouslyStable=sum(record["previousStable"] for record in observations),
                        joint=sum(record["recoveredAndStable"] for record in observations))
                summary[size][mode][rule]=variants
    return dict(schema="BKL046_M20_DIFFUSE_OTHER_NIGHT_BACKGROUND_REFERENCE_V1",pins=PINS,
                originalKnownMaskReplayed=True,oneNightHeldOut=True,donorsUnscaled=True,
                usesKnownInjectionApertures=True,productionRuleQualified=False,
                summary=summary,details=detailed,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=compare(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    for size,results in report["summary"].items():
        for mode,row in results.items():
            print(size,mode,json.dumps({rule:values["threeSigma"] for rule,values in row.items()},sort_keys=True))
