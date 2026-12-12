from hashlib import sha256
import json
from pathlib import Path
import statistics
import sys


def load(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {path.name}")
    return json.loads(raw)


def main():
    directory,archive=map(Path,sys.argv[1:])
    grid=load(archive/"BKL046-N11B-F660N-scala-spaziale-20261203"/"riscontro.json",
              "06acd30bf6c3add43db77f0099a5a98b7a8821a8fd18eb527792cdad06cde5cf")
    fiber=load(archive/"BKL046-N11B-t30-F660N-singole-esposizioni-20261203"/"riscontro.json",
               "dfd25cbc29404356efa9f16667f6be55cfe3562cdb9e1aed344398144a8cc295")
    geo=load(archive/"BKL046-N11B-F660N-fondo-geocoronale-20261203"/"riscontro.json",
             "6a86db74cb9572e1bc4e4bcd76da2e23a28e8ee8e1f23b5ca8ad36144634a92f")
    nominal=.05**2
    bands=("f658n","f660n")

    def adjusted(inputs,meta):
        return {name:value*meta[name]["detectorAreaArcsec2"]/nominal for name,value in inputs.items()}

    def aggregate(inputs,meta,band):
        return {visit:statistics.mean(v for name,v in inputs.items()
                if meta[name]["visit"]==visit and meta[name]["filter"]==band) for visit in ("01","02")}

    diffuse=[]
    for row in grid["rows"]:
        if row["data"] is None:
            continue
        corrected=adjusted(row["data"]["perExposure"],grid["exposures"])
        by_band={band:aggregate(corrected,grid["exposures"],band) for band in bands}
        ratios={band:pair["02"]/pair["01"] for band,pair in by_band.items()}
        pair_delta={band:pair["02"]-pair["01"] for band,pair in by_band.items()}
        diffuse.append(dict(isMainScienceCenter=row["isMainScienceCenter"],coordinates=row["offsetEastNorthArcsec"],
                            oldRatios=row["data"]["ratio02Over01"],correctedMean=by_band,
                            correctedRatios=ratios,correctedDelta=pair_delta))
    summary={}
    grid_only=[row for row in diffuse if not row["isMainScienceCenter"]]
    if len(grid_only)!=87:
        raise ValueError("Unexpected common support")
    for band in bands:
        numbers=[row["correctedRatios"][band] for row in grid_only]
        summary[band]=dict(min=min(numbers),median=statistics.median(numbers),max=max(numbers))

    corrected_fiber=[]
    for case in fiber["comparisons"]:
        if case["status"]!="MEASURED":
            continue
        keys=("apertureMean","annularMedian","contrast")
        by_key={}
        for key in keys:
            original={name:value[key] for name,value in case["exposureValues"].items()}
            visits=aggregate(adjusted(original,fiber["exposures"]),fiber["exposures"],case["filter"])
            by_key[key]=visits["02"]/visits["01"]
        corrected_fiber.append(dict(filter=case["filter"],seeing=case["seeing"],
                                    supportThreshold=case["supportThreshold"],correctedRatios=by_key))
    upper=max(row["expectedExcessRatio"] for row in geo["smoothContinuum"]+geo["geocoronalLine"])
    compatible_positive=sum(row["correctedDelta"]["f658n"]>=0 and
                            row["correctedDelta"]["f660n"]<=upper*row["correctedDelta"]["f658n"] for row in grid_only)
    report=dict(schema="BKL046_N11B_FLC_DIFFUSE_NOMINAL_PIXEL_AREA_REVISION_V1",
                diffuseUsesNominalPixelArea=nominal,gridSummary=summary,grid=diffuse,fiber=corrected_fiber,
                f658nNonpositiveCorrectedChanges=sum(row["correctedDelta"]["f658n"]<=0 for row in grid_only),
                sharedBackgroundModelStillCompatible=compatible_positive,aperturesTested=len(grid_only),
                absoluteFluxQualified=False,nativeExecutions=0)
    with (directory/"riscontro-diffuso.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()