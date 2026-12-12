from hashlib import sha256
import json
from pathlib import Path
import sys

root,dest=map(Path,sys.argv[1:])
inventory=(root/"BKL046-conoscenza-inventario-consegna-v590/inventario-locale.json").read_bytes()
assert sha256(inventory).hexdigest()=="80e5917c24bdfa9222bf07933344dbb0b742f2da38295740e4a61eb2db9ffb84"
before=json.loads(inventory)["reports"]
wanted=(437,446,448,*range(449,452),462,*range(470,474),*range(475,483),*range(485,491),*range(492,495),498)
originals=[]
variants={}
for ordinal in wanted:
    item=before[ordinal]
    assert item["ordinal"]==ordinal and not item["reviewHints"] and not item["exactPaths"]
    original=(dest/"verifica-locale"/item["file"]).read_bytes()
    assert len(original)==item["bytes"] and sha256(original).hexdigest()==item["sha256"]
    report=json.loads(original)
    assert report.get("completeStudy",False) is False and report.get("scientificAdmission",False) is False
    variants[ordinal]=report
    if ordinal!=462:
        originals.append({key:item[key] for key in ("ordinal","file","bytes","sha256")})
assert len(originals)==len({item["file"] for item in originals})==28

sample,units,normalization,spcc=(variants[n] for n in (486,487,488,490))
assert sample["samples"]==sample["sources"]*343==230839
assert not sample["negativeValuesClipped"] and not sample["uniqueGaiaSourceIDsCaptured"]
assert (sample["negativeSources"],sample["negativeSamples"])==(33,65)
model = variants[462]
factor = (6.62607015e-34*299_792_458)/(1e-9*1.602e-19*1.239979e-3)
assert abs(factor-model["analyticalFactorRelativeToExactSI"])<1e-6
assert not model["absoluteFluxValidated"] and not model["binarySourceIdentityProven"]
authority=units["comparisons"]
assert len(authority)==2 and all(r["samples"]==343 for r in authority)
residual=max(r["maximumRelativeErrorAfterCommon1e6Factor"] for r in authority)
assert residual<3.5e-7 and not units["absoluteUnitsValidated"]
assert len(normalization["metrics"])==4 and all(r["samples"]==343 for r in normalization["metrics"])
assert len(spcc["metrics"])==3 and spcc["nativeXISFPixelsDecoded"]==6291456
gain=max(r["factorRelativeErrorVsIdeal"] for r in spcc["metrics"])
assert gain<4.2e-5 and all(r["outOfRangeSamples"]==0 for r in spcc["metrics"])
print(json.dumps({"schema":"BKL046-Gaia-SPCC-historical-exact-transfer-v624","ordinalsBase":0,
                  "originals":originals,"locallyVerifiedNotPublishedThisBatch":[462],
                  "historicalSources":673,"historicalSpectralSamples":230839,
                  "negativeSamples":65,"negativeSources":33,"matchedUnitSources":len(authority),
                  "analyticalScaleAgainstExactSI":factor,"largestRelativeErrorAfterCommonScale":residual,
                  "largestNormalizationPredictionError":max(r["maxAbsolutePredictionError"] for r in normalization["metrics"]),
                  "historicalControlledSpccMaximumGainRelativeError":gain,
                  "absoluteCalibrationQualified":False,"newPixInsightExecutions":0,"scientificClosures":0},indent=2))
