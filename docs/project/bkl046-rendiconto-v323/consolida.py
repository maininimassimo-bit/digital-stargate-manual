"""Append MUSE blocked transfer outcomes to the BKL-046 knowledge and ledger."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def encode(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    documents = {}
    for name, pin in pins.items():
        raw = (root / "fonti" / f"{name}.json").read_bytes()
        need(sha256(raw).hexdigest() == pin["sha256"], f"Source changed: {name}")
        documents[name] = json.loads(raw)
    parent, previous, blocks, transfer, local = (documents[name] for name in
        ("knowledge", "ledger", "blocks", "transfer", "local"))
    need(previous["knowledgeSha256"] == pins["knowledge"]["sha256"]
         and previous["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
            scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
         and not previous["completeGithubTransferVerified"] and not previous["finalKnowledgeAccepted"],
         "Unexpected predecessor state")
    need(all(item["nativeExecutions"] == item["scientificClosures"] == 0
             for item in (blocks, transfer, local))
         and len(blocks["folds"]) == 4 and len(blocks["results"]) == 432
         and transfer["evaluationProducts"] == 3 and transfer["evaluationCutouts"] == 6
         and len(transfer["results"]) == local["priorRosterReplayed"] == len(local["results"]) == 426
         and len(transfer["excluded"]) == 50 and not local["abstentions"], "Unexpected evidence scope")

    def index(rows):
        return {(r["cutout"], r["window"], tuple(r["pixel"]), r["apertureWidth"]): r for r in rows}
    old, new = index(transfer["results"]), index(local["results"])
    need(old.keys() == new.keys() and len(new) == 426, "Unpaired comparisons")
    for key, current in new.items():
        reference = old[key]
        need(current["product"] == reference["product"] and all(
             current["relativeError"][target] == reference["relativeError"][source]
             for target, source in (("stat", "stat"), ("transferredDiagonal", "pooledDiagonal"),
                                    ("transferredSpatial", "pooledSpatial"))), "Comparison mismatch")

    cohorts = {name: result for name, result in local["summary"].items() if name != "pooled"}
    need(len(cohorts) == 3 and all(not row["5"]["errors"]["localSpatial"]["bothThresholdsMet"]
         for row in cohorts.values()), "Unexpected 5x5 qualification")
    evidence = dict(
        references=["blocks", "transfer", "local"],
        within30Dor=dict(heldCases=len(blocks["results"]), summary=blocks["summary"]),
        transferToNGC1850=dict(heldCases=len(transfer["results"]), excludedApertureWindows=len(transfer["excluded"]),
                              summary=transfer["summary"]),
        localNGC1850=dict(matchedCases=len(new), summary=local["summary"]),
        supportedDecision="Estimate covariance locally when evaluating this diagnostic. The tested transfer of the full 30 Dor spatial matrix inflated errors on NGC 1850.",
        limits=["The 5x5 local model met the median error threshold in all three NGC 1850 products, but missed the tail threshold in each product.",
                "Products may share field structure. Spectral residuals include possible scene or sky contamination.",
                "The empirical continuum residual statistic cannot establish line-flux uncertainty or native behavior."],
        stillRequired=["Frozen noise domains and independent acquisition controls with reproducible endpoint uncertainty.",
                       "Native measurements with all failures preserved and the scientific limits stated."],
    )
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V323",
        baseVersion=parent["baseVersion"], parentSha256=pins["knowledge"]["sha256"],
        delivery=parent["delivery"], dependencies=parent["dependencies"],
        scientificClosures=0, finalKnowledgeAccepted=False,
        additions=dict(museSpatialCovarianceTransfer=evidence)))
    ledger = deepcopy(previous)
    axes = [row for row in ledger["axes"] if row["id"] == "NOISE_FLUX/3"]
    need(len(axes) == 1 and axes[0]["open"] and "additionalEvidenceV323" not in axes[0],
         "Unexpected axis state")
    axes[0]["additionalEvidenceV323"] = dict(references=evidence["references"], statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V323", previousLedgerSha256=pins["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV323=dict(sources=pins, criteriaSupplemented=["NOISE_FLUX/3"],
                                          scope="MUSE continuum-residual transfer and local spatial covariance"))
    recovered = deepcopy(ledger)
    for row in recovered["axes"]:
        if row["id"] == "NOISE_FLUX/3":
            del row["additionalEvidenceV323"]
    del recovered["reconciliationV323"]
    for key in ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded"):
        recovered[key] = previous[key]
    need(recovered == previous, "Unexpected change outside the reconciliation")
    output.mkdir()
    for name, raw in (("conoscenza-v323.json", knowledge), ("rendiconto-v323.json", encode(ledger))):
        with (output / name).open("xb") as stream:
            stream.write(raw)
        print(name, sha256(raw).hexdigest())

if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
