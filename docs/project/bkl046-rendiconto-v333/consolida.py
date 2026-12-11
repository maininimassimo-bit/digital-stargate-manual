"""Append verified contrast, guardian and capacity evidence to BKL-046."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(value):
    return sha256(value).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def main(root, output):
    pins = json.loads((root / "fonti.json").read_text(encoding="utf-8-sig"))
    require(set(pins) == {"knowledge", "ledger", "contrast", "guardian", "capacity"}, "PIN_SET")
    data = {}
    for key, pin in pins.items():
        raw = (root / "fonti" / f"{key}.json").read_bytes()
        require(len(raw) == pin["byteLength"] and digest(raw) == pin["sha256"], f"SOURCE_{key}")
        data[key] = json.loads(raw)

    knowledge, ledger = data["knowledge"], data["ledger"]
    coverage = dict(criteria=14521, requirements=4920, ownerCriteriaOpen=19,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    require(knowledge["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V332" and
            ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V332" and
            ledger["knowledgeSha256"] == pins["knowledge"]["sha256"] and ledger["coverage"] == coverage and
            len(ledger["axes"]) == 25 and all(row["open"] for row in ledger["axes"]) and
            len(ledger["ownerCriteria"]) == 19 and
            all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"]) and
            not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"], "PARENT")

    contrast = data["contrast"]
    require(contrast["schema"] == "BKL046_M8_MUSE_VPHAS_DISJOINT_CONTRAST_V1" and
            len(contrast["pointings"]) == 3 and
            sum(row["bins"] for row in contrast["pointings"].values()) == 396 and
            contrast["observedDataReused"] and not contrast["observedSelection"] and
            contrast["newPointings"] == contrast["nativeExecutions"] == contrast["scientificClosures"] == 0 and
            not contrast["absoluteDiffuseCalibrationAccepted"], "CONTRAST_SCOPE")
    fields = {}
    for name, row in contrast["pointings"].items():
        pairs = row["disjointEndpoints"]
        require(len(pairs) == row["disjointGreedy"]["pairs"] and
                len({endpoint for pair in pairs for endpoint in pair}) == 2 * len(pairs) and
                len(row["scenarios"]) == 18 and len(row["gridCases"]) == 27 and row["gridUsableCount"] == 25,
                "CONTRAST_DESIGN")
        fields[name] = dict(pairs=len(pairs), nominalRatio=row["disjointGreedy"]["medianObservedOverPredicted"],
                            selectedGridMedianRange=row["gridMedianRange"])
    guardian = data["guardian"]
    require(len(guardian["loss"]) == 2 and
            all(row["milestone"] == "BKL-051" and row["afterGuardianExitWin32"] == 32 and
                row["afterParentExitWin32"] == 0 and row["reservationRecordsPreserved"] == 3 and
                row["releaseRefused"] and row["startRefusedBeforeDispatch"] for row in guardian["loss"]) and
            not guardian["nativeAdmissionRequested"] and not guardian["pixInsightStarted"] and
            guardian["canonicalRegistryAccesses"] == 0, "SHARED_GUARDIAN")
    capacity = data["capacity"]
    require(capacity["capacityPass"] and capacity["trackedArtifactsOnly"] and not capacity["nativePeakMeasured"] and
            not capacity["admissionRequested"] and not capacity["pixInsightStarted"] and
            all(capacity["available"][name] >= amount for name, amount in capacity["minimum"].items()),
            "CAPACITY_SNAPSHOT")

    additions = dict(sources={key: pins[key] for key in ("contrast", "guardian", "capacity")},
                     m8DisjointContrast=dict(pointings=fields, newPointings=0, absoluteCalibrationAccepted=False,
                                             relatedAxes=["FILTER_COLOR/4"]),
                     sharedGuardianLoss=dict(clientMilestone="BKL-051", replicas=2, nativeAdmission=False),
                     marsV9Capacity=dict(available=capacity["available"], minimum=capacity["minimum"],
                                         measuredUnderLoad=False, repeatBeforeAdmission=True))
    next_knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V333", baseVersion=knowledge["baseVersion"],
                                 parentSha256=pins["knowledge"]["sha256"], delivery=knowledge["delivery"],
                                 dependencies=knowledge["dependencies"], scientificClosures=0,
                                 finalKnowledgeAccepted=False, additions=additions))
    next_ledger = dict(ledger, schema="BKL046_RESIDUAL_LEDGER_V333", previousLedgerSha256=pins["ledger"]["sha256"],
                       knowledgeSha256=digest(next_knowledge), scientificClosuresAdded=0,
                       reconciliationV333=dict(evidence=additions, allScientificAxesPreserved=True,
                                               allOwnerCriteriaPreserved=True))
    require(all(next_ledger[key] == ledger[key] for key in ("axes", "ownerCriteria", "coverage")), "LEDGER_SCOPE")
    raw_ledger = encode(next_ledger)
    output.mkdir()
    for name, raw in (("conoscenza-v333.json", next_knowledge), ("rendiconto-v333.json", raw_ledger)):
        with (output / name).open("xb") as target:
            target.write(raw)
    print(json.dumps(dict(knowledgeSha256=digest(next_knowledge), ledgerSha256=digest(raw_ledger), coverage=coverage)))


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))