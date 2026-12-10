"""Measure cross-visit covariance on the fixed M20 noise support."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

ARCHIVE=Path("U:/coordinatore-r4-bkl046")
EARLIER=Path(__file__).resolve().parent
PLAN_HASH="10f360d3158fe89fa4564f6242cc15d86933e60ec106e47a9bcbb3a321ce3a94"
SCRIPT_HASH="0cb373c3b261c6dd6a463079797cb5f6b70cb3224396b60813258b5064e5e990"


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path,want):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==want,f"SOURCE_PIN {path.name}")
    return raw


def mean_center(x,np,clip):
    x=np.asarray(x,dtype=np.float64)
    if clip:
        median=np.median(x)
        sigma=1.482602218505602*np.median(np.abs(x-median))
        require(sigma>0,"ZERO_MAD")
        x=np.clip(x,median-5*sigma,median+5*sigma)
    return x-np.mean(x)


def components(a,b,np,k,clip):
    a=mean_center(a,np,clip)
    b=mean_center(b,np,clip)
    v0,v1,c=(float(np.mean(z)) for z in (a*a,b*b,a*b))
    require(v0>0 and v1>0 and k>0,"COVARIANCE_INPUT")
    scene=(k-1/k)*c
    return dict(rawVarianceDifference=v1-v0,pairedCovariance=c,pairedCorrelation=c/(v0*v1)**.5,
                modelledSharedSceneDifference=scene,residualVarianceDifference=v1-v0-scene)


def main(root,data,output):
    config=json.loads(pinned(root/"protocollo-covarianza.json",PLAN_HASH))
    pinned(EARLIER/"protocollo.json",config["previousProtocolSha256"])
    old=json.loads(pinned(EARLIER/"riscontro.json",config["previousReportSha256"]))
    by_ref={r["baseline"]:r for r in old["pairs"]}
    rows=[]

    def observe(pair,observations,headers,support,np):
        previous=by_ref[pair["baseline"]]
        if previous["scaleDifferenceDn2"] is None:
            raise ValueError("INSUFFICIENT_COMMON_SUPPORT")
        expected=previous["matched"]["1"]["nCommon"]
        require(int(support.sum())==expected==previous["matched"]["2"]["nCommon"],"SUPPORT_DRIFT")
        z0,z1=(float(headers[side]["MAGZP"]) for side in ("baseline","comparison"))
        seeing=[float(headers[side]["SEEING"]) for side in ("baseline","comparison")]
        require(np.isfinite([z0,z1,*seeing]).all(),"PHOTOMETRIC_HEADER")
        diagnostics={}
        for format_name,clip in (("primary",False),("winsorized",True)):
            by_scale={}
            for step in (1,2):
                a,b=(observations[side][step][1][support] for side in ("baseline","comparison"))
                by_scale[str(step)]={str(delta):components(a,b,np,10**(.4*(z1-z0+delta)),clip)
                                     for delta in config["zeroPointSensitivityMag"]}
            diff={mode:{term:by_scale["2"][mode][term]-by_scale["1"][mode][term]
                        for term in ("rawVarianceDifference","modelledSharedSceneDifference","residualVarianceDifference")}
                  for mode in by_scale["1"]}
            diagnostics[format_name]=dict(byScale=by_scale,stepTwoMinusOne=diff)
        rows.append(dict(group=pair["group"],year=pair["year"],baseline=pair["baseline"],
                         comparison=pair["comparison"],nCommon=expected,
                         deltaZeroPointMagnitude=z1-z0,seeing=seeing,diagnostics=diagnostics))

    source=EARLIER/"misura.py"
    script=pinned(source,SCRIPT_HASH).decode()
    substitutions={
        "        observations={}":"        observations={}\n        headers={}",
        '            observations[side]={step:sample(science,mask,sky,step,lib) for step in (1,2)}':
            '            headers[side]=science[1]\n            observations[side]={step:sample(science,mask,sky,step,lib) for step in (1,2)}',
        '        matched=common_results(support)':'        observe(pair,observations,headers,support,np)\n        matched=common_results(support)',
    }
    for a,b in substitutions.items():
        require(script.count(a)==1,"OBSERVER_PREIMAGE")
        script=script.replace(a,b)
    # Reuse the unchanged sampling and replay, with an observer that reads its arrays.
    module=dict(__name__="covariance_observer",observe=observe)
    exec(compile(script,str(source),"exec"),module)
    replay=output.with_name(output.stem+"-base-replay.json")
    with redirect_stdout(StringIO()):
        module["main"](EARLIER,data,replay)
    pinned(replay,config["previousReportSha256"])
    require(len(rows)==len(by_ref)==21,"COHORT_ROSTER")
    summaries={}
    for group in ("lunar","control"):
        subset=[r for r in rows if r["group"]==group]
        by_format={}
        for fmt in ("primary","winsorized"):
            by_delta={}
            for delta in config["zeroPointSensitivityMag"]:
                x=[row["diagnostics"][fmt]["stepTwoMinusOne"][str(delta)] for row in subset]
                values=lambda key:sorted(r[key] for r in x)
                def median(key):
                    v=values(key)
                    return (v[len(v)//2]+v[(len(v)-1)//2])/2
                by_delta[str(delta)]=dict(
                    rawMedianDn2=median("rawVarianceDifference"),
                    sharedModelMedianDn2=median("modelledSharedSceneDifference"),
                    residualMedianDn2=median("residualVarianceDifference"),
                    residualPositive=sum(x>0 for x in values("residualVarianceDifference")))
            by_format[fmt]=by_delta
        summaries[group]=dict(count=len(subset),formats=by_format)
    result=dict(schema="BKL046_ZTF_M20_CROSS_VISIT_COVARIANCE_V1",planSha256=PLAN_HASH,
                previousMeasurementReplayedExactly=True,summaries=summaries,pairs=rows,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        writer.write(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
    print(json.dumps(summaries,sort_keys=True))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))