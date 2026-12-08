"""Preserve BKL-046 and reconcile the M8 Gaia continuum profile and astrometry controls."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from collections import Counter
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def main(root,output):
    pins=json.loads((root/"fonti.json").read_bytes())
    raw={}
    for pin in pins:
        name=pin["name"]
        assert name not in raw and pin["file"]==name+".json"
        data=(root/"fonti"/pin["file"]).read_bytes()
        assert (len(data),digest(data),sha1(f"blob {len(data)}\0".encode()+data).hexdigest())==(
            pin["bytes"],pin["sha256"],pin["gitBlob"]),name
        raw[name]=data
    assert raw.keys()=={"knowledge","ledger","profile","translation"}
    knowledge,prior,profile,translation=(json.loads(raw[name]) for name in
                                        ("knowledge","ledger","profile","translation"))
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V353"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V353" and prior["knowledgeSha256"]==digest(raw["knowledge"])
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    assert profile["schema"]=="BKL046_M8_MUSE_CENTROID_BOUND_DIAGNOSTIC_V1"
    assert translation["schema"]=="BKL046_M8_MUSE_CENTROID_GRID_RESOLUTION_V1"
    assert profile["pointings"].keys()==translation["pointings"].keys()
    assert translation["fineGridArcsec"][::2]==profile["gridArcsec"]
    assert translation["originalAcceptanceRadiusArcsec"]==0.6
    assert not any(result[key] for result in (profile,translation) for key in ("scientificClosures","nativeExecutions"))
    assert not translation["correctionApplied"]
    tested=[(name,field) for name,field in translation["pointings"].items() if field["comparisons"]]
    assert len(tested)==1
    name,field=tested[0]
    coarse=profile["pointings"][name]
    assert coarse["independentStableSources"]==field["coarseStableSources"]==0
    assert field["fineStableSources"]==4 and field["fineEvaluatedControls"]==10 and field["fineStableControls"]==0
    coarse_rows={row["sourceId"]:row["shifted"] for row in coarse["profiles"]}
    fine_bands=Counter()
    for row in field["comparisons"]:
        for name_band,fit in row["bands"].items():
            assert fit["coarse"]==coarse_rows[row["sourceId"]][name_band]
            fine_bands[fit["fine"]["status"]]+=1
    assert fine_bands=={"EVALUATED":12,"REJECT_CENTROID_BOUND":3} and len(field["comparisons"])==5
    evidence=dict(M8GaiaCentroidGrid=dict(trackedAxes=["PSF_PIXEL/3","FILTER_COLOR/3"], product=name,
                    priorGridDegeneracyTested=True, coarseStepArcsec=0.15,fineStepArcsec=0.075,
                    originalRadiusArcsec=0.6, stableStarCoresPerGrid=[0,4], stellarAttempts=5,
                    fineBandOutcomes=dict(fine_bands), evaluatedControls=10,stableControls=0,
                    diffusePsfVerified=False,absoluteAstrometryVerified=False,scientificClosures=0,nativeExecutions=0),
                    outstanding=["Test stellar core width and wings on independent data and at diffuse comparison locations",
                        "Authentic R3 attestation and canonical signed trust chain before R4 admission",
                        "Native Orion/M20 orientation, seven scientific families, final knowledge and full GitHub transfer"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V354",baseVersion=353,
                          parentSha256=digest(raw["knowledge"]),incrementV354=evidence,sourcePinsV354=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V354",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV354=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v354.json").write_bytes(data)
    (output/"rendiconto-v354.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))