from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

CODE="c3d8f666b7f5593c349094309a850f74a4588ea573016bf90e32f36ac83e3f54"
REPORT="03c090ca4765665aa12b17be603cb28eebdf897e7dab6871b098e679bf240707"


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(raw,old,new):
    if raw.count(old)!=1:
        raise ValueError("Frozen experiment boundary changed")
    return raw.replace(old,new)


def key(row):
    return tuple(row[k] for k in ("filter","outputScaleArcsec","pixfrac","alignment","phasePixels"))


def reports_for(past):
    configurations={}
    for row in past:
        if row["policy"]=="bothPerVisit":
            configurations.setdefault(key(row),{})[row["weightPolicy"]]=row
    return {k:v for k,v in configurations.items()
            if len(v)==3 and all(row["visit02Minus01"] is not None for row in v.values())}


def main(root,runtime,engine,scratch,protocol,out):
    sys.path.insert(0,str(runtime))
    import numpy as np
    settings=json.loads(protocol.read_bytes())
    previous=root/"BKL046-N11B-ACS-drizzle-pesi-registrazione-20261203"
    baseline=json.loads(checked(previous/"riscontro-v2.json",REPORT))["fields"]
    wrapper={"__name__":"fixed_weight_replay","__file__":str(previous/"verifica-v2.py")}
    exec(compile(checked(previous/"verifica-v2.py",CODE),wrapper["__file__"],"exec"),wrapper)
    original=root/"BKL046-N11B-ACS-drizzle-copertura-DQ-20261203"
    raw=wrapper["compose"](original/"verifica.py")
    raw=once(raw,'    for weight_policy in ("equal","backgroundErr","pixelErr"):',
                 '    for weight_policy in ("equal",):')
    anchor='                        region=np.hypot((output_x-phase)*scale,(output_y-phase)*scale)<=.25'
    raw=once(raw,anchor,
        '                        inspect_pair((band,scale,pixfrac,alignment,phase), selected,products,coadd,profile)\n'+anchor)
    summaries={}
    with tempfile.TemporaryDirectory(prefix="N11B-single-exposures-",dir=scratch) as name:
        for field in settings["fields"]:
            known=reports_for(baseline[field]["rows"])
            rows=[]

            def inspect(parameters,selected,products,coadd,profile):
                if parameters not in known:
                    return
                _,scale,pixfrac,alignment,phase=parameters
                paired=known[parameters]
                single=[[coadd([frame],scale,pixfrac,alignment,phase,"equal")
                         for frame in frames] for frames in selected.values()]
                err=[coadd(frames,scale,pixfrac,alignment,phase,"backgroundErr") for frames in selected.values()]
                context=[sha256(p[2].tobytes()).hexdigest() for p in products]
                if paired["equal"]["outputContextSha256"]!=context:
                    raise ValueError("Frozen input context changed")
                common=np.logical_and.reduce([item[2]>0 for visit in single for item in visit])
                def score(product):
                    image,weight,_=product
                    return profile(image,np.where(common,weight,0),scale,phase)
                singles=[[score(item) for item in visit] for visit in single]
                equals=[score(item) for item in products]
                backgrounds=[score(item) for item in err]
                values=lambda xs:[[v[1] if v is not None else None for v,_ in group] for group in xs]
                reasons=lambda xs:[[reason for _,reason in group] for group in xs]
                s=values(singles)
                e=values([equals])[0]
                b=values([backgrounds])[0]
                contrasts=[right-left for left in s[0] for right in s[1] if left is not None and right is not None]
                archived={k:paired[k]["visit02Minus01"][1] for k in ("equal","backgroundErr")}
                deltas={label:rs[1]-rs[0] if all(v is not None for v in rs) else None
                        for label,rs in (("equal",e),("backgroundErr",b))}
                rows.append(dict(parameters=parameters,originalDelta=archived,jointSupportDelta=deltas,
                    singletonFractions=s,singletonDelta=contrasts,
                    exclusions={"singleton":reasons(singles),"coadd":reasons([equals,backgrounds])},
                    singletonSpansSign=len(contrasts)==4 and min(contrasts)<0<max(contrasts),
                    jointSupportPixels=int(common.sum())))

            namespace={"__name__":"n11b_exposure_pairing","__file__":str(original/"verifica.py"),
                       "inspect_pair":inspect}
            exec(compile(raw,namespace["__file__"],"exec"),namespace)
            previous_args=sys.argv
            try:
                sys.argv=[namespace["__file__"],name,str(runtime),str(engine),str(root),field]
                namespace["main"]()
            finally:
                sys.argv=previous_args
            recreated=json.loads((Path(name)/f"riscontro-{field}.json").read_bytes())["rows"]
            if recreated != [r for r in baseline[field]["rows"] if r["weightPolicy"]=="equal"]:
                raise ValueError("Frozen uniform-weight baseline did not replay")
            if len(rows)!=len(known):
                raise ValueError("Covered configuration count drift")
            reversals=[r for r in rows if r["originalDelta"]["equal"]>0>r["originalDelta"]["backgroundErr"]]
            joint=lambda r:r["jointSupportDelta"]
            both=[r for r in reversals if joint(r)["equal"] is not None and joint(r)["backgroundErr"] is not None]
            summaries[field]={"rows":rows,"strictConfigurations":len(rows),
                              "originalReversals":len(reversals),"reversalsWithJointSupport":len(both),
                              "reversalsPersistingOnJointSupport":
                                    sum(joint(r)["equal"]>0>joint(r)["backgroundErr"] for r in both),
                              "reversalsWithAllFourSingletons":sum(len(r["singletonDelta"])==4 for r in reversals),
                              "reversalsWithMixedSingletonSigns":sum(r["singletonSpansSign"] for r in reversals)}
    if sum(f["strictConfigurations"] for f in summaries.values())!=57:
        raise ValueError("Frozen coverage inventory changed")
    result={"fields":summaries,"protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
            "hlaWeightsQualified":False,"nativeExecutions":0,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
