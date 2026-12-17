"""Reconcile measured source pairs and distinct ZTF field coverage."""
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
    names=("knowledge","ledger","geometry","donors","background","pointings","first","second")
    assert set(raw)==set(names)
    knowledge,prior,geometry,donors,background,pointings,first,second=(
        json.loads(raw[name]) for name in names
    )
    assert knowledge["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V361"
    assert prior["schema"]=="BKL046_RESIDUAL_LEDGER_V361"
    assert digest(raw["knowledge"])==prior["knowledgeSha256"]
    assert prior["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
    assert len(prior["axes"])==25 and all(row["open"] for row in prior["axes"])
    assert len(prior["ownerCriteria"])==19 and not prior["finalKnowledgeAccepted"]
    assert not knowledge["finalKnowledgeAccepted"] and not prior["completeGithubTransferVerified"]
    cohort=geometry["cohorts"]["all"]
    assert (cohort["observedPairs"],cohort["usableVisits"],cohort["folds"])==(29,287,574)
    assert not geometry["pixelFoldIndependenceEstablished"]
    assert donors["schema"]=="BKL046_ZTF_M20_COMPANION_LOCAL_ISOLATED_WIDTH_TRANSFER_V1"
    assert donors["baselineReplaysExact"] and donors["donorAndTargetIdsDisjoint"]
    assert (donors["commonStamps"],donors["commonRepeatMatches"],donors["commonPairIds"])==(287,142,29)
    assert background["baselineExact"] and background["statusCounts"]=={"OUTSIDE":1015}
    assert background["observations"]==35 and background["pairwiseSupported"]==0
    assert pointings["nebulaBackgroundDetector"]=="c11/q2" and pointings["widePairDetector"]=="c08/q1"
    assert 1.95 < pointings["separationDegrees"] < 1.96
    assert [len(result["visits"]) for result in (first,second)]==[6,7]
    assert all(result["schema"]=="BKL046_ZTF_WIDE_C08_REPLICA_SUPPORT_V1" for result in (first,second))
    assert all(result[key]==0 for result in (first,second) for key in ("completeVisits","usableTargetStamps"))
    assert not set(first["visits"]).intersection(second["visits"])
    visits=first["visits"] | second["visits"]
    assert len({ref[:8] for ref in visits})==13
    retrieved={kind:sum(row["products"][kind]=="OK" for row in visits.values())
               for kind in ("sciimg","mskimg","sciimgdaopsfcent")}
    assert retrieved==dict(sciimg=2,mskimg=1,sciimgdaopsfcent=3)
    geometrically_qualified=[ref for ref,row in visits.items()
                            if len(row.get("scienceGeometryPairs",[]))==29
                            and len(row.get("scienceGeometryDonors",[]))==31]
    assert len(geometrically_qualified)==2
    assert all(row[key]==0 for row in (background,donors,first,second)
               for key in ("scientificClosures","nativeExecutions"))
    evidence=dict(observedPairs=dict(trackedAxes=["PSF_PIXEL/3","PSF_PIXEL/4"],
                    heldPixels=cohort,disjointDonorTransfer=donors["summary"]),
                  reservedReplica=dict(separationDegrees=pointings["separationDegrees"],
                    backgroundDetector=pointings["nebulaBackgroundDetector"],
                    blendDetector=pointings["widePairDetector"],backgroundTargetVisitChecks=1015,
                    listedDistinctNights=len(visits),retrievedProducts=retrieved,
                    geometricallyQualifiedScienceFiles=sorted(geometrically_qualified),
                    completeObservationSets=0),
                  outstanding=["Obtain matching science, mask and PSF on independent visits",
                    "Keep field and photometric calibration provenance separate",
                    "Obtain signed trust and R4 admission before native orientation",
                    "Complete independent scientific validation for the seven open families"])
    next_knowledge=dict(knowledge,schema="BKL046_KNOWLEDGE_INCREMENT_V362",baseVersion=361,
                          parentSha256=digest(raw["knowledge"]),incrementV362=evidence,sourcePinsV362=pins)
    data=encode(next_knowledge)
    ledger=dict(prior,schema="BKL046_RESIDUAL_LEDGER_V362",knowledgeSha256=digest(data),
                previousLedgerSha256=digest(raw["ledger"]),reconciliationV362=dict(
                    allScientificAxesPreserved=True,allOwnerCriteriaPreserved=True,evidence=evidence,sourcePins=pins))
    for key in prior.keys()-{"schema","knowledgeSha256","previousLedgerSha256"}:
        assert prior[key]==ledger[key],key
    output.mkdir()
    (output/"conoscenza-v362.json").write_bytes(data)
    (output/"rendiconto-v362.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))