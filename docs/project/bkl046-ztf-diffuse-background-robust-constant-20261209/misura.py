"""Test a robust zero-sum intercept on three frozen diffuse-signal cohorts."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

h,root,runtime,output=map(Path,sys.argv[1:])
pins={
    "constantCode":"d8eb51b20b4d1df0539c845975aabc14dabed6f14edd4fb8d392eb795a511c6b",
    "constantReport":"54cb6d507a571eef8b9162d1302752fad84b0863f10552f7eb342dd0abeb333e",
    "robustCode":"c594d13075e0e211783f1dc9534d44de9eabdf509e0c613e69895f9255b75cb3",
}
leaf="BKL046-ZTF-Fondo-Residui-"
constant=root/(leaf+"Controllo-Costante-20261209")
robust=root/(leaf+"M20-Modello-Robusto-20261209")
previous=root/(leaf+"Controllo-Non-Corretto-20261209")
archive=root/"BKL046-ZTF-Filamenti-Campo-Indipendente-20261207"
common=[root/(leaf+x+"-20261209") for x in ("Trasferimento","Correlati","M20-1800","M20-DQ-Sky",
    "M20-Previsione-Cielo","Orione-Trasferimento-Differenziale","Cigno-Trasferimento-Differenziale",
    "M20-Modello-Differenziale")]


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


tree=ast.parse(read(robust/"misura.py","robustCode"))
fit,=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="robust_fit"]
captured=[]


def evaluate(np,sector,incidence,constraints,contrasts,visits,loss,create,base,offsets):
    fn={"np":np}
    exec(compile(ast.Module(body=[fit],type_ignores=[]),str(robust/"misura.py"),"exec"),fn)
    robust_fit=fn["robust_fit"]
    operator=incidence@constraints
    designs=[np.kron(operator,np.ones((int(np.count_nonzero(sector!=k)),1))) for k in range(4)]

    def intercept(data,m):
        result=np.empty_like(visits)
        for k,matrix in enumerate(designs):
            test=sector==k
            beta,_=robust_fit(matrix,data[:,~test].reshape(-1),m)
            result[:,test]=(constraints@beta)[:,None]
        np.testing.assert_allclose(result.sum(axis=0),0,atol=1e-10,rtol=0.)
        return result

    # The design with constant columns must reproduce the published mean-per-edge solution.
    np.testing.assert_allclose(intercept(contrasts,None),base,atol=1e-10,rtol=0.)
    baseline=np.array(loss(contrasts-incidence@base))
    uncorrected=np.array(loss(contrasts))
    if min(baseline.min(),uncorrected.min())<=0:
        raise ValueError("Degenerate comparison")
    arms=[]
    for level in (1.,.75):
        observed=intercept(contrasts,level)
        p90=np.array(loss(contrasts-incidence@observed))
        ratio=p90/baseline
        synthetic=[]
        for peak in (1,2):
            rows=[]
            for position,aperture,host,vertex,edge in create(peak):
                before=(vertex-visits)[:,aperture].sum(axis=1)
                corrected=intercept(edge,level)
                after=((vertex-corrected)-(visits-observed))[:,aperture].sum(axis=1)
                control=((vertex-offsets(edge))-(visits-base))[:,aperture].sum(axis=1)
                np.testing.assert_allclose(after.sum(),before.sum(),atol=1e-9,rtol=0.)
                np.testing.assert_allclose(control.sum(),before.sum(),atol=1e-9,rtol=0.)
                if before[host]<=0:
                    raise ValueError("Nonpositive flux")
                r=after/before[host]
                c=control/before[host]
                leak=float(np.max(np.abs(np.delete(r,host))))
                rows.append(dict(position=position,visit=host,retention=float(r[host]),leakage=leak,
                    constantOlsRetention=float(c[host]),constantOlsLeakage=float(np.max(np.abs(np.delete(c,host)))),
                    passes=bool(r[host]>=.9 and leak<=.05)))
            if len(rows)!=8:
                raise ValueError("Synthetic roster differs")
            synthetic.append(dict(peak=peak,tests=rows,minimumRetention=min(r["retention"] for r in rows),
                                  maximumLeakage=max(r["leakage"] for r in rows),
                                  passed=sum(r["passes"] for r in rows),
                                  passedJoint=bool(ratio.max()<=1.1 and all(r["passes"] for r in rows))))
        arms.append(dict(huberMultiplier=level,maxP90RelativeToConstantOls=float(ratio.max()),
                medianP90RelativeToConstantOls=float(np.median(ratio)),
                improvedP90AgainstConstantOls=int(np.count_nonzero(ratio<1.-1e-10)),
                maxP90RelativeToUncorrected=float((p90/uncorrected).max()),
                p90=p90.tolist(),synthetic=synthetic))
    captured.append(dict(cells=len(sector),constantOlsP90=baseline.tolist(),arms=arms))


driver=constant/"misura.py"
source=read(driver,"constantCode").decode()
needle="    base = offsets(contrasts)"
if source.count(needle)!=1:
    raise ValueError("Frozen constant instrumentation differs")
source=source.replace(needle,needle+
    "\n    evaluate(np,sector,incidence,constraints,contrasts,visits,loss,create,base,offsets)")
scope={"__file__":str(driver),"__name__":"constant_ablation_replay","evaluate":evaluate}
exec(compile(source,str(driver),"exec"),scope)
with TemporaryDirectory(dir=output.parent) as temp:
    replay=Path(temp)/"replay.json"
    scope["main"](h,archive,*common,robust,previous,runtime,replay)
    raw=read(constant/"riscontro.json","constantReport")
    if replay.read_bytes()!=raw:
        raise ValueError("Published OLS intercept report failed exact replay")
reference=json.loads(raw)
fields={}
for earlier,now in zip(reference["fields"],captured,strict=True):
    if earlier["cells"]!=now["cells"] or earlier["constant"]["p90Dn"]!=now["constantOlsP90"]:
        raise ValueError("Frozen field order or baseline differs")
    for arm in now["arms"]:
        for old,new in zip(earlier["constant"]["synthetic"],arm["synthetic"],strict=True):
            for a,b in zip(old["tests"],new["tests"],strict=True):
                if (a["position"],a["visit"],a["retention"],a["leakage"])!=(
                        b["position"],b["visit"],b["constantOlsRetention"],b["constantOlsLeakage"]):
                    raise ValueError("Archived flux comparison differs")
    fields[earlier["field"]]=now
report=dict(schema="BKL046_ZTF_DIFFUSE_BACKGROUND_ROBUST_CONSTANT_V1",pins=pins,
            previousConstantByteReproduced=True,fieldCount=3,zeroSumChecked=True,
            jointP90Baseline="held-sector constant OLS",absoluteBackgroundValidated=False,
            nativeExecutions=0,scientificClosures=0,fields=fields)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")