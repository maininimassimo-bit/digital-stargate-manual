"""Compare the median and trimmed mean on matched external CFA windows."""
from collections import defaultdict
from hashlib import sha256
import json
from math import floor, isfinite
from pathlib import Path
import random

SOURCE=Path("O:/BKL046-CFA-fondo-finestre-esterne-due-campi-20261203")
PINS={
    "ic1805":"14328f1c93a3ec0a8cf4a85104996adf37b335b6bdedf16c63cd93579a119ebf",
    "m8-m20":"3c900df9cbe17349ea7a782f9a96561f6f62236650d17d2b7da8e85d9042ddf2",
}
METHODS=("median","trimmedMean10")
N=4096
SEED=4603


def quantile(values,fraction):
    ordered=sorted(values)
    index=(len(ordered)-1)*fraction
    left=floor(index)
    return ordered[left]+(ordered[min(left+1,len(ordered)-1)]-ordered[left])*(index-left)


def delta(rows):
    median,trimmed=zip(*rows,strict=True)
    return quantile(trimmed,.9)-quantile(median,.9)


def window_values(window):
    if window["status"]!="MEASURED":
        return None,None
    metrics=[window["metrics"][method] for method in METHODS]
    residual=tuple(abs(row["heldMedianADU"]) for row in metrics)
    wing=tuple(None if row["wingFraction"] is None or row["wingIfShiftedToOutsideMedian"] is None
               else 100*abs(row["wingIfShiftedToOutsideMedian"]-row["wingFraction"]) for row in metrics)
    assert all(isfinite(x) for x in residual)
    if any(x is None for x in wing):
        return residual,None
    assert all(isfinite(x) for x in wing)
    return residual,wing


def values_by_star(rows,index,*,require_all_wings=False):
    grouped=defaultdict(list)
    by_slice=defaultdict(list)
    seen=set()
    for row in rows:
        if row["status"]!="MEASURED":
            continue
        for window in row["windows"]:
            if require_all_wings and (window["status"]!="MEASURED" or any(
                row["wingFraction"] is None or row["wingIfShiftedToOutsideMedian"] is None
                for row in window["metrics"].values()
            )):
                continue
            value=window_values(window)[index]
            if value is None:
                continue
            star=str(row["star"])
            cell=(row["calibration"],row["parity"],*window["center"])
            key=(star,*cell)
            assert key not in seen
            seen.add(key)
            grouped[star].append(value)
            by_slice[("calibration",str(cell[0]))].append(value)
            by_slice[("parity",cell[1])].append(value)
            by_slice[("direction",f"{cell[2]},{cell[3]}")].append(value)
    return grouped,by_slice


def measure(grouped,by_slice):
    samples=[grouped[star] for star in sorted(grouped)]
    pooled=[row for block in samples for row in block]
    rng=random.Random(SEED)
    differences=[]
    for _ in range(N):
        sample=[row for block in rng.choices(samples,k=len(samples)) for row in block]
        differences.append(delta(sample))
    omissions=[delta([row for index,block in enumerate(samples) if index!=omitted for row in block])
               for omitted in range(len(samples))]
    return dict(stars=len(samples),windows=len(pooled),medianP90=quantile([row[0] for row in pooled],.9),
                trimmedMeanP90=quantile([row[1] for row in pooled],.9),
                pointDeltaTrimmedMinusMedian=delta(pooled),
                pairedStarBootstrapP025=quantile(differences,.025),pairedStarBootstrapP975=quantile(differences,.975),
                fractionBootstrapTrimmedLower=sum(value<0 for value in differences)/N,
                leaveOneStarOutDeltaMin=min(omissions),leaveOneStarOutDeltaMax=max(omissions),
                descriptiveSlices=[dict(group=group,value=value,windows=len(rows),delta=delta(rows))
                                   for (group,value),rows in sorted(by_slice.items())])


def main():
    report={}
    for field,pin in PINS.items():
        raw=(SOURCE/(field+".json")).read_bytes()
        assert sha256(raw).hexdigest()==pin
        original=json.loads(raw)
        assert original["baselineReproduced"] and original["nativeExecutions"]==0
        residual=measure(*values_by_star(original["rows"],0))
        wing=measure(*values_by_star(original["rows"],1))
        for method,result in zip(METHODS,(residual["medianP90"],residual["trimmedMeanP90"]),strict=True):
            assert abs(result-original["summary"][method]["heldAbsoluteMedianResidualP90ADU"])<1e-8
        wing_all=measure(*values_by_star(original["rows"],1,require_all_wings=True))
        report[field]=dict(sourceSha256=pin,residualP90ADU=residual,wingShiftP90PercentagePoints=wing,
                           wingShiftP90AllMethodsCommonPercentagePoints=wing_all)
    output=dict(schema="BKL046_CFA_EXTERNAL_SKY_MATCHED_STAR_RESAMPLING_V1",seed=SEED,bootstrapDraws=N,
                samplingUnit="star within field; preserves all available calibration/parity/window rows",
                analysisScope="Sensitivity of the existing two fields; the same mosaics are reused.",
                deltaDefinition="trimmed mean minus median",independentSkyTruth=False,
                nativeExecutions=0,scientificClosures=0,fields=report)
    print(json.dumps(output,indent=2,sort_keys=True,allow_nan=False))

if __name__=="__main__":
    main()
