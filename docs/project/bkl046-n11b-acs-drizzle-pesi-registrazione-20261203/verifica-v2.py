import json
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

FROZEN="b304c826f997b46feccb2c1ede59ffdd3d8e5daabadfd039a57dce2bad8bbd65"
BASELINES={
    "4662155977262804480":"f14fac67da73f9942bfd3b2435afe06cb7ef4f127c2dcf928579bbc88c8d3239",
    "4662155977262805504":"577b02d32ee757b482396fa54c38247cc3e73e30cbe1449a9f4f46a67be5eab6",
    "4662155977299073920":"1a8f8fd57e2a6e319f06cc5e67dda69f0ab8deac9f8027d3695387ef6b4917ee",
}
POLICIES=("equal","backgroundErr","pixelErr")


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def swap(text,old,new):
    if text.count(old)!=1:
        raise ValueError("Frozen experiment boundary changed")
    return text.replace(old,new)


def compose(source):
    raw=checked(source,FROZEN).decode("utf-8")
    raw=swap(raw,'            stamp[name]=dict(meta=meta,exposure=hd[0].header["EXPTIME"],science=np.where(usable,value,0).astype("float32"),',
        '''            err=hd["ERR",scan["chip"]]
            sigma=np.asarray(err.section[index],dtype=np.float64)*err.header.get("BSCALE",1)+err.header.get("BZERO",0)
            if sigma.shape!=value.shape or not np.isfinite(sigma[usable]).all() or (sigma[usable]<=0).any():
                raise ValueError("ERR is not positive over the frozen support")
            rate_var=(sigma/hd[0].header["EXPTIME"])**2
            annular=(radius>=.30)&(radius<=.50)&usable
            sky_var=np.median(rate_var[annular])
            if not np.isfinite(sky_var) or sky_var<=0:
                raise ValueError("Background ERR variance is not positive")
            real_weights=np.zeros_like(rate_var)
            real_weights[usable]=1/rate_var[usable]
            stamp[name]=dict(meta=meta,exposure=hd[0].header["EXPTIME"],science=np.where(usable,value,0).astype("float32"),
                             backgroundErr=(usable/sky_var).astype("float32"),pixelErr=real_weights.astype("float32"),''')
    raw=swap(raw,'    rows=[]\n    for band in ("f658n","f660n"):',
        '''    rows=[]
    for weight_policy in ("equal","backgroundErr","pixelErr"):
        rows.extend(score_weights(weight_policy,stamp,coadd,profile,output_x,output_y,np))
    ''')
    start=raw.index('    \n        selected={visit:')
    stop=raw.index('\n    report=dict(',start)
    core=raw[start:stop]
    core=core.replace('products=[coadd(frames,scale,pixfrac,alignment,phase)','products=[coadd(frames,scale,pixfrac,alignment,phase,weight_policy)')
    core=core.replace('rows.append(dict(filter=band',
        'rows.append(dict(weightPolicy=weight_policy,outputContextSha256=[sha256(p[2].tobytes()).hexdigest() for p in products],filter=band')
    raw=raw[:start]+raw[stop:]
    point='\n\nif __name__=="__main__":'
    new = (
        '\n\ndef score_weights(weight_policy,stamp,coadd,profile,output_x,output_y,np):\n'
        '    rows=[]\n    for band in ("f658n","f660n"):\n' + core.strip('\n') + '\n    return rows\n')
    raw=swap(raw,point,new+point)
    raw=swap(raw,'    def coadd(selected,scale,pixfrac,alignment,phase):',
                 '    def coadd(selected,scale,pixfrac,alignment,phase,weight_policy):')
    raw=swap(raw,'weight_map=frame["weights"])',
                 'weight_map=frame["weights"] if weight_policy=="equal" else frame[weight_policy])')
    return raw


def envelope(values,np):
    if not values:
        return None
    return {"minimumPp":min(values)*100,"maximumPp":max(values)*100,
            "p90AbsolutePp":float(np.percentile(np.abs(values),90))*100,
            "points":len(values)}


def summarize(rows,np):
    total={}
    for filter_name in ("f658n","f660n"):
        index={}
        for r in rows:
            if r["filter"]!=filter_name or r["policy"]!="bothPerVisit":
                continue
            key=(r["outputScaleArcsec"],r["pixfrac"],r["phasePixels"],r["alignment"])
            index.setdefault(key,{})[r["weightPolicy"]]=r
        matched={key:row for key,row in index.items() if all(row[w]["visit02Minus01"] is not None for w in POLICIES)}
        for row in matched.values():
            if len({tuple(r["outputContextSha256"]) for r in row.values()})!=1:
                raise ValueError("Weight change altered context support")
        differences={w:envelope([r[w]["visit02Minus01"][1]-r["equal"]["visit02Minus01"][1]
                                  for r in matched.values()],np) for w in ("backgroundErr","pixelErr")}
        effects={}
        for w in POLICIES:
            changes=[matched[key[:3]+("centered",)][w]["visit02Minus01"][1]-value[w]["visit02Minus01"][1]
                     for key,value in matched.items()
                     if key[3]=="gaia" and key[:3]+("centered",) in matched]
            effects[w]=envelope(changes,np)
        total[filter_name]={"strictMatchedConfigurations":len(matched),
            "deltaByWeight":{w:envelope([r[w]["visit02Minus01"][1] for r in matched.values()],np) for w in POLICIES},
            "weightChangeAtFixedRegistration":differences,"centerChangeAtFixedWeight":effects}
    return total


def main(root,runtime,engine,scratch,protocol,out):
    sys.path.insert(0,str(runtime))
    import numpy as np
    original=root/"BKL046-N11B-ACS-drizzle-copertura-DQ-20261203"
    source=original/"verifica.py"
    modified=compose(source)
    env={"__name__":"fixed_drizzle_weights","__file__":str(source)}
    exec(compile(modified,str(source),"exec"),env)
    settings=json.loads(protocol.read_bytes())
    summary={}
    with tempfile.TemporaryDirectory(prefix="N11B-drizzle-weights-",dir=scratch) as name:
        for field in settings["fields"]:
            previous=sys.argv
            try:
                sys.argv=[str(source),name,str(runtime),str(engine),str(root),field]
                env["main"]()
            finally:
                sys.argv=previous
            path=Path(name)/f"riscontro-{field}.json"
            rows=json.loads(path.read_bytes())["rows"]
            baseline=json.loads(checked(original/path.name,BASELINES[field]))["rows"]
            equal=[{k:v for k,v in row.items() if k not in ("weightPolicy","outputContextSha256")} for row in rows if row["weightPolicy"]=="equal"]
            if equal!=baseline:
                raise ValueError("Frozen equal-weight comparison could not be reproduced")
            summary[field]={"baselineReproduced":True,"rows":rows,"strictComparison":summarize(rows,np)}
    result={"fields":summary,"protocolSha256":sha256(protocol.read_bytes()).hexdigest(),
            "hlaWeightsQualified":False,"nativeExecutions":0,"scientificClosures":0}
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
