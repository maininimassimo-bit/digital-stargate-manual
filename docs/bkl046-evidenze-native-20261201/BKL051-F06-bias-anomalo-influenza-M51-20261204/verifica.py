"""Measure the held-out effect of admitting CAL-074 to an in-memory bias estimate."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).parent
REFERENCE=HERE.parent/"BKL051-F06-bias-anomalo-M51-20261204"
PINS={"source":"ed14a0b9b02bd86c86bebb1ff98f0027df0c95d16072acd19f61b98049ad948c",
      "report":"758780ff6b855949307e7ca856e1a351560335b0511afd1366fef0520ca6298d"}
MODELS=("mean","median")
ALTERNATIVES=("CAL-074","CAL-075")

def verified(file,key):
    raw=file.read_bytes()
    if sha256(raw).hexdigest()!=PINS[key]:
        raise ValueError(f"Different pinned source: {key}")
    return raw

def aggregate(frames,keys,model,np):
    if model=="mean":
        return np.mean(np.stack([frames[k] for k in keys]),axis=0,dtype=np.float64)
    return np.median(np.stack([frames[k] for k in keys]),axis=0)

def metrics(frame,tiles,np):
    row=frame.mean(axis=1)
    centered=row-row.mean()
    square=tiles(frame,np)
    return dict(pixelCenteredRmsAdu=float(np.std(frame,ddof=1)),
                scalarMeanAdu=float(frame.mean()),
                rowMeanCenteredRmsAdu=float(np.std(centered,ddof=1)),
                first64RowOffsetMedianAdu=float(np.median(centered[:64])),
                last64RowOffsetMedianAdu=float(np.median(centered[-64:])),
                median64BlockCenteredRmsAdu=float(np.median([np.std(tile,ddof=1) for tile in square])))

def compare_population(scope,report):
    np,tiles=scope["np"],scope["tiles"]
    frames=scope["full"]
    check=json.loads(verified(REFERENCE/"riscontro.json","report"))
    if set(frames)!=set(check["frameMetadata"]) or len(frames)!=10:
        raise ValueError("Frozen population differs")
    controls=sorted(set(frames)-set(ALTERNATIVES))
    result=[]
    for hold in controls:
        common=[key for key in controls if key!=hold]
        if len(common)!=7 or hold in common:
            raise ValueError("Leakage of held-out control")
        for model in MODELS:
            baseline=aggregate(frames,common,model,np)
            estimates={key:aggregate(frames,[*common,key],model,np) for key in ALTERNATIVES}
            comp={}
            for key,estimate in estimates.items():
                comp[key]=dict(heldOutResidual=metrics(frames[hold]-estimate,tiles,np),
                               changeAgainstSevenReferenceEstimate=metrics(estimate-baseline,tiles,np))
            result.append(dict(heldOut=hold,model=model,commonTraining=common,
                               referenceResidual=metrics(frames[hold]-baseline,tiles,np),alternatives=comp,
                               equalCountEstimateDifference=metrics(estimates["CAL-074"]-estimates["CAL-075"],tiles,np)))
    samenv={}
    for model in MODELS:
        subset=[row for row in result if row["model"]==model]
        def summarize(values):
            return dict(median=float(np.median(values)), minimum=float(np.min(values)),maximum=float(np.max(values)))
        samenv[model]={}
        for key in ALTERNATIVES:
            samenv[model][key]={metric:summarize([row["alternatives"][key]["heldOutResidual"][metric] for row in subset])
                               for metric in ("pixelCenteredRmsAdu","rowMeanCenteredRmsAdu",
                                              "first64RowOffsetMedianAdu","median64BlockCenteredRmsAdu")}
        samenv[model]["equalCountEstimateDifference"]={metric:summarize([row["equalCountEstimateDifference"][metric] for row in subset])
                                for metric in ("rowMeanCenteredRmsAdu","first64RowOffsetMedianAdu","median64BlockCenteredRmsAdu")}
    payload=dict(schema="BKL051_F06_M51_EXCEPTIONAL_BIAS_HELD_OUT_INFLUENCE_V1",pins=PINS,
                 windowMeaning="Each of the eight reference frames is held out once, with seven common training frames and one alternate",
                 folds=result,summary=samenv,foldsReuseAcquisitions=True,operationalMasterWritten=False,
                 medianRecommendationQualified=False,scienceCalibrationsQualified=False,nativeExecutions=0,scientificClosures=0)
    encoded=json.dumps(payload,sort_keys=True,allow_nan=False,indent=2)+"\n"
    with report.open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)

def main():
    report=Path(sys.argv[1]).resolve()
    file=REFERENCE/"verifica.py"
    source=verified(file,"source").decode("utf-8-sig")
    boundary='    reference=[key for key in sorted(selected) if key not in PAIR]'
    if source.count(boundary)!=1:
        raise ValueError("Pinned frame read boundary differs")
    source=source.replace(boundary,"    compare_population(globals()|locals(),report)\n    return\n"+boundary)
    sys.argv=[str(file),str(report)]
    exec(compile(source,str(file),"exec"),{"__name__":"__main__","__file__":str(file),"compare_population":compare_population})

if __name__=="__main__":
    main()
