"""Record the API-probe runtime transition and held M20 stellar evidence."""

from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            + "\n").encode()


def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    inputs = {}
    for key, pin in pins.items():
        raw = (root / "fonti" / f"{key}.json").read_bytes()
        require(sha256(raw).hexdigest() == pin["sha256"], key)
        inputs[key] = json.loads(raw)
    knowledge, ledger = inputs["knowledge"], inputs["ledger"]
    require(knowledge["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V327"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V327"
            and ledger["knowledgeSha256"] == pins["knowledge"]["sha256"], "Unexpected parent")
    require(ledger["coverage"] == dict(criteria=14521, requirements=4920,
            ownerCriteriaOpen=19, scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
            and not ledger["completeGithubTransferVerified"]
            and not ledger["finalKnowledgeAccepted"], "Coverage or delivery status")

    installation, runtime, candidate, custody, status, refusal, preflight = (
        inputs[key] for key in ("installed", "runtime", "candidate", "custody", "status", "refusal", "preflight")
    )
    former = {row["descriptorSha256"] for row in installation["descriptions"]}
    generated = {row["candidateSha256"] for row in candidate["descriptors"]}
    require(len(former) == len(generated) == 2 and former.isdisjoint(generated)
            and former == {row["oldDescriptorSha256"] for row in candidate["descriptors"]}
            and installation["distinctPinnedFiles"] == candidate["uniqueDescriptorRows"] == 69
            and all(row["python"]["state"] == "MISSING" for row in installation["descriptions"]),
            "Unexpected reissue mapping")
    require(candidate["pythonSha256"] == runtime["pythonSha256"]
            and candidate["formerCandidateIntact"] and candidate["files"] == 41
            and len(runtime["cases"]) == 9
            and sum(row["witnessEntered"] for row in runtime["cases"]) == 2, "Runtime qualification")
    require(custody["candidateSha256"] in generated and custody["coordinatorProcessScannerUsed"]
            and custody["parentTerminalFrameFixture"]
            and custody["cases"][0]["scratchReleaseVerified"]
            and custody["cases"][1]["scratchRetentionVerified"]
            and all(row["operationalStateAccesses"] == 0 for row in custody["cases"]), "Custody scope")
    require(generated == {row["candidateSha256"] for row in status["descriptors"]}
            == {row["descriptorSha256"] for row in refusal["results"]}
            and status["totalStatusFrames"] == 4 and not status["canonicalAdmissionRequested"]
            and all(test["parentBootstrapExecuted"] and test["sameOriginalParent"]
                    and not test["prepareAttempted"] for row in status["descriptors"] for test in row["cases"])
            and refusal["reviewWitnessesInMemoryOnly"] and refusal["admissionInScratchOnly"]
            and all(row["actualStorageCustody"] and row["missingPrepareRejectedByParent"]
                    and row["canonicalRegistryAccesses"] == 0 for row in refusal["results"]), "Controller scope")
    require(preflight["plansVerified"] == 2 and len(preflight["commonSources"]) == 5
            and preflight["stateDirectoryIdentityVerified"] and not preflight["stateContentsRead"]
            and not preflight["prepareSent"] and not preflight["admissionRequested"], "Preflight scope")

    pixel, centroids, wings = (inputs[name] for name in ("pixel","centroids","wings"))
    visits = wings["results"]["visits"]
    require(set(pixel["results"]) == set(centroids["results"]) == set(visits) and len(visits) == 4
            and all(source["nativeExecutions"] == source["scientificClosures"] == 0
                    for source in (pixel,centroids,wings)), "Visit roster or science scope")
    require(centroids["centroidFitExcludesTargetQuadrant"]
            and wings["targetOffsetsFitExcludingEachHeldQuadrant"]
            and len(wings["results"]["models"]) == 5
            and all(len(visit["folds"]) == 4 and all(row["selectedModel"] == 0 for row in visit["folds"])
                    for visit in visits.values()), "Held fit or model selection")
    comparison = {}
    for night, visit in visits.items():
        resolved = pixel["results"][night]
        predicted = centroids["results"][night]["methods"]
        med = predicted["offset"]
        require(resolved["ztfPixel9"]["medianAbs"][1] < resolved["ztfCenter"]["medianAbs"][1]
                and med["ztfPixel9"]["medianAbs"][1] < med["ztfCenter"]["medianAbs"][1], "Different pixel result")
        comparison[night] = dict(
            matchedMeasuredCenterStars=resolved["paired"],
            matchedPredictedCenterStars=centroids["results"][night]["paired"],
            matchedWingStars=visit["paired"],
            at2CenterVsIntegratedMeasured=[resolved[k]["medianAbs"][1] for k in ("ztfCenter","ztfPixel9")],
            at2CenterVsIntegratedPredicted=[med[k]["medianAbs"][1] for k in ("ztfCenter","ztfPixel9")],
            predictedMedianOffsetArcsec=med["astrometryMedianArcsec"],
            at3BaselineAndWingArms=[model["medianAbs"][2] for model in visit["models"]],
        )
    evidence = dict(
        apiProbeR4=dict(references=["installed","runtime","candidate","custody","status","refusal","preflight"],
            state="REBUILT_PARENT_STATUS_AND_REFUSAL_VERIFIED_IN_ISOLATION",
            candidateDescriptorSha256=sorted(generated), canonicalAdmission=False, nativeExecution=False,
            exactIndependentReviewsPending=True, realPreparePending=True),
        m20StellarPixelResponse=dict(references=["pixel","centroids","wings"], visits=comparison,
            selectedSingleKernelFolds=16, diffuseTransferVerified=False, scientificAcceptance=False),
    )
    knowledge_raw = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V328", baseVersion=knowledge["baseVersion"],
        parentSha256=pins["knowledge"]["sha256"], delivery=knowledge["delivery"], dependencies=knowledge["dependencies"],
        scientificClosures=0, finalKnowledgeAccepted=False, additions=evidence))
    references = {
        "PSF_PIXEL/1": ["pixel", "wings"],
        "PSF_PIXEL/2": ["pixel", "centroids"],
    }
    updated_axes = []
    matched_axes = set()
    for axis in ledger["axes"]:
        name = axis["id"]
        if name in references:
            require(axis["open"] and "additionalEvidenceV328" not in axis, "Unexpected axis change")
            axis = dict(axis, additionalEvidenceV328=dict(references=references[name],statusChanged=False))
            matched_axes.add(name)
        updated_axes.append(axis)
    require(matched_axes == references.keys(), "Missing exact PSF axes")
    result = dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V328", axes=updated_axes,
        previousLedgerSha256=pins["ledger"]["sha256"], knowledgeSha256=sha256(knowledge_raw).hexdigest(),
        scientificClosuresAdded=0, reconciliationV328=dict(sources=pins, criteriaSupplemented=sorted(matched_axes),
        operationalEvidence=evidence["apiProbeR4"]["state"]))
    output.mkdir()
    for name, raw in (("conoscenza-v328.json", knowledge_raw), ("rendiconto-v328.json", encode(result))):
        with (output/name).open("xb") as stream:
            stream.write(raw)
        print(name,sha256(raw).hexdigest())


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))