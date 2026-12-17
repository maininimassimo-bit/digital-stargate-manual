from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

root,dest=map(Path,sys.argv[1:])
inventory=(root/"BKL046-conoscenza-inventario-consegna-v590/inventario-locale.json").read_bytes()
assert sha256(inventory).hexdigest()=="80e5917c24bdfa9222bf07933344dbb0b742f2da38295740e4a61eb2db9ffb84"
before=json.loads(inventory)["reports"]
wanted=(*range(400,403),*range(404,409),*range(410,415),416,*range(420,423),*range(425,428),429)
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
assert len(originals)==len({item["file"] for item in originals})==21

scale,gaussian,failures,photon,replay=(variants[n] for n in (400,404,407,420,421))
assert scale["attempts"]==6 and scale["successfulReturns"]==4
assert gaussian["build"]==photon["build"]==1706
assert not gaussian["historicalFieldAccountingUpdated"] and not photon["historicalFieldAccountingUpdated"]
gc=gaussian["cases"]
pc=photon["cases"]
assert len(gc)==len({r["caseID"] for r in gc})==gaussian["nativeAttempts"]==480
assert len(pc)==len({r["caseID"] for r in pc})==photon["nativeAttempts"]==480
assert all(n==2 for n in Counter(r["fieldID"] for r in gc).values())
failed={r["caseID"] for r in gc if not r["successfulNormalization"]}
assert failed=={r["caseID"] for r in failures["failures"]}
assert len(failed)==gaussian["directFalseReturns"]==failures["nonSuccessfulNativeReturns"]==78
assert sum(r["successfulNormalization"] for r in gc)==gaussian["successfulNormalizationReturns"]==402
assert len({r["fieldID"] for r in gc})==gaussian["uniqueNoiseFields"]==240
assert sum(r["intendedAttempts"] for r in gaussian["groups"])==480
assert sum(r["notSuccessfullyNormalized"] for r in gaussian["groups"])==78
assert len({r["fieldID"] for r in pc})==photon["inputPairs"]==240
assert all(r["successfulNormalization"] for r in pc)
assert photon["uniqueNoisyFrames"]==replay["uniqueNoisyFrames"]==320
assert photon["verificationNoisyFrames"]==replay["verificationNoisyFrames"]==256
assert replay["exactOutputReopens"]==480 and replay["normalIntervalsApproximateForPoisson"]
print(json.dumps({"schema":"BKL046-LN-noise-historical-exact-transfer-v623","ordinalsBase":0,
                  "originals":originals,"historicalBuild":1706,
                  "gaussian":{"historicalAttempts":480,"successful":402,"failures":78,
                              "failureFraction":78/480,"uniqueNoiseFields":240,
                              "heldOutHistoricalFields":gaussian["verificationNoiseFields"]},
                  "photonRead":{"historicalAttempts":480,"successful":480,"failures":0,
                                "uniqueNoisyFrames":320,"inputPairs":240,
                                "historicallyVerifiedFrames":256},
                  "newPixInsightExecutions":0,"newIndependentAstronomicalScenes":0,
                  "scientificClosures":0},indent=2))
