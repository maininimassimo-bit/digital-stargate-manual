"""Compare the F06 JavaScript output using the pinned production numerical tolerance."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


ref_file,observed_file,stage=map(Path,sys.argv[1:])
ref_raw=ref_file.read_bytes()
assert sha256(ref_raw).hexdigest()=="bb0cdf2155e0965fa83c8fe8c36f7fda0c2fbe487d2b24a13a956cf8137d650d"
reference=json.loads(ref_raw)
observed=json.loads(observed_file.read_bytes())
subject_raw=(stage/"review-subject.json").read_bytes()
assert sha256(subject_raw).hexdigest()=="8d61bcbae62d282d629440fa15996552f1a1968e7718a9a1e9b302d72572fe53"
subject=json.loads(subject_raw)
source_raw=(stage/"package/sources.json").read_bytes()
assert sha256(source_raw).hexdigest()==subject["bootstrapBinding"]["sourcesManifestSha256"]
source=json.loads(source_raw)
member,=[row for row in source["modules"] if row["name"]=="tools.scientific_transients.calibration_pair_integer_oracle"]
path=Path(source["root"])/member["path"]
assert sha256(path.read_bytes()).hexdigest()==member["sha256"]
code=runpy.run_path(str(path))


def oracle_pair(pair):
    results=[]
    for row in pair["regions"]:
        axes=[row["left"],row["right"],row["difference"]]
        shape=dict(row["region"])
        name=shape.pop("regionRef")
        results.append(dict(regionRef=name,geometry=shape,samples=row["samples"],
            moments=[code["moments"](row["samples"],v["sumAdu"],v["sumSquaresAdu2"]) for v in axes],
            minima=[v["minAdu"]/65535 for v in axes],maxima=[v["maxAdu"]/65535 for v in axes],
            nativeZeroSamples=row["zeroSamples"],nativeOneSamples=row["maxSamples"]))
    return dict(protocol="DSG_CALIBRATION_PAIR_SPATIAL_INTEGER_ORACLE_V1",
                axes=["LEFT","RIGHT","LEFT_MINUS_RIGHT"],regions=results)


reports=[]
for expected,actual in zip(reference["pairs"],observed["observations"],strict=True):
    assert expected["pairRef"]==actual["pairRef"]
    oracle=oracle_pair(expected)
    result=code["compare"](oracle,actual["statistics"])
    assert result["state"]=="PASS" and result["valuesCompared"]==160
    reports.append(dict(pairRef=expected["pairRef"],regions=len(oracle["regions"]),
                        values=result["valuesCompared"],maximumAbsoluteError=result["maximumAbsoluteError"]))
    assert all(key is None for key in (actual["statistics"]["physicalGainElectronsPerADU"],
                                      actual["statistics"]["readNoiseElectrons"],actual["statistics"]["significance"]))
assert len(reports)==5
oracle=oracle_pair(reference["pairs"][0])
mutated=deepcopy(observed["observations"][0]["statistics"])
mutated["regions"][0]["sampleVariances"][2]+=1e-8
try:
    code["compare"](oracle,mutated)
except ValueError as exc:
    assert str(exc)=="PAIR_INTEGER_ORACLE_NUMERIC_MISMATCH"
else:
    raise AssertionError("Altered variance accepted")

print(json.dumps(dict(pairs=reports,values=sum(row["values"] for row in reports),
                      maximumAbsoluteError=max(row["maximumAbsoluteError"] for row in reports),
                      toleranceFactor=code["FACTOR"],alteredVarianceRejected=True,
                      javascriptOnly=True,nativeEntryInvoked=False,admissionRequested=False,
                      pixInsightStarted=False,scientificAcceptance=False),sort_keys=True))
