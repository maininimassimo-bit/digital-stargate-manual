"""Use an isolated-star centroid scale for signed companion fit errors."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN="bd0904cbbf00cadbd0a0188e22f51359efeac17e556607bde39823a155203c46"
ORIGINAL_WIDTH="71669bc3437f86e5d782befb8c558e6fddf805dae29722ef2f16decac2dc19dd"


def read(path, expected):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(astrometry,parent,args,output):
    policy=json.loads(read(Path(__file__).with_name("protocollo.json"),PIN))
    isolated=json.loads(read(astrometry,policy["isolatedAstrometryReportSha256"]))
    before=json.loads(read(parent/"riscontro.json",ORIGINAL_WIDTH))
    prior_policy=json.loads(read(parent/"protocollo.json",policy["widthPolicySha256"]))
    rows=[row for fold in isolated["folds"] for row in fold["visits"] if row["status"]=="EVALUATED"]
    assert len(rows)==40 and all(row["held"]==15 for row in rows)
    typical=median(row["medianRawPx"] for row in rows)
    assert 0<typical<.25
    offsets=sorted({0.0,0.5,*[typical*multiple for multiple in policy["pairedScaleMultiples"]]})
    frozen=dict(prior_policy,widthFactors=[1.0],widthRoles=["both"],companionPositionShiftsPixels=offsets)
    code=read(parent/"verifica.py",policy["widthDriverSha256"]).decode()
    for old,new in [
        ('    plan = json.loads(checked(root / "protocollo.json", PLAN_SHA).decode("utf-8-sig"))','    plan = frozen'),
        ('                if factor == 1:','                if factor == 1 and offset in (0.0,0.5):'),
        ('        if row["fittedWidthFactor"] != 1:',
         '        if row["fittedWidthFactor"] != 1 or row["fittedCompanionOffsetPixels"] not in (0.0,0.5):'),
        ('    assert len(rows) == 1800 and original_checks == 360',
         '    assert len(rows) == 180*len(model_keys) and original_checks == 360'),
    ]:
        assert code.count(old)==1,old
        code=code.replace(old,new)
    scope=dict(__file__=str(parent/"verifica.py"),__name__="m20_centroid_scale",frozen=frozen)
    exec(compile(code,scope["__file__"],"exec"),scope)
    draft=output.with_suffix(".raw.json")
    scope["main"](args,draft)
    report=json.loads(draft.read_bytes())
    original=[row for row in before["rows"] if row["fittedWidthFactor"]==1]
    measured=[row for row in report["rows"] if row["fittedCompanionOffsetPixels"] in (0,.5)]
    assert original==measured and len(measured)==360
    report.update(schema="BKL046_ZTF_M20_BLEND_OBSERVED_CENTROID_SCALE_V1",protocolSha256=PIN,
                  referenceFoldMedians=len(rows),medianIsolatedCentroidScalePixels=typical,
                  testedSignedCompanionOffsetsPixels=offsets,originalWidthAndLargeOffsetBaselineExact=True,
                  crowdedCentroidDistributionMeasured=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:-1],Path(sys.argv[-1]))