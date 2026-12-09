"""Check XISF decoding regressions against the pinned F06 oracle."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ref_file,observed_file,stage=map(Path,sys.argv[1:])


def pinned(path,expected):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==expected,path.name
    return raw


reference=json.loads(pinned(ref_file,"bb0cdf2155e0965fa83c8fe8c36f7fda0c2fbe487d2b24a13a956cf8137d650d"))
observed=json.loads(observed_file.read_bytes())
subject=json.loads(pinned(stage/"review-subject.json","8d61bcbae62d282d629440fa15996552f1a1968e7718a9a1e9b302d72572fe53"))
source=json.loads(pinned(stage/"package/sources.json",subject["bootstrapBinding"]["sourcesManifestSha256"]))
member,=[row for row in source["modules"] if row["name"]=="tools.scientific_transients.calibration_pair_integer_oracle"]
path=Path(source["root"])/member["path"]
pinned(path,member["sha256"])
compare=runpy.run_path(str(path))
axes=["LEFT","RIGHT","LEFT_MINUS_RIGHT"]


def reference_region(row):
    values=[row["left"],row["right"],row["difference"]]
    geometry=dict(row["region"])
    name=geometry.pop("regionRef")
    return dict(regionRef=name,geometry=geometry,samples=row["samples"],
        moments=[compare["moments"](row["samples"],v["sumAdu"],v["sumSquaresAdu2"]) for v in values],
        minima=[v["minAdu"]/65535 for v in values],maxima=[v["maxAdu"]/65535 for v in values],
        nativeZeroSamples=row["zeroSamples"],nativeOneSamples=row["maxSamples"])


def diagnosis(ref, actual):
    mean_signals=[]
    for wanted,seen in zip(ref["regions"],actual["regions"],strict=True):
        assert wanted["regionRef"]==seen["regionRef"]
        passing=all(abs(value-target["mean"])<=target["meanTolerance"]
                    for value,target in zip(seen["means"],wanted["moments"],strict=True))
        if not passing:mean_signals.append(wanted["regionRef"])
    try:
        compare["compare"](ref,actual)
    except ValueError as exc:
        assert str(exc) in ("PAIR_INTEGER_ORACLE_EXTREMA_OR_CLIPPING","PAIR_INTEGER_ORACLE_NUMERIC_MISMATCH")
        assert mean_signals
        return dict(rejected=True,meanMismatchRegions=mean_signals,reason=str(exc))
    raise AssertionError("A changed mapping was accepted")


reports=[]
for expected, actual in zip(reference["pairs"],observed["observations"],strict=True):
    assert expected["pairRef"]==actual["pairRef"]
    original=actual["statistics"]
    ref=dict(protocol="DSG_CALIBRATION_PAIR_SPATIAL_INTEGER_ORACLE_V1",axes=axes,
             regions=[reference_region(row) for row in expected["regions"]])
    assert compare["compare"](ref,original)["state"]=="PASS"
    assert set(actual["scenarios"]) == {"big-endian", "divisor-65536", "one-sample-offset"}
    rejected = actual["scenarios"]["divisor-65536"]
    assert rejected == {"rejectedByJs": "CAL_PAIR_NATIVE_SAMPLE_MAPPING"}
    scenarios = {name: diagnosis(ref, actual["scenarios"][name]["statistics"])
                 for name in ("big-endian", "one-sample-offset")}
    scenarios["divisor-65536"] = rejected
    assert "FULL_FRAME" in scenarios["big-endian"]["meanMismatchRegions"]
    assert "FULL_FRAME" not in scenarios["one-sample-offset"]["meanMismatchRegions"]
    assert len(scenarios["one-sample-offset"]["meanMismatchRegions"]) == 9
    reports.append(dict(pair=expected["pairRef"], scenarios=scenarios))

assert len(reports) == 5
rejected_in_js = sum("rejectedByJs" in outcome for pair in reports for outcome in pair["scenarios"].values())
rejected_in_oracle = sum(outcome.get("rejected") is True
                         for pair in reports for outcome in pair["scenarios"].values())
assert (rejected_in_js, rejected_in_oracle) == (5, 10)
print(json.dumps(dict(pairs=reports, decodeDefectsRejected=rejected_in_js+rejected_in_oracle,
                      rejectedByJavaScript=rejected_in_js, rejectedByOracle=rejected_in_oracle,
                      nominalPairsAccepted=len(reports),
                      payloadRecomputed=True, approvedNumericTolerance=compare["FACTOR"], admissionRequested=False, pixInsightStarted=False,
                      nativeMappingVerified=False, scientificAcceptance=False), sort_keys=True))



