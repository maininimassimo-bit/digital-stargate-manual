"""Append the verified requirement trace to the BKL-046 knowledge and ledger."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

def encode(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    documents = {}
    for name, pin in pins.items():
        raw = (root / "fonti" / f"{name}.json").read_bytes()
        need(sha256(raw).hexdigest() == pin["sha256"], f"Source changed: {name}")
        documents[name] = json.loads(raw)

    parent, previous = documents["knowledge"], documents["ledger"]
    criteria, provenance, rows, pjsr = (documents[name] for name in ("criteria", "provenance", "rows", "pjsr"))
    coverage = previous["coverage"]
    need(previous["knowledgeSha256"] == pins["knowledge"]["sha256"]
         and coverage == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                              scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
         and not previous["completeGithubTransferVerified"] and not previous["finalKnowledgeAccepted"],
         "Unexpected predecessor state")
    need(criteria["criteriaInLedger"] == 14521 and criteria["matchingRecords"]["criteriaSha256"] == 4920
         and provenance["githubIndexReproducedByteForByte"]
         and provenance["earlierMismatchesReconciled"] == len(rows["historicalV562ToV599Changes"]) == 77
         and rows["matchedPublishedV599Rows"] == rows["matchedArchivedV600Rows"] == 4920
         and pjsr["rowReplaySha256"] == pins["rows"]["sha256"]
         and pjsr["documentaryAttestationsPendingAuthoritativeAcceptance"] == len(rows["v599ToV600DocumentaryChanges"]) == 239
         and pjsr["evidenceFilesVerified"] == 643 and not pjsr["errors"]
         and pjsr["scientificAdmissionsInAttestations"] == 0
         and all(not item["scientificAdjudicationPerformed"] for item in (criteria, provenance, rows, pjsr)),
         "Unexpected evidence coverage or scope")

    trace = dict(requirements=4920, criteria=14521, criteriaFingerprintsRecomputed=4920,
                 fullV599MatrixRowFingerprintsRecomputed=4920, v562ToV599RowsReconciled=77,
                 v600DocumentaryAttestationsPending=239, localAttachmentsRehashed=643,
                 localAttachmentBytes=pjsr["verifiedBytes"],
                 limits=["The 643 attachments were verified from local archival copies.",
                         "The scoped documentary attestations remain pending authoritative acceptance.",
                         "Native behavior, scientific coverage and complete remote recovery remain open."])
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V322",
                            baseVersion=parent["baseVersion"], parentSha256=pins["knowledge"]["sha256"],
                            delivery=parent["delivery"], dependencies=parent["dependencies"],
                            scientificClosures=0, finalKnowledgeAccepted=False,
                            additions=dict(requirementTraceability=trace)))

    refs = {
        "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03": ["criteria", "rows", "pjsr"],
        "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": ["provenance", "rows", "pjsr"],
        "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_09": ["criteria", "provenance", "rows", "pjsr"],
    }
    ledger = deepcopy(previous)
    found = set()
    for item in ledger["ownerCriteria"]:
        key = item["id"]
        if key in refs:
            need(item["status"] == "NOT_YET_SATISFIED", f"Unexpected criterion status: {key}")
            item["additionalEvidenceV322"] = dict(references=refs[key], statusChanged=False)
            found.add(key)
    need(found == refs.keys(), "Missing criterion")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V322", previousLedgerSha256=pins["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV322=dict(sources=pins, ownerCriteriaSupplemented=sorted(found), trace=trace))

    recovered = deepcopy(ledger)
    for item in recovered["ownerCriteria"]:
        if item["id"] in found:
            del item["additionalEvidenceV322"]
    del recovered["reconciliationV322"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        recovered[key] = previous[key]
    need(recovered == previous, "Unexpected change outside the reconciliation")

    output.mkdir()
    for name, raw in (("conoscenza-v322.json", knowledge), ("rendiconto-v322.json", encode(ledger))):
        with (output / name).open("xb") as stream:
            stream.write(raw)
        print(name, sha256(raw).hexdigest())

if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
