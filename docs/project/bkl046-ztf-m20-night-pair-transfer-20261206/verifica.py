"""M20 calibration-offset transfer across disjoint night pairs on pinned Gaia support."""
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).parent

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def p90(values):
    seq=sorted(abs(x) for x in values)
    coordinate=(len(seq)-1)*0.9
    i=int(coordinate)
    j=min(i+1,len(seq)-1)
    return seq[i]+(seq[j]-seq[i])*(coordinate-i)

def group(row):
    return sum(row["sector"]) % 2

def index_pair(pair):
    delta=pair["fitsMagZp"][1]-pair["fitsMagZp"][0]
    rows={}
    for row in pair["rows"]:
        if not (row["inApertureBaseline"] and not row["inBothImageGuardedControls"]):
            continue
        sid=row["gaiaSource"]
        raw=row["rawDifferenceMag"]
        corrected=row["zeropointDifferenceMag"]
        require(sid.isascii() and sid.isdigit() and sid not in rows,"DUPLICATE_OR_INVALID_GAIA_ID")
        require(isfinite(raw) and isfinite(corrected) and isclose(raw+delta,corrected,abs_tol=1e-12,rel_tol=0),
                "FITS_ZEROPOINT_NOT_REPRODUCED")
        rows[sid]=row
    old=pair["summary"]["apertureOutsideGuarded"]
    require(len(rows)==old["stars"],"FROZEN_SAMPLE_COUNT")
    for g, expected in enumerate(old["folds"]):
        train=[row for row in rows.values() if group(row)==g]
        test=[row for row in rows.values() if group(row)!=g]
        raw_offset=median(row["rawDifferenceMag"] for row in train)
        require(len(train)==expected["ntrain"] and len(test)==expected["ntest"],"FROZEN_FOLD_COUNT")
        require(isclose(p90([r["zeropointDifferenceMag"] for r in test]),expected["zeropointOnly"]["p90Abs"],
                        abs_tol=1e-12,rel_tol=0),"FROZEN_ZEROPOINT_P90")
        require(isclose(p90([r["rawDifferenceMag"]-raw_offset for r in test]),expected["fittedScalar"]["p90Abs"],
                        abs_tol=1e-12,rel_tol=0),"FROZEN_INPAIR_P90")
    return rows

def offsets(rows, ids):
    return [rows[star]["zeropointDifferenceMag"] for star in ids]

def score(raw, correction):
    shifted=[x-correction for x in raw]
    return dict(correctionMag=correction, signedMedianMag=median(shifted), p90AbsMag=p90(shifted),
                starsImproved=sum(abs(after)<abs(before) for before,after in zip(raw,shifted,strict=True)))

def transfer(source, target, train_ids, test_ids, minimum):
    require(set(train_ids).isdisjoint(test_ids) and min(len(train_ids),len(test_ids))>=minimum,"FOLD_SUPPORT")
    test=offsets(target,test_ids)
    header=score(test,0.0)
    in_pair=score(test,median(offsets(target,train_ids)))
    cross_night=score(test,median(offsets(source,train_ids)))
    sectors=sorted({tuple(source[sid]["sector"]) for sid in train_ids})
    leave_out=[]
    for sector in sectors:
        remaining=[sid for sid in train_ids if tuple(source[sid]["sector"])!=sector]
        if len(remaining)<minimum:
            leave_out.append(dict(omitted=sector, remaining=len(remaining), deltaP90Mag=None))
            continue
        changed=score(test,median(offsets(source,remaining)))
        leave_out.append(dict(omitted=sector,remaining=len(remaining),
                              deltaP90Mag=changed["p90AbsMag"]-header["p90AbsMag"]))
    return dict(header=header,targetCalibrated=in_pair,transferred=cross_night,
                transferDeltaP90Mag=cross_night["p90AbsMag"]-header["p90AbsMag"],
                targetCalibrationDeltaP90Mag=in_pair["p90AbsMag"]-header["p90AbsMag"],
                sourceTrainingSectorOmissions=leave_out)

def main(source, out):
    protocol_raw=(HERE/"protocollo.json").read_bytes()
    protocol=json.loads(protocol_raw)
    source_raw=source.read_bytes()
    require(sha256(source_raw).hexdigest()==protocol["sourceSha256"],"SOURCE_PIN")
    parent=json.loads(source_raw)
    require(parent["schema"]=="BKL046_M20_ZTF_PSF_CATALOG_CONTROL_V1" and
            not parent["nativePixInsightExecution"],"SOURCE_SCOPE")
    first,second=parent["pairs"]
    require(len({x[:8] for pair in parent["pairs"] for x in pair["exposures"]})==4,"NIGHTS_NOT_DISJOINT")
    left,right=map(index_pair,(first,second))
    shared=sorted(left.keys()&right.keys())
    different=[sid for sid in shared if group(left[sid])!=group(right[sid])]
    fixed=[sid for sid in shared if sid not in different]
    folds=[]
    for parity in (0,1):
        train=[sid for sid in fixed if group(left[sid])==parity]
        test=[sid for sid in fixed if group(left[sid])!=parity]
        for src,tgt,old,new in ((left,right,first,second),(right,left,second,first)):
            folds.append(dict(sourceNights=old["exposures"],targetNights=new["exposures"],trainingParity=parity,
                nTrain=len(train),nTest=len(test),heldOutIds=test,metrics=transfer(src,tgt,train,test,protocol["minimumStarsPerHalf"])))
    with out.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema="BKL046_M20_ZTF_PSF_NIGHT_PAIR_TRANSFER_RESULT_V1",
                  sourceSha256=protocol["sourceSha256"],protocolSha256=sha256(protocol_raw).hexdigest(),
                  pairedGaiaCommon=len(shared),inconsistentParityIds=different,baselineMetricsReproduced=True,
                  folds=folds,nativePixInsightExecution=False,scientificClosures=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
