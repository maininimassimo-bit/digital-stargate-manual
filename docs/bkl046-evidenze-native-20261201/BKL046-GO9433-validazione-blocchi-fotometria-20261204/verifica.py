"""Compare GO-9433 predictive error when entire detector pixel blocks are withheld."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "BKL046-GO9433-sensibilita-centroidi-fotometria-20261204"
PINS = {
    "verifica.py":"1ed8c7f0790f628e8cc2b9f4fcb73037d0c2061affc0ecd5b543ed91d8299b19",
    "riscontro.json":"6739ee5b834648f69158719e74756226697c8ad4aad28169a7c3602922d305e8",
}
TILES = (3,5)


def read(name):
    raw=(PREVIOUS/name).read_bytes()
    if sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError(f"Previous evidence changed: {name}")
    return raw


def blocked(np, design, data, xx, yy):
    result = {}
    null = np.delete(design,2,axis=1)
    for size in TILES:
        u,v=(xx//size).astype(int),(yy//size).astype(int)
        discarded=[]
        folds=[]
        for i,j in sorted(set(zip(u.tolist(),v.tolist()))):
            test=(u==i)&(v==j)
            train=~test
            full_weights,_,rank_a,_=np.linalg.lstsq(design[train],data[train],rcond=None)
            null_weights,_,rank_b,_=np.linalg.lstsq(null[train],data[train],rcond=None)
            if rank_a!=design.shape[1] or rank_b!=null.shape[1]:
                discarded.append([i,j])
                continue
            full_error=data[test]-design[test]@full_weights
            null_error=data[test]-null[test]@null_weights
            folds.append(dict(tile=[i,j], pixels=int(test.sum()), full=float(full_error@full_error),
                              null=float(null_error@null_error)))
        result[str(size)]=dict(folds=folds, rankDiscarded=discarded)
    return result


def compare_records(records):
    output={}
    for group in sorted({record["evidenceClass"] for record in records}):
        rows=[item for record in records if record["evidenceClass"]==group for item in record["measurements"]]
        output[group]={}
        for seconds in (10,340):
            frames=[item for item in rows if item["seconds"]==seconds]
            output[group][str(seconds)]={}
            for tile in map(str,TILES):
                metrics=[]
                for frame in frames:
                    fold_maps=[]
                    for mode in ("fixed","shifted"):
                        by_tile=frame[mode]["blocked"][tile]["folds"]
                        fold_maps.append({tuple(row["tile"]):row for row in by_tile})
                    keys=set(fold_maps[0])&set(fold_maps[1])
                    if not keys:
                        continue
                    if any(fold_maps[0][key]["pixels"]!=fold_maps[1][key]["pixels"] for key in keys):
                        raise ValueError("Held-out geometry differs")
                    paired=[(sum(row[key]["full"] for key in sorted(keys)),sum(row[key]["null"] for key in sorted(keys)))
                            for row in fold_maps]
                    fixed_with,fixed_without=paired[0]
                    local_with,local_without=paired[1]
                    metrics.append(dict(
                        folds=len(keys), unavailable=len(set(fold_maps[0])^set(fold_maps[1])),
                        fixedThirdPredictiveBenefitPercent=100*(1-fixed_with/fixed_without),
                        variedThirdPredictiveBenefitPercent=100*(1-local_with/local_without),
                        centroidTermsPredictiveBenefitPercent=100*(1-local_with/fixed_with)))
                output[group][str(seconds)][tile]=dict(
                    frames=len(metrics), keptFolds=sum(row["folds"] for row in metrics),
                    unmatchedFolds=sum(row["unavailable"] for row in metrics),
                    fixedThirdBetter=sum(row["fixedThirdPredictiveBenefitPercent"]>0 for row in metrics),
                    variedThirdBetter=sum(row["variedThirdPredictiveBenefitPercent"]>0 for row in metrics),
                    centroidTermsBetter=sum(row["centroidTermsPredictiveBenefitPercent"]>0 for row in metrics),
                    fixedThirdMedianPercent=median(row["fixedThirdPredictiveBenefitPercent"] for row in metrics),
                    variedThirdMedianPercent=median(row["variedThirdPredictiveBenefitPercent"] for row in metrics),
                    centroidTermsMedianPercent=median(row["centroidTermsPredictiveBenefitPercent"] for row in metrics))
    return output


def main():
    report,scratch=map(Path,sys.argv[1:])
    if scratch.drive!="O:" or scratch.exists():
        raise ValueError("Scratch must be a new file on O:")
    text=read("verifica.py").decode()
    pivot="    start=module.index("
    if text.count(pivot)!=1:
        raise ValueError("Changed fit extension point")
    text=text.replace(pivot,'''    module=replace(module,"inferredParentShiftPixels=inferred_shifts)",
                   'inferredParentShiftPixels=inferred_shifts,'
                   'blocked=BLOCKED(np,design,data,(x-origin[0])[use],(y-origin[1])[use]))')
'''+pivot)
    old="__name__=\"centroid_sensitivity\",MODEL_STEP=MODEL_STEP)"
    if text.count(old)!=1:
        raise ValueError("Changed fit namespace")
    text=text.replace(old,"__name__=\"centroid_sensitivity\",MODEL_STEP=MODEL_STEP,BLOCKED=BLOCKED)")
    scope=dict(__file__=str(PREVIOUS/"verifica.py"),__name__="blocked_photometry",BLOCKED=blocked)
    exec(compile(text,scope["__file__"],"exec"),scope)
    fit=scope["compile_fit"]()
    original=sys.argv
    try:
        sys.argv=[original[0],str(scratch)]
        fit()
        records=json.loads(scratch.read_bytes())
    finally:
        sys.argv=original
        scratch.unlink(missing_ok=True)
    without_blocks = [
        dict(row,measurements=[dict(item,**{mode:{key:value for key,value in item[mode].items() if key!="blocked"}
                                           for mode in ("fixed","shifted")}) for item in row["measurements"]])
        for row in records]
    if without_blocks!=json.loads(read("riscontro.json"))["records"]:
        raise ValueError("Frozen in-sample fit changed")
    result=dict(schema="BKL046_GO9433_BLOCKED_PIXEL_PREDICTIVE_CHECK_V1", pins=PINS, pixelTileWidths=TILES,
                summary=compare_records(records), records=records, inSampleMeasurementsUnchanged=True,
                observationalIndependenceQualified=False, fullCovarianceQualified=False,
                falseSplitRateQualified=False, nativeExecutions=0, scientificClosures=0)
    with report.open("x",encoding="utf-8") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")
    print(json.dumps(result["summary"]))


if __name__=="__main__":
    main()
