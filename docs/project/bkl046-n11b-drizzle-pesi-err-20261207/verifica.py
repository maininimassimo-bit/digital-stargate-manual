"""Compare equal and inverse-variance input weights on held common ACS support."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

PIN="33a3d2d886ce06b746b378bf1e09dd6fff8fcef1f1fb480601a5beb8bb52b5c7"
SOURCE="BKL046-N11B-ACS-drizzle-copertura-DQ-20261203"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(base,runtime,engine,archive,protocol):
    plan=json.loads(checked(protocol,PIN))
    code=checked(base/SOURCE/"verifica.py",plan["baselineDriverSha256"]).decode("ascii")
    stamp_hook='weights=usable.astype("float32"),sky=np.stack([east.arcsec,north.arcsec],axis=-1),center=center)'
    result_hook='                        products=[coadd(frames,scale,pixfrac,alignment,phase) for frames in selected.values()]'
    if code.count(stamp_hook)!=1 or code.count(result_hook)!=1:
        raise ValueError("Pinned drizzle interface changed")
    code=code.replace(stamp_hook,stamp_hook+"""
            err=hd["ERR",scan["chip"]]
            if err.header["BUNIT"].strip().upper()!="ELECTRONS":
                raise ValueError("Unexpected ERR units")
            error=np.asarray(err.section[index],dtype=np.float64)*err.header.get("BSCALE",1)+err.header.get("BZERO",0)
            if error.shape!=value.shape:
                raise ValueError("Unexpected ERR shape")
            stamp[name]["rateSigma"]=error/stamp[name]["exposure"]""")
    code=code.replace(result_hook,result_hook+
        "\n                        audit(source_id,band,selected,scale,pixfrac,alignment,phase,coadd,profile,output_x,output_y,np)")
    evidence=[]

    def audit(source,band,selected,scale,pixfrac,alignment,phase,coadd,profile,output_x,output_y,np):
        sigmas=[frame["rateSigma"][(frame["weights"]>0)&np.isfinite(frame["rateSigma"])&(frame["rateSigma"]>0)]
                for frames in selected.values() for frame in frames]
        normalization=float(np.median(np.concatenate(sigmas)))
        if normalization<=0:
            raise ValueError("Nonpositive weight scale")
        modes={}
        for name in ("equalOnErrSupport","inverseVariance"):
            products=[]
            for frames in selected.values():
                projected=[]
                for frame in frames:
                    sigma=frame["rateSigma"]
                    usable=(frame["weights"]>0)&np.isfinite(sigma)&(sigma>0)
                    weight=np.zeros_like(sigma,dtype="float32")
                    weight[usable]=1 if name=="equalOnErrSupport" else (normalization/sigma[usable])**2
                    if not np.all(np.isfinite(weight[usable])&(weight[usable]>0)):
                        raise ValueError("Invalid input weights")
                    projected.append(dict(frame,weights=weight))
                products.append(coadd(projected,scale,pixfrac,alignment,phase))
            modes[name]=products
        center=np.hypot((output_x-phase)*scale,(output_y-phase)*scale)<=.25
        for policy in ("oneOrMorePerVisit","bothPerVisit"):
            threshold=1 if policy=="oneOrMorePerVisit" else 3
            valid=[(ctx>=threshold)&(weight>0)&np.isfinite(image)
                   for products in modes.values() for image,weight,ctx in products]
            common=np.logical_and.reduce(valid)
            decisions={}
            for name,products in modes.items():
                measured=[profile(image,np.where(common,weight,0),scale,phase) for image,weight,_ in products]
                change=None
                if all(reason is None for _,reason in measured):
                    change=float(100*(measured[1][0][1]-measured[0][0][1]))
                decisions[name]=dict(deltaPercentagePoints=change,exclusions=[reason for _,reason in measured])
            evidence.append(dict(source=source,filter=band,scaleArcsec=scale,pixfrac=pixfrac,alignment=alignment,
                outputPhase=phase,policy=policy,commonCoreFraction=float(np.count_nonzero(center&common)/center.sum()),
                modes=decisions))

    scope=dict(__name__="frozen_dq_drizzle",audit=audit)
    exec(compile(code,"frozen-dq-drizzle", "exec"),scope)
    prior_args=sys.argv
    try:
        for source,pin in plan["baselineReceipts"].items():
            filename=f"riscontro-{source}.json"
            original=json.loads(checked(base/SOURCE/filename,pin))
            with TemporaryDirectory() as work:
                sys.argv=[str(base/SOURCE/"verifica.py"),work,str(runtime),str(engine),str(archive),source]
                scope["main"]()
                raw=(Path(work)/filename).read_bytes()
                if json.loads(raw)!=original or hashlib.sha256(raw).hexdigest()!=pin:
                    raise ValueError("Original drizzle receipt did not reproduce byte for byte")
    finally:
        sys.argv=prior_args
    if len(evidence)!=192:
        raise ValueError("Unexpected number of comparison configurations")

    summary={}
    for policy in ("oneOrMorePerVisit","bothPerVisit"):
        selected=[row for row in evidence if row["policy"]==policy]
        pairs=[]
        status=Counter()
        for row in selected:
            equal,inverse=(row["modes"][name]["deltaPercentagePoints"] for name in
                           ("equalOnErrSupport","inverseVariance"))
            if equal is not None and inverse is not None:
                pairs.append((equal,inverse))
            else:
                status["bothExcluded" if equal is inverse else "oneExcluded"]+=1
        if not pairs:
            raise ValueError("No held common comparisons")
        diff=[b-a for a,b in pairs]
        summary[policy]=dict(configurations=len(selected),paired=len(pairs),exclusions=dict(status),
            equalPositive=sum(a>0 for a,b in pairs),inverseVariancePositive=sum(b>0 for a,b in pairs),
            unequalSigns=sum((a>0)!=(b>0) for a,b in pairs),
            equalRangePercentagePoints=[min(a for a,b in pairs),max(a for a,b in pairs)],
            inverseVarianceRangePercentagePoints=[min(b for a,b in pairs),max(b for a,b in pairs)],
            inverseMinusEqualRangePercentagePoints=[min(diff),max(diff)])
    return dict(schema="BKL046_N11B_DRIZZLE_ERR_WEIGHT_RESULT_V1",protocolSha256=PIN,baselineReceiptsReproduced=3,
                summary=summary,results=evidence,scientificClosures=0,nativeExecutions=0)

if __name__=="__main__":
    *inputs,out=map(Path,sys.argv[1:])
    report=main(*inputs)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
