"""Compare differential fits with uncorrected observed sky on two independent fields."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

orion_archive,cygnus_archive,orion,cygnus,robust,runtime,output=map(Path,sys.argv[1:])
pins={
    "orionDriver":"36002ed7908c300b41a9a9f7763d8b71a717b121a3de61dbeff6a62bc91bd151",
    "orionReport":"6fc1d7e75a487825cd7c35b8c7e50332ed2790a46d03c3bff2ae879f73a1f0b0",
    "cygnusDriver":"bbea4ebfe19beb5d512a61e3d6f93ed5a326698ed2f03d94258973120ca41733",
    "cygnusReport":"81e87585d1e317bd0fffad9a34d2de587d181a3aa8b4862de11a5ec02a5db015",
}


def pinned(path,name):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw


def exact(source,token,value):
    if source.count(token)!=1:
        raise ValueError(f"Unexpected frozen boundary: {token}")
    return source.replace(token,value)


def capture(np,sector,visits,pairs,contrasts,incidence,operator,constraints,observed,multipliers):
    if contrasts.shape!=(6,len(sector)) or len(pairs)!=6 or len(visits)!=4:
        raise ValueError("Frozen cohort differs")
    intercept=np.empty((4,len(sector)))
    for k in range(4):
        test=sector==k
        targets=contrasts[:,~test].mean(axis=1)
        coef,_,rank,_=np.linalg.lstsq(operator,targets,rcond=None)
        if rank!=3:
            raise ValueError("Constant-only baseline lost rank")
        intercept[:,test]=(constraints@coef)[:,None]
    np.testing.assert_allclose(intercept.sum(axis=0),0,rtol=0,atol=1e-10)
    rows=[]
    for label,values in [("raw",contrasts),("interceptOnly",contrasts-incidence@intercept),*((label,contrasts-incidence@fit)
            for label,fit in zip(multipliers,observed,strict=True))]:
        quantiles={}
        for q in (50,90,95):
            quantiles[q]=np.array([[np.percentile(abs(edge[sector==k]),q) for k in range(4)] for edge in values])
        rows.append((label,quantiles))
    raw=rows[0][1]
    intercept_quantiles=rows[1][1]
    result=[]
    for label,quantiles in rows[1:]:
        description={}
        for q,mat in quantiles.items():
            baseline=raw[q]
            if np.any(baseline<=0):
                raise ValueError("Unexpected nonpositive uncorrected quantile")
            ratios=mat/baseline
            if np.any(intercept_quantiles[q]<=0):
                raise ValueError("Unexpected nonpositive constant-fit quantile")
            to_constant=mat/intercept_quantiles[q]
            description[str(q)]=dict(improved=int(np.count_nonzero(ratios<1.-1e-10)),
                worsened=int(np.count_nonzero(ratios>1.+1e-10)),medianRatio=float(np.median(ratios)),
                maximumRatio=float(ratios.max()),minimumRatio=float(ratios.min()),
                values=mat.tolist(),relativeToConstant=dict(improved=int(np.count_nonzero(to_constant<1.-1e-10)),
                    worsened=int(np.count_nonzero(to_constant>1.+1e-10)),medianRatio=float(np.median(to_constant)),
                    maximumRatio=float(to_constant.max()),minimumRatio=float(to_constant.min())))
        result.append(dict(multiplier=label,quantiles=description))
    results.append(dict(visits=visits,pairs=pairs,sectorCounts=np.bincount(sector,minlength=4).tolist(),
                        raw={str(q):mat.tolist() for q,mat in raw.items()},constantBaseline=result[0]["quantiles"],arms=result[1:]))


driver=orion/"misura.py"
source=pinned(driver,"orionDriver").decode()
needle='    observed = [correction(contrasts, multiplier) for multiplier in plan["arms"]]'
source=exact(source,needle,needle+'\n    capture(np,sector,visits,pairs,contrasts,incidence,operator,constraints,observed,plan["arms"])')
results=[]
cygnus_driver=cygnus/"misura.py"
adapter=pinned(cygnus_driver,"cygnusDriver").decode()
adapter=exact(adapter,'    source = pinned(path, plan["orionSource"]).decode("utf-8")',
    '    pinned(path, plan["orionSource"])\n    source = instrumented')
adapter=exact(adapter,'    engine = {"__file__": __file__, "__name__": "cygnus_differential"}',
    '    engine = {"__file__": __file__, "__name__": "cygnus_differential", "capture": capture}')

with TemporaryDirectory(dir=output.parent) as temp:
    local=Path(temp)
    bare={"__file__":str(driver),"__name__":"orion_baseline","capture":capture}
    exec(compile(source,str(driver),"exec"),bare)
    orion_out=local/"orion.json"
    bare["main"](orion_archive,robust,runtime,orion_out)
    cygnus_out=local/"cygnus.json"
    scope={"__file__":str(cygnus_driver),"__name__":"cygnus_baseline","instrumented":source,"capture":capture}
    exec(compile(adapter,str(cygnus_driver),"exec"),scope)
    scope["main"](cygnus_archive,orion,robust,runtime,cygnus_out)
    references=[]
    for name,p,ref in (("orion",orion_out,orion),("cygnus",cygnus_out,cygnus)):
        exact_report=pinned(ref/"riscontro.json",name+"Report")
        if p.read_bytes()!=exact_report:
            raise ValueError(f"{name} transfer failed exact replay")
        references.append(json.loads(exact_report))

for record,reference in zip(results,references,strict=True):
    if record["visits"]!=reference["visits"] or any(
            x["quantiles"]["90"]["values"]!=y["p90Dn"]
            for x,y in zip(record["arms"],reference["arms"],strict=True)):
        raise ValueError("Previously published comparison differs")
report=dict(schema="BKL046_ZTF_ORION_CYGNUS_OBSERVED_BACKGROUND_BASELINE_V1",pins=pins,
            priorReportsByteReproduced=2, fixedSectorSupport=True, absoluteBackgroundValidated=False,
            uniqueFields=2, fields=dict(zip(("Orion","Cygnus"),results,strict=True)),
            nativeExecutions=0, scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")