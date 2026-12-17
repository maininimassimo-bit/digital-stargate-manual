"""Append the WFC3 holdout and MARS/ZTF review results to the BKL-046 ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX_SHA = "99a146f9232153e4c75d8ad90f63f50ee3d9dde1469b7b19942f4d2cbebcd5b7"
LINKS = {
    "FILTER_COLOR/2": ["wfc3HeldOutAperture"],
    "FILTER_COLOR/3": ["wfc3HeldOutAperture"],
    "PSF_PIXEL/2": ["orionRegistrationSensitivity"],
    "VERSION_BACKEND/2": ["m20ReplicaReview", "orionGridInvariant"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": [
        "wfc3HeldOutAperture", "orionRegistrationSensitivity", "m20ReplicaReview", "orionGridInvariant"
    ],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": [
        "wfc3HeldOutAperture", "orionRegistrationSensitivity", "m20ReplicaReview", "orionGridInvariant"
    ],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": [
        "wfc3HeldOutAperture", "orionRegistrationSensitivity", "m20ReplicaReview", "orionGridInvariant"
    ],
}


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False) + "\n").encode()


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source: {path.name}")
    return json.loads(raw)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate_parent(ledger, knowledge, sources):
    need(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
         and len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"])
         and len({row["id"].partition("/")[0] for row in ledger["axes"]}) == 7
         and len(ledger["ownerCriteria"]) == 19
         and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
         and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
         and not knowledge["finalKnowledgeAccepted"] and not knowledge["scientificClosures"]
         and ledger["knowledgeSha256"] == sources["knowledge"]["sha256"], "Unexpected parent scope")


def derive(inputs, sources):
    held, m20, angles, rules, inter, grid = (inputs[name] for name in
        ("heldOut", "m20", "angles", "rules", "interpolation", "grid"))
    need(all(row["scientificClosures"] == row["nativeExecutions"] == 0 for row in inputs.values()),
         "Offline evidence has been promoted")
    folds = held["scenarios"]
    same = folds["GRW70_SAME_UVIS2_LEAVE_ONE_OUT"]["summary"]
    qe = same["byVariant"]["qe002"]
    cross = folds["GRW70_UVIS2_to_UVIS1"]["summary"]
    need(len(folds) == 5 and same["heldOutVisits"] == 6 and cross["heldOutVisits"] == 2
         and qe["correctUnadjusted"] == 4 and qe["correctAdjusted"] == 6
         and qe["meanAdjustedError"] > qe["meanUnadjustedError"], "Unexpected holdout scope")
    normal, stopped = (m20["cases"][name] for name in ("normal", "nonZeroExit"))
    need(len(m20["cases"]) == 11 and m20["canonicalStateIdentical"]
         and m20["actualOriginalParentExit"] and m20["actualTerminalFramingAndReadback"]
         and not m20["canonicalAdmissionRequested"]
         and normal["releaseReceiptVerified"] and not stopped["releaseReceiptVerified"]
         and stopped["replicaReservationRetained"] and stopped["exitCode"] == 17
         and set(normal["offlineReview"]["negatives"]) ==
             {"foreignCreationTime", "foreignReservation", "modifiedReceipt"}
         and all(normal["offlineReview"]["negatives"].values()), "Unexpected M20 replica scope")
    excess = sum(bool(ap["anglesExceeding"]) for field in angles["fields"].values()
                 for step in field.values() for ap in step["apertures"].values())
    need(excess == 12 and angles["originalEightDirectionReplayExact"]
         and not angles["nativeAcceptanceLimitsApproved"] and len(rules["cases"]) == 13
         and rules["simulatedMeasurements"] and inter["testRampAndIdentityPassed"], "Unexpected numeric fixture scope")
    cases = grid["cases"]
    need(len(cases) == 7 and cases["identity"]["validatedPixels"] == 9461760
         and cases["identity"]["wcsSamples"] == 1089
         and cases["wcsOnly"]["reason"] == "ZTF_XISF_WCS_DRIFT"
         and all(cases[f"{m}PixelsOnly"]["reason"] == "ZTF_XISF_TREATMENT_PIXELS" for m in ("bilinear", "cubic"))
         and not grid["canonicalAdmissionRequested"] and grid["syntheticModel"], "Unexpected grid scope")
    return dict(
        wfc3HeldOutAperture=dict(source=sources["heldOut"], qeUvis2=qe,
                                reverseVectorErrorMmag=cross["vectorMeanError"],
                                reverseZeroVectorErrorMmag=cross["zeroVectorMeanError"],
                                physicalPsfIsolated=False),
        m20ReplicaReview=dict(source=sources["m20"], replicaCases=len(m20["cases"]),
                              nominal=normal["offlineReview"], nonzeroExit=stopped["offlineReview"],
                              canonicalAdmission=False, nativeAtlasReasonVerified=False),
        orionRegistrationSensitivity=dict(sources=[sources[n] for n in ("angles", "rules", "interpolation")],
              previousEnvelopeExceedingCombinations=excess, testedAnglesInExtendedGrid=32,
              candidateReviewCases=len(rules["cases"]),
              matchedSupportOneTenthPixelP90ByField={
                  k: field["summary"]["0.1"]["maximumP90ByAperture"] for k, field in inter["fields"].items()
              }, physicalPsfIsolated=False, thresholdsApproved=False),
        orionGridInvariant=dict(source=sources["grid"], nominal=cases["identity"],
                               injectedShiftPx=grid["injectedShiftPx"], testResults=cases,
                               nativeGridVerified=False),
    )


def main(index, input_dir, output):
    sources = pinned(index, INDEX_SHA)
    data = {n: pinned(input_dir / f"{n}.json", item["sha256"]) for n, item in sources.items()}
    ledger, parent = data.pop("ledger"), data.pop("knowledge")
    validate_parent(ledger, parent, sources)
    findings = derive(data, sources)
    linked = set()
    for rows in (ledger["axes"], ledger["ownerCriteria"]):
        for row in rows:
            if row["id"] in LINKS:
                linked.add(row["id"])
                row["additionalEvidenceV284"] = dict(references=LINKS[row["id"]], statusChanged=False)
    need(linked == set(LINKS), "Missing criterion link")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V284",
                            baseVersion=parent["baseVersion"], delivery=parent["delivery"],
                            parentSha256=sources["knowledge"]["sha256"],
                            additions=findings, finalKnowledgeAccepted=False, scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V284",
                  previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV284=dict(sources=sources, findings=findings, criteriaSupplemented=sorted(linked)))
    output.mkdir()
    for name, raw in (("conoscenza-v284.json", knowledge), ("rendiconto-v284.json", encode(ledger))):
        with (output / name).open("xb") as writer:
            writer.write(raw)
        print(name, sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
