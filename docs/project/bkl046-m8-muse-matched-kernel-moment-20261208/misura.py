"""Match the discrete Gaussian blur variance before and after the MUSE WCS interpolation."""
from hashlib import sha256
import json
from math import exp,sqrt
from pathlib import Path
import sys

PIN="a414e7f6cfc8767bef8bf4e75b74c5d2fe9e75c26a557a31caa0b878e01d0fa5"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def discrete_sigma(nominal):
    t=range(-2,3)
    weights=[exp(-i*i/(2*nominal**2)) for i in t]
    return sqrt(sum(i*i*w for i,w in zip(t,weights,strict=True))/sum(weights))


def infer_nominal(target, baseline, tolerance):
    lo,hi=baseline,1.
    assert discrete_sigma(lo)<target<discrete_sigma(hi)
    for _ in range(48):
        mid=(lo+hi)/2
        if discrete_sigma(mid)<target:
            lo=mid
        else:
            hi=mid
    nominal=(lo+hi)/2
    assert abs(discrete_sigma(nominal)-target)<=tolerance
    return nominal


def main(runtime,cubes,baseline,spatial,angular,parent,strip,held,post_path,pre_path,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    pre=json.loads(read(pre_path,policy["preMappingReportSha256"]))
    post=json.loads(read(post_path/"riscontro.json",policy["postMappingReportSha256"]))
    read(post_path/"protocollo.json",policy["postMappingProtocolSha256"])
    assert pre["product"]==post["product"]
    target=pre["nativeKernel"]["realizedSigmaArcsec"]
    nominal=infer_nominal(target,post["fixedSigmaArcsec"],policy["momentToleranceArcsec"])
    code=read(post_path/"misura.py",policy["postMappingCodeSha256"]).decode()
    old="    sigma=median(width_samples)/sqrt(8*log(2))"
    assert code.count(old)==1
    code=code.replace(old,"    sigma=matched_nominal")
    scope=dict(__file__=str(post_path/"misura.py"),__name__="m8_matched",matched_nominal=nominal)
    exec(compile(code,scope["__file__"],"exec"),scope)
    draft=output.with_name(output.stem+".matched.json")
    scope["main"](runtime,cubes,baseline,spatial,angular,parent,strip,held,draft)
    match=json.loads(draft.read_bytes())
    realized=match["realizedDiscreteSigmaArcsec"]
    assert abs(realized-target)<=policy["momentToleranceArcsec"]
    results=[]
    for a,b,c in zip(pre["comparisons"],post["comparisons"],match["comparisons"],strict=True):
        keys=set(a)-{"nativeTrainPixels","nativeHeldPixels","sharedNativePixels","heldMetrics"}
        assert all(a[k]==b[k]==c[k] for k in keys)
        row={key:a[key] for key in keys}
        if a["status"]=="EVALUATED":
            assert a["sharedNativePixels"]==0 and b["identity"]==c["identity"]
            assert b["fixed"]["gain"]==c["fixed"]["gain"]==1
            tests={}
            for tag,m in a["heldMetrics"].items():
                prior=b["fixed"]["held"][tag]
                after=c["fixed"]["held"][tag]
                assert m["identitySse"]==prior["identitySse"]==after["identitySse"]
                assert m["postMappingRmsRatio"]==prior["rmsRatioToIdentity"]
                tests[tag]=dict(identitySse=m["identitySse"],preMappingRmsRatio=m["preMappingRmsRatio"],
                                matchedPostMappingRmsRatio=after["rmsRatioToIdentity"],
                                unmatchedPostMappingRmsRatio=m["postMappingRmsRatio"])
            row["heldMetrics"]=tests
        results.append(row)
    result=dict(schema="BKL046_M8_MUSE_MATCHED_KERNEL_SECOND_MOMENT_V1",protocolSha256=PIN,product=pre["product"],
                nativeRealizedSigmaArcsec=target,postMatchedNominalSigmaArcsec=nominal,
                postMatchedRealizedSigmaArcsec=realized,postUnmatchedRealizedSigmaArcsec=post["realizedDiscreteSigmaArcsec"],
                comparisons=results,sameSecondMoment=True,relativePsfMeasured=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))