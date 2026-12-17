"""Preserve the complete BKL-046 ledger and attach the ZTF uncertainty result."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode()


def consolidate(base, destination):
    sources = json.loads((base / "fonti.json").read_bytes())
    documents = {}
    for key, (_, _, expected) in sources.items():
        raw = (base / "fonti" / (key + ".json")).read_bytes()
        require(digest(raw) == expected, "SOURCE_PIN:" + key)
        documents[key] = json.loads(raw)
    parent = documents["knowledge"]
    previous = documents["ledger"]
    ledger = deepcopy(previous)
    coverage = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                    scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
    axes = {row["id"]: row for row in ledger["axes"]}
    owners = {row["id"]: row for row in ledger["ownerCriteria"]}
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V300"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V300"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    cross = documents["cross"]
    local = documents["local"]
    repair = documents["scmRepair"]
    preparation = documents["scmPreparation"]
    require(cross["schema"] == "BKL046_ZTF_BLANK_SCALE_CROSS_FIELD_V1"
            and local["schema"] == "BKL046_ZTF_BLANK_SCALE_TARGET_FIELD_HELDOUT_V1"
            and local["sourceSha256"] == sources["cross"][2]
            and all(item["uniqueNights"] == 14 and len(item["routes"]) == 8
                    and item["scientificClosures"] == item["nativeExecutions"] == 0
                    for item in (cross, local))
            and set(cross["routes"]) == set(local["routes"]), "NOISE_SCOPE")
    metrics = {}
    for route, transfer in cross["routes"].items():
        require(transfer["M20ToOrion"]["improvedPairs"] == 0
                and len(transfer["M20ToOrion"]["heldOut"]) == 2, "TRANSFER_SCOPE")
        targets = local["routes"][route]
        require(targets["M20"]["trainingPairsPerFold"] == 4
                and targets["Orion"]["trainingPairsPerFold"] == 1, "HELDOUT_SCALE_SCOPE")
        is_input_fit = route.endswith("/native")
        expected = 0 if is_input_fit else 1
        require(transfer["OrionToM20"]["improvedPairs"] == expected
                and len(transfer["OrionToM20"]["heldOut"]) == 5, "TRANSFER_REVERSE")
        if is_input_fit:
            require(targets["M20"]["targetFieldComparison"]["unit"]["wins"] == 4
                    and targets["Orion"]["medianErrors"]["targetField"] >
                    targets["Orion"]["medianErrors"]["unit"], "LOCAL_FIELD_CONTRAST")
        metrics[route] = {
            field: {key: value for key, value in summary.items() if key != "pairs"}
            for field, summary in targets.items()
        }
    require(repair["schema"] == "BKL046_SCM_WITNESS_POWERSHELL51_ARRAY_REPAIR_V1"
            and preparation["schema"] == "BKL046_SCM_WITNESS_ARTIFACT_READINESS_V1"
            and repair["revisedManifestMembers"] == preparation["pinnedMembers"] == 13
            and preparation["originalWindowsPowerShellManifestNested"]
            and preparation["csharpRegistrationEntrypointCompiled"]
            and repair["ordinaryTokenStoppedBeforeServiceRegistration"]
            and not preparation["serviceRegistrationCalled"]
            and not any(item["elevatedExchangeTested"] for item in (repair, preparation)),
            "SCM_SCOPE")
    dependencies = deepcopy(parent["dependencies"])
    task = dependencies["nativeExecution"][0]
    require(task["dependency"] == "Windows administrative context", "SCM_DEPENDENCY_CHANGED")
    task.update(pending="Run the corrected v2 SCM witness in elevated Windows PowerShell 5.1 on DSG-Shared.",
                witnessWrapperSha256=repair["revisedWrapperSha256"],
                evidence="Restricted Session 0 exchange, DPAPI, cleanup and independent canonical-state readback.")
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V301", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(
            ztfCrossFieldScale=dict(uniqueNights=14, independentFieldCount=2, metricsByRoute=metrics,
                                    applicability="Same instrument and band; field, cohort and epoch differ."),
            scmWitnessArrayRepair=dict(wrapperSha256=repair["revisedWrapperSha256"],
                                       membersVerified=13, elevatedExchangeTested=False))))
    links = {"NOISE_FLUX/3": ["cross", "local"],
             "VERSION_BACKEND/1": ["scmRepair", "scmPreparation"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV301" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV301"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V301", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV301=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV301"]
    del reverse["reconciliationV301"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v301.json", knowledge),
                        ("rendiconto-v301.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))