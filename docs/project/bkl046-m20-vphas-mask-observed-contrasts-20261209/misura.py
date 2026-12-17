"""Transfer independent VPHAS mask controls to the frozen observed contrast pairs."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

archive,root,mask_package,runtime,output=map(Path,sys.argv[1:])
pins={
    "realCode":"7b7d83ca8a5ec6aa99abcbfe366503b12147d38b887638416559813d05133fe4",
    "realReport":"4ca03d4fb54e7f75f6165a08931a47f70102ed74d7cbf1e9a5c2bef2944fd952",
    "maskReport":"e4df1fe8e9cd077a9840c985e6893431a070b452e4c1c88c76c21e4d0f92b4d1",
}
leaf="BKL046-ZTF-Fondo-Residui-M20-"
common=[root/"BKL046-ZTF-Fondo-Residui-Trasferimento-20261209",
        root/"BKL046-ZTF-Fondo-Residui-Correlati-20261209"]
common.extend(root/(leaf+x+"-20261209") for x in ("1800","DQ-Sky","Previsione-Cielo","Protezione-Cielo",
    "Protezione-SHASSA","Protezione-VPHAS","Alternativi-VPHAS","Alternativi-Science","Modello-Differenziale",
    "Modello-Robusto"))
prior=root/(leaf+"Contrasto-Reale-VPHAS-20261209")


def read(path,key):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"Pin differs: {key}")
    return raw


vphas=json.loads(read(mask_package/"riscontro.json","maskReport"))
mask_arms={a["mask"]:a for a in vphas["arms"] if a["multiplier"]==1. and a["mask"]!="none"}
if len(mask_arms)!=4 or not vphas["referenceUsesNoZtfIntensity"] or not vphas["maskedTrainingOnly"]:
    raise ValueError("Frozen masks differ")
measured=[]


def compute(np,sectors,design,incidence,constraints,operator,scope,pred,visits,contrasts,robust_fit,
            ranks,huber):
    if vphas["cells"]!=len(sectors) or vphas["referenceRankableCells"]!=int(scope["union"].sum()):
        raise ValueError("Reference support differs")
    for name,arm in mask_arms.items():
        indices=arm["maskedCells"]
        if len(indices)!=24 or len(set(indices))!=24 or not scope["union"][indices].all():
            raise ValueError("Mask leaves frozen reference support")
        kind,which=name.split("/")
        key={"ha":"ha_score","continuumResidual":"residual_score"}[kind]
        scores={i:float(np.nanmedian((scope["env"] if scope["primary"][i] else scope["alternate"])[key][scope["selected"][i]]))
                for i in np.flatnonzero(scope["union"])}
        ranking=sorted(scores,key=lambda i:(scores[i],*scope["centres"][i].tolist()))
        if indices!=(ranking[-24:] if which=="bright" else ranking[:24]):
            raise ValueError("Reference rule cannot reproduce the frozen mask")
        mask=np.zeros(len(sectors),dtype=bool)
        mask[indices]=True
        correction=np.empty_like(visits)
        for k in range(4):
            test=sectors==k
            train=(~test)&(~mask)
            matrix=np.kron(operator,design[train])
            coefficients,_=robust_fit(matrix,contrasts[:,train].reshape(-1),1.)
            correction[:,test]=(constraints@coefficients.reshape(3,design.shape[1]))@design[test].T
        np.testing.assert_allclose(correction.sum(axis=0),0,atol=1e-10,rtol=0.)
        new=[pred["loss"](r) for r in contrasts-incidence@correction]
        np.testing.assert_array_equal(new,arm["heldP90"])
        packages=[]
        for rank in ranks:
            comparisons=[]
            for row in rank["outcomes"]:
                hi,lo=row["bright"],row["faint"]
                if sectors[hi]!=sectors[lo] or sectors[hi]!=row["sector"]:
                    raise ValueError("Pair was not held out jointly")
                raw=visits[:,hi]-visits[:,lo]
                sample=raw-(correction[:,hi]-correction[:,lo])
                fixed=raw-(huber[:,hi]-huber[:,lo])
                np.testing.assert_array_equal(raw,row["raw"]["contrastDn"])
                np.testing.assert_array_equal(fixed,row["huber1"]["contrastDn"])
                np.testing.assert_allclose(sample.mean(),raw.mean(),atol=1e-9,rtol=0.)
                mad=float(np.median(abs(sample-np.median(sample))))
                span=float(np.ptp(sample))
                changes=mad-row["huber1"]["temporalMadDn"]
                comparisons.append(dict(bright=hi,faint=lo,sector=row["sector"],maskedPairCells=int(mask[hi])+int(mask[lo]),
                    contrastDn=sample.tolist(),mad=mad,unmaskedHuberMad=row["huber1"]["temporalMadDn"],
                    madChange=changes,span=span,unmaskedHuberSpan=row["huber1"]["temporalSpanDn"],
                    positive=int(np.count_nonzero(sample>0)),unmaskedHuberPositive=row["huber1"]["positiveVisits"]))
            if not rank["supportQualified"]:
                raise ValueError("Previous pair support differs")
            packages.append(dict(rank=rank["rank"],n=len(comparisons),pairs=comparisons,
                summary=dict(madDecreased=sum(r["madChange"] < -1e-10 for r in comparisons),
                             madIncreased=sum(r["madChange"] > 1e-10 for r in comparisons),
                             medianMad=float(np.median([r["mad"] for r in comparisons])),
                             medianUnmaskedHuberMad=float(np.median([r["unmaskedHuberMad"] for r in comparisons])),
                             medianSpan=float(np.median([r["span"] for r in comparisons])),
                             medianUnmaskedHuberSpan=float(np.median([r["unmaskedHuberSpan"] for r in comparisons])),
                             allPositive=sum(r["positive"]==4 for r in comparisons),
                             unmaskedHuberAllPositive=sum(r["unmaskedHuberPositive"]==4 for r in comparisons))))
        measured.append(dict(mask=name,heldP90Ratio=arm["maxHeldP90Ratio"],ranks=packages))

driver=prior/"misura.py"
source=read(driver,"realCode").decode()
needle='    report = dict(schema=plan["schema"],'
if source.count(needle)!=1:
    raise ValueError("Different contrast output boundary")
hook='    compute(np,sectors,design,incidence,constraints,operator,scope,pred,visits,contrasts,robust_fit,ranks,huber)\n'
with TemporaryDirectory(dir=output.parent) as temp:
    replay=Path(temp)/"replay.json"
    old=sys.argv
    try:
        sys.argv=[str(driver),*map(str,(archive,*common,runtime,replay))]
        exec(compile(source.replace(needle,hook+needle),str(driver),"exec"),
             {"__file__":str(driver),"__name__":"__main__","compute":compute})
    finally:
        sys.argv=old
    if replay.read_bytes()!=read(prior/"riscontro.json","realReport"):
        raise ValueError("Previous real-contrast report failed exact replay")

if len(measured)!=4 or any([rank["n"] for rank in arm["ranks"]]!=[27,22] for arm in measured):
    raise ValueError("Frozen observed contrast roster differs")
report=dict(schema="BKL046_M20_VPHAS_MASK_OBSERVED_CONTRAST_TRANSFER_V1",pins=pins,
            priorByteReproduced=True,referenceUsesNoZtfIntensity=True,meanByConstructionPreserved=True,
            maskedOnlyDuringFit=True,absoluteFluxValidated=False,productionRuleQualified=False,
            nativeExecutions=0,scientificClosures=0,arms=measured)
with output.open("x",encoding="utf-8",newline="\n") as writer:
    json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
    writer.write("\n")