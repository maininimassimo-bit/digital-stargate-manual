"""Compare the joint effect of moderate position and companion-PSF width changes."""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN="13a1254bebdcbf27349a000da705bcd37511719505262b2de684625c45414b3e"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def encode(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def main(width,astrometry,args,output):
    plan=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    ast=json.loads(read(astrometry,plan["observedCentroidScaleReportSha256"]))
    before=json.loads(read(width/"riscontro.json",plan["historicalWidthReportSha256"]))
    earlier=json.loads(read(width/"protocollo.json",plan["widthPolicySha256"]))
    assert ast["originalWidthAndLargeOffsetBaselineExact"] and ast["medianIsolatedCentroidScalePixels"]==.1
    offsets=ast["testedSignedCompanionOffsetsPixels"]
    frozen=dict(earlier,companionPositionShiftsPixels=offsets,widthFactors=plan["companionWidthFactors"])
    code=read(width/"verifica.py",plan["widthDriverSha256"]).decode()
    for old,new in [
        ('    plan = json.loads(checked(root / "protocollo.json", PLAN_SHA).decode("utf-8-sig"))','    plan = frozen'),
        ('                  if not (role == "companionOnly" and width == 1)]',
         '                  if (role == "companionOnly" and width != 1) or (role == "both" and width == 1)]'),
        ('                if factor == 1:','                if factor == 1 and offset in (0.0,0.5):'),
        ('            bucket[2].append(bool((ref_weights @ companion[valid])[0] >= 5 * ref_noise[0]))',
         '            ref_double=ref_weights @ double[valid]\n'
         '            bucket[2].append((bool((ref_weights @ companion[valid])[0] >= 5 * ref_noise[0]),\n'
         '                              bool((ref_double >= 5 * ref_noise).all()),float(ref_double[0] / flux - 1)))'),
        ('matchedWidthFalseFaintTarget=sum(matched),',
         'matchedWidthFalseFaintTarget=sum(row[0] for row in matched),\n'
         '                         matchedWidthBothAboveThreshold=sum(row[1] for row in matched),\n'
         '                         matchedWidthMedianSignedTargetBias=float(np.median([row[2] for row in matched])) if matched else None,'),
        ('        if row["fittedWidthFactor"] != 1:',
         '        if row["fittedWidthFactor"] != 1 or row["fittedCompanionOffsetPixels"] not in (0.0,0.5):'),
        ('    assert len(rows) == 1800 and original_checks == 360',
         '    assert len(rows) == 180*len(model_keys) and original_checks == 360'),
    ]:
        assert code.count(old)==1,old
        code=code.replace(old,new)
    scope=dict(__file__=str(width/"verifica.py"),__name__="m20_joint_centroid_width",frozen=frozen)
    exec(compile(code,scope["__file__"],"exec"),scope)
    draft=output.with_suffix(".raw.json")
    scope["main"](args,draft)
    new=json.loads(draft.read_bytes())
    extra={"matchedWidthBothAboveThreshold","matchedWidthMedianSignedTargetBias"}
    core=[{key:value for key,value in row.items() if key not in extra} for row in new["rows"]]
    no_width=[row for row in core if row["fittedWidthFactor"]==1]
    assert no_width==ast["rows"] and len(no_width)==1080
    historical=[row for row in before["rows"] if row["fittedWidthFactor"]==1 or row["fittedWidthRole"]=="companionOnly"]
    old_offsets=[row for row in core if row["fittedCompanionOffsetPixels"] in (0,.5)]
    assert old_offsets==historical and len(old_offsets)==1080
    grouped=defaultdict(list)
    for row in new["rows"]:
        key=(row["side"],row["separationArcsec"],row["magnitude"],
             row["fittedWidthFactor"],row["fittedCompanionOffsetPixels"])
        grouped[key].append(row)
    summary=[]
    for (side,sep,mag,factor,offset),rows in sorted(grouped.items()):
        assert len(rows)==15
        summarize=lambda key:sum(row[key] for row in rows)
        def med(key):
            values=[row[key] for row in rows if row[key] is not None]
            return median(values) if values else None
        summary.append(dict(side=side,separationArcsec=sep,magnitude=mag,companionWidthFactor=factor,
                            companionOffsetPixels=offset,scenes=summarize("scenes"),eligibleScenes=summarize("eligibleScenes"),
                            falseFaintTarget=summarize("falseFaintTarget"),bothAboveThreshold=summarize("bothAboveThreshold"),
                            matchedWidthFalseFaintTarget=summarize("matchedWidthFalseFaintTarget"),
                            matchedWidthBothAboveThreshold=summarize("matchedWidthBothAboveThreshold"),
                            medianOfTrialMedianTargetBias=med("medianSignedTargetBias"),
                            matchedWidthMedianOfTrialMedianTargetBias=med("matchedWidthMedianSignedTargetBias")))
    data=gzip.compress(encode(new["rows"]),mtime=0)
    result=dict(schema="BKL046_ZTF_M20_COMPANION_SHIFT_WIDTH_V1",protocolSha256=PIN,summary=summary,
                historicalControlRowsExact=len(old_offsets),allCentroidOnlyRowsExact=len(no_width),detailedRows=len(new["rows"]),
                detailsSha256=sha256(data).hexdigest(),crowdedWidthDistributionVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.with_suffix(".json.gz").open("xb") as f:
        f.write(data)
    with output.open("xb") as f:
        f.write(encode(result))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:-1],Path(sys.argv[-1]))