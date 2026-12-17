from hashlib import sha256
import json
from pathlib import Path
import sys

root, dest = map(Path,sys.argv[1:])
manifest_path=root/"BKL046-conoscenza-inventario-consegna-v590/inventario-locale.json"
raw_manifest=manifest_path.read_bytes()
assert sha256(raw_manifest).hexdigest()=="80e5917c24bdfa9222bf07933344dbb0b742f2da38295740e4a61eb2db9ffb84"
before=json.loads(raw_manifest)
wanted=(*range(322,334),336,*range(340,345))
originals=[]
cases={}
for n in wanted:
    previous=before["reports"][n]
    assert previous["ordinal"]==n and not previous["reviewHints"] and not previous["exactPaths"]
    original=(dest/"verifica-locale"/previous["file"]).read_bytes()
    assert len(original)==previous["bytes"] and sha256(original).hexdigest()==previous["sha256"]
    cases[n]=json.loads(original)
    assert cases[n]["completeStudy"] is False
    originals.append({"ordinal":n,"file":previous["file"],"sha256":previous["sha256"],"bytes":len(original)})
scope={key:cases[key] for key in (322,324,326,328,330,332,343)}
assert {x["build"] for x in scope.values()}=={1706}
channels=scope[322]
gray=[r for r in channels["outcomes"] if r["kind"].startswith("GRAY")]
assert len(gray)==4 and all(r["successfulReturn"] is False and r["allPixelsUnchanged"] for r in gray)
alpha=scope[324]
changed=[r for r in alpha["outcomes"] if r["maximumNominalOutputDifferenceToNoAlpha"]>1e-12]
assert len(changed)==4 and all(r["identicalNominalInputsToNoAlpha"] for r in alpha["outcomes"])
assert max(r["maximumNominalOutputDifferenceToNoAlpha"] for r in changed)==alpha["maximumNominalOutputDifference"]
constant,curved = ({r["caseID"]:r["skyRMSE"] for r in scope[n]["checks"]} for n in (328,330))
ratios={key:{sm:record[f"contaminated_s{sm}_ignored"]/record[f"contaminated_s{sm}_weighted"]
           for sm in ("0","025","1")} for key,record in (("constant",constant),("curved",curved))}
assert ratios["constant"]["0"]==ratios["curved"]["0"]==1
assert all(ratios[key][sm]>1 for key in ratios for sm in ("025","1"))
weights=scope[332]["comparisons"]
assert all(r["ignoredVsIgnoredWeightOne"]==0 for r in weights)
penalty=max(r["weightedVsWeightedWeightOne"] for r in weights)
target=scope[343]["checks"]
data=[r for r in target if r["modelExists"]]
without=[r for r in target if not r["modelExists"]]
assert len(data)==len(without)==4 and all("less than three" in r["executionError"] for r in without)
assert all(r["hypothesisMaximumErrors"]["explicitData012"]<1e-12 for r in data)
for study,check in ((326,327),(328,329),(330,331),(332,333),(343,344)):
    pin=next(r["sha256"] for r in originals if r["ordinal"]==study)
    assert cases[check]["studySha256"]==pin
result={"schema":"BKL046-BN-DBE-historical-exact-transfer-v621","ordinalsBase":0,"originals":originals,
        "historicalBuild":1706,"grayRejectedUnchanged":len(gray),
        "nominalRgbChangedByAlphaCases":len(changed),"maximumNominalRgbDifference":alpha["maximumNominalOutputDifference"],
        "explicitDbeDataOnlyModels":len(data),"samplesOnlyRejected":len(without),
        "contaminatedRmseIgnoredToWeighted":ratios,"uniformWeightsMaximumModelChange":penalty,
        "secondNativeRun":False,"scientificClosures":0}
print(json.dumps(result,indent=2))
