"""Compare observed ZTF contrasts using night-excluded background references."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys
import tempfile


PINS={
    "contrasti.py":"59fb95288386371cad68f71a4d7beca619b1e3a7ccd5f6e1db892a4d4357cc5a",
    "riscontro.json":"fe945a02fd9da85e52f14058298dbdbb01d63f0856a6297972d596610004b4cc",
}
SITE='    cases = []'
CALL='    observe(field, np, tools, xs, ys, design, original, factor, masks, residual, baseline, models)\n'


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pinned(path):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==PINS[path.name],"SOURCE_PIN:"+path.name)
    return raw


def main(root,work):
    model=root/"BKL046-ZTF-Fondo-Contrasti-Osservati-20261207"
    source=pinned(model/"contrasti.py").decode("utf-8-sig")
    previous=json.loads(pinned(model/"riscontro.json"))
    need(source.count(SITE)==1 and previous["noSyntheticSignalAdded"]
         and previous["heldNightMaskIndependenceChecked"],"REPLAY_SCOPE")
    paths=(
        "BKL046-ZTF-Filamenti-Forma-Maschera-20261207/fonti",
        "BKL046-ZTF-Fondo-Guadagno-Notti-20261207",
        "BKL046-ACS-WFC-runtime-7.2.0",
        "BKL046-ZTF-Filamenti-Iniezione-Pixel-20261207",
        "BKL046-ZTF-Filamenti-Maschera-Da-Altre-Notti-20261207",
        "BKL046-ZTF-Filamenti-Campo-Indipendente-20261207",
        "BKL046-ZTF-Filamenti-Segnale-Spurio-Maschera-20261207",
        "BKL046-ZTF-Filamenti-Accordo-Tre-Notti-20261207",
        "BKL046-ZTF-Filamenti-Trasferimento-Morfologie-20261207",
    )
    fields={}

    def observe(field,np,tools,xs,ys,design,original,factor,masks,residual,baseline,models):
        stack=original*factor[:,None]
        need(len(stack)==4 and masks[0].sum()==0,"NIGHT_OR_MASK_SCOPE")
        candidates={}
        max_difference_after_plane=0.
        unmasked=np.zeros(len(xs),dtype=bool)
        for rule,panel in zip(("unmasked","twoOfThree","threeOfThree"),masks,strict=True):
            legacy=models[rule]*factor[:,None]
            frames={}
            for estimator,reduce in (("mean",np.mean),("median",np.median)):
                result=[]
                for hold in range(len(stack)):
                    indices=[i for i in range(len(stack)) if i!=hold]
                    other=reduce(stack[indices],axis=0)
                    # Use the donor map to estimate the nuisance plane, then add it
                    # back so the output is a corrected image in the original scale.
                    centered=residual(stack[hold]-other,design,panel[hold])
                    need(centered is not None,"DIFFERENTIAL_TRAINING_SUPPORT")
                    result.append(centered+other)
                frames[estimator]=np.array(result)
                remaining=max(float(np.max(np.abs(residual(change,design,unmasked))))
                              for change in frames[estimator]-legacy)
                need(remaining<1e-9,"DIFFERENCE_NOT_AFFINE")
                max_difference_after_plane=max(max_difference_after_plane,remaining)
            candidates[rule]=(legacy,frames)
        cases=[]
        for key,row in baseline["cases"].items():
            width=int(key.split("/")[-1].removesuffix("px"))
            aperture=tools["filament"](xs,ys,row["centerXY"],width)>=np.exp(-2.)
            need(aperture.sum()==row["apertureCommonCells"],"APERTURE_SCOPE")
            if aperture.sum()<4:
                continue
            results={}
            for rule,(legacy,frames) in candidates.items():
                reference=legacy[:,aperture].mean(axis=1)
                def summarize(values):
                    return float(np.median([abs(a-b) for a,b in combinations(values,2)]))
                prior=float(previous["fields"][field]["cases"][
                    next(i for i,rec in enumerate(previous["fields"][field]["cases"]) if rec["profile"]==key)
                ]["scores"][rule]["pairAbsContrastDifferenceMedian"])
                need(abs(summarize(reference)-prior)<1e-12,"LEGACY_PHOTOMETRIC_REPLAY")
                results[rule]={}
                for estimator,images in frames.items():
                    value=images[:,aperture].mean(axis=1)
                    distance=summarize(value)
                    results[rule][estimator]=dict(
                        repeatedNightDifference=distance,originalNightDifference=prior,
                        improved=bool(distance<prior-1e-12),worsened=bool(distance>prior+1e-12),
                        contrasts=value.tolist(),priorContrasts=reference.tolist(),
                        signsChanged=int((np.sign(value)!=np.sign(reference)).sum()))
            cases.append(dict(profile=key,applicableCells=int(aperture.sum()),results=results))
        need(len(cases)==previous["fields"][field]["measured"],"FIELD_CASE_SCOPE")
        summary={}
        for rule in candidates:
            summary[rule]={}
            for estimator in ("median","mean"):
                items=[row["results"][rule][estimator] for row in cases]
                summary[rule][estimator]=dict(cases=len(items),
                    improved=sum(row["improved"] for row in items),
                    worsened=sum(row["worsened"] for row in items),
                    signsChanged=sum(row["signsChanged"] for row in items))
        fields[field]=dict(cases=cases,summary=summary,maximumDifferenceAfterCommonPlaneRemoval=max_difference_after_plane)

    namespace={"__name__":"m20_observed_diff","observe":observe}
    exec(compile(source.replace(SITE,CALL+SITE),str(model/"contrasti.py"),"exec"),namespace)
    with tempfile.TemporaryDirectory(dir=work,prefix="observed-") as directory:
        replay=namespace["main"](*(root/name for name in paths),Path(directory))
    need(replay==previous and set(fields)=={"M20","Orion","Cygnus"},"OBSERVED_REPLAY")
    return dict(schema="BKL046_ZTF_OBSERVED_DIFFERENTIAL_BACKGROUND_V1",pins=PINS,
                medianOrMeanDonorsExcludeHeldNight=True,zeroPointNormalized=True,
                rawObservedOnly=True,absoluteTruthAvailable=False,fields=fields,
                nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    for name,row in report["fields"].items():
        print(name,json.dumps(row["summary"],sort_keys=True))
