"""Combine independent VPHAS+ masks with the zero-sum inter-visit M20 fit."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

archive,root,runtime,output=map(Path,sys.argv[1:])
pins={
    "vphasCode":"54c5a477d90b3f8dd4f591daabbd757fe647ca57b67735220de3ba52f3e7e8ea",
    "vphasReport":"b191f5410ccd189d8f1eeb0c6e1ae19e6f1ef172799f122d913946408d9d6b49",
    "vphasAcquisition":"9bdbc736d997241969bddf1149afd7f4803993312c63fe48027c917ae3b46c71",
    "robustCode":"c594d13075e0e211783f1dc9534d44de9eabdf509e0c613e69895f9255b75cb3",
    "robustReport":"04179e11b91c4aef7c9439c6241acb1141306480ccf07ac5956bec7d7d13cae3",
}
common=[
    root/"BKL046-ZTF-Fondo-Residui-Trasferimento-20261209",
    root/"BKL046-ZTF-Fondo-Residui-Correlati-20261209",
]
leaf="BKL046-ZTF-Fondo-Residui-M20-"
common.extend(root/(leaf+x+"-20261209") for x in ("1800","DQ-Sky","Previsione-Cielo"))
protection,shassa,vphas,previous,science,joint,robust=(root/(leaf+x+"-20261209") for x in
    ("Protezione-Cielo","Protezione-SHASSA","Protezione-VPHAS","Alternativi-VPHAS","Alternativi-Science",
     "Modello-Differenziale","Modello-Robusto"))


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


def run(program,driver,args,scope):
    old=sys.argv
    try:
        sys.argv=[str(driver),*map(str,args)]
        exec(compile(program,str(driver),"exec"),dict(scope,__file__=str(driver)))
    finally:
        sys.argv=old


state={}
rankings={}
geometry={}
def capture(kind,rank,centres,sector):
    if kind in rankings:
        raise ValueError("Repeated reference ranking")
    rankings[kind]=list(map(int,rank))
    geometry[kind]=centres.tolist(),sector.tolist()


with TemporaryDirectory(dir=output.parent) as temp:
    temporary=Path(temp)
    vphas_script=science/"misura.py"
    source=read(vphas_script,"vphasCode").decode()
    token="        ranking = sorted(scores,key=lambda i:(scores[i],*centres[i].tolist()))"
    if source.count(token)!=1:
        raise ValueError("Different VPHAS+ ranking boundary")
    source=source.replace(token,token+"\n        capture(kind,ranking,centres,pred['sector'])")
    path=temporary/"reference.json"
    run(source,vphas_script,[archive,*common,protection,shassa,vphas,previous,runtime,path,pins["vphasAcquisition"]],
        {"capture":capture})
    vr=read(science/"riscontro.json","vphasReport")
    if path.read_bytes()!=vr or not json.loads(vr)["referenceSupportQualified"]:
        raise ValueError("VPHAS+ product did not reproduce")
    path=temporary/"robust.json"
    robust_script=robust/"misura.py"
    source=read(robust_script,"robustCode").decode()
    run(source+"\nexport(globals())\n",robust_script,[archive,*common,joint,runtime,path],{"export":lambda g: state.update(g)})
    rr=read(robust/"riscontro.json","robustReport")
    if path.read_bytes()!=rr:
        raise ValueError("Robust differential product did not reproduce")

np,env,sector,design,operator,constraint,incidence,visit,contrast,pred,base_p90,robust_fit,injections=(
    state[x] for x in ("np","env","sector","design","operator","constraint","incidence","visit","contrast",
                       "pred","base_p90","robust_fit","injections"))
if set(rankings)!={"ha","continuumResidual"}:
    raise ValueError("Frozen reference ranking roster differs")
for kind,ranking in rankings.items():
    if len(ranking)!=len(set(ranking)) or len(ranking)!=124 or geometry[kind]!=(env["centres"].tolist(),sector.tolist()):
        raise ValueError("Reference/visit common geometry differs")


def correction(data,multiplier,mask):
    result=np.empty_like(visit)
    iterations=[]
    training=[]
    for k in range(4):
        test=sector==k
        train=(~test)&(~mask)
        binary=np.kron(operator,design[train])
        beta,count=robust_fit(binary,data[:,train].reshape(-1),multiplier)
        result[:,test]=(constraint@beta.reshape(3,3))@design[test].T
        iterations.append(count)
        training.append(int(train.sum()))
    np.testing.assert_allclose(result.sum(axis=0),0,rtol=0,atol=1e-9)
    np.testing.assert_allclose(env["cycles"](incidence@result),0,rtol=0,atol=1e-9)
    return result,iterations,training


selections={"none":[]}
for name,rank in rankings.items():
    n=len(rank)//5
    selections[name+"/bright"]=rank[-n:]
    selections[name+"/faint"]=rank[:n]

reports=[]
baseline={a["huberThresholdTrainingScale"]:a for a in json.loads(rr)["arms"]}
for name,chosen in selections.items():
    mask=np.zeros(len(sector),dtype=bool)
    mask[chosen]=True
    for multiplier in (None,1.):
        observed,_,training=correction(contrast,multiplier,mask)
        p90=np.array([pred["loss"](r) for r in contrast-incidence@observed])
        if name=="none":
            np.testing.assert_array_equal(p90,baseline[multiplier]["p90Dn"])
        recovered=[]
        for position,host,aperture,data,edges in injections:
            simulated,_,_=correction(edges,multiplier,mask)
            after=(data-simulated-(visit-observed))[:,aperture].sum(axis=1)
            before=(data-visit)[:,aperture].sum(axis=1)
            np.testing.assert_allclose(after.sum(),before.sum(),rtol=0,atol=1e-9)
            if host<0:
                np.testing.assert_allclose(after,before,rtol=0,atol=1e-9)
                continue
            ratio=after/before[host]
            leakage=float(np.max(np.abs(np.delete(ratio,host))))
            recovered.append(dict(position=position,visit=host,retained=float(ratio[host]),
                                  maxLeakage=leakage,passThreshold=bool(ratio[host]>=.9 and leakage<=.05)))
        if name=="none":
            np.testing.assert_array_equal([r["retained"] for r in recovered],
                                          [r["retention"] for r in baseline[multiplier]["singleVisitChecks"]])
        p90ratio=float((p90/base_p90).max())
        reports.append(dict(mask=name,maskedCells=chosen,trainingCells=training,multiplier=multiplier,
                            heldP90=p90.tolist(),maxHeldP90Ratio=p90ratio,passP90=p90ratio<=1.1,
                            passesAll=p90ratio<=1.1 and all(r["passThreshold"] for r in recovered),transients=recovered))
report=dict(schema="BKL046_M20_VPHAS_JOINT_DIFFERENTIAL_MASK_V1",pins=pins,cells=len(sector),
            referenceRankableCells=124,maskedTrainingOnly=True,referenceUsesNoZtfIntensity=True,
            priorReportsReplayed=True,sharedSignalAndSumInvariants=True,arms=reports,
            productionRuleQualified=False,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")