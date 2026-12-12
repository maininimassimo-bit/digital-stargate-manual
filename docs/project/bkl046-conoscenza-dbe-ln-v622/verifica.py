from hashlib import sha256
import json
from pathlib import Path
import sys

root,dest=map(Path,sys.argv[1:])
inventory=(root/"BKL046-conoscenza-inventario-consegna-v590/inventario-locale.json").read_bytes()
assert sha256(inventory).hexdigest()=="80e5917c24bdfa9222bf07933344dbb0b742f2da38295740e4a61eb2db9ffb84"
before=json.loads(inventory)["reports"]
wanted=(*range(347,354),355,359,360,*range(363,367),*range(368,372),373,374,377,*range(381,390),391,392,395)
originals=[]
variants={}
for ordinal in wanted:
    item=before[ordinal]
    assert item["ordinal"]==ordinal and not item["reviewHints"] and not item["exactPaths"]
    original=(dest/"verifica-locale"/item["file"]).read_bytes()
    assert len(original)==item["bytes"] and sha256(original).hexdigest()==item["sha256"]
    report=json.loads(original)
    assert report.get("completeStudy",False) is False
    variants[ordinal]=report
    originals.append({key:item[key] for key in ("ordinal","file","bytes","sha256")})
assert len(originals)==len({item["file"] for item in originals})==33

dbe=[variants[n] for n in (348,350)]
assert [r["correctedOutputs"] for r in dbe]==[8,12] and {r["build"] for r in dbe}=={1706}
ambiguity=variants[352]
deviation=ambiguity["signalSeparationRMSE"]
limit=ambiguity["twoWorldWorstRMSELowerBound"]
assert abs(2*limit-deviation)<1e-18 and ambiguity["exactRationalEqualityPixels"]==4096
assert ambiguity["nativeSubtractionRMSEAgainstA"]<1e-12
assert abs(ambiguity["nativeSubtractionRMSEAgainstM"]-deviation)<1e-12
assert abs(ambiguity["nativeDivisionRMSEAgainstA"]-deviation)<1e-12
ln=[variants[n] for n in (363,365)]
assert [r["attempts"] for r in ln]==[16,4] and [r["falseReturns"] for r in ln]==[2,2]
assert all(r["attempts"]==r["successfulReturns"]+r["falseReturns"]==r["savedReopenedPixelProofs"] for r in ln)
consumer=variants[369]
assert consumer["missingDataCaseReturnsSuccessButDatasetIncomplete"] is True
assert consumer["missingDataOutputAdmission"] is False
assert consumer["rawXNMLVsNormalizedImagesMaxDifference"]<consumer["frozenComparisonTolerance"]
assert consumer["nativeCallsRepeatedForRecovery"]==0 and consumer["rawPreSavePixelsUnavailable"] is True
scale=[variants[n]["maximumLocalScaleToggleDifference"] for n in (381,382)]
assert scale[0]==0 and 0.003<scale[1]<0.004
assert variants[381]["sourceFieldReused"] and variants[382]["sourceFieldReused"]
for n,q in ((348,349),(350,351),(352,353),(363,364),(365,366),(369,370)):
    if "studySha256" in variants[q]:
        assert variants[q]["studySha256"]==before[n]["sha256"]
print(json.dumps({"schema":"BKL046-DBE-LN-historical-exact-transfer-v622","ordinalsBase":0,
                  "originals":originals,"historicalDbeCorrectedOutputs":[8,12],
                  "dbeIndistinguishableInputPixels":4096,"dbeWorstWorldRmseLowerBound":limit,
                  "localNormalizationAttempts":sum(r["attempts"] for r in ln),
                  "localNormalizationFalseReturns":sum(r["falseReturns"] for r in ln),
                  "consumerDifference":consumer["rawXNMLVsNormalizedImagesMaxDifference"],
                  "incompleteConsumerCaseReturnsSuccess":True,"scaleToggleMaxDifference":scale,
                  "newPixInsightExecutions":0,"scientificClosures":0},indent=2))
