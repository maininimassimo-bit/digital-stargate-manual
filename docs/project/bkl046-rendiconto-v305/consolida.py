"""Attach the reproduced dither weight evidence to the BKL-046 ledger."""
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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V304"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V304"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    report = documents["physicalWeights"]
    require(report["nativeExecutions"] == report["scientificClosures"] == 0
            and report["phaseReplayed"]
            and report["priorGeometrySha256"] == "be5af700ff21291cbdf34af38f3e13c86488c69f4d130357689cf7c6eed07380",
            "WEIGHT_SCOPE")
    rows = []
    for group in report["groups"]:
        equal = group["equal"]["aboveThreshold"]
        weighted = group["weighted"]["aboveThreshold"]
        up, down = group["crossingUp"], group["crossingDown"]
        require(weighted - equal == up - down, "CROSSINGS")
        rows.append(dict(region=group["region"], positions=group["positions"],
                         equal=equal, weighted=weighted, upward=up, downward=down,
                         ideal=group["weightedIdeal"]["aboveThreshold"],
                         stress={k: v["aboveThreshold"] for k, v in group["weightedStress"].items()}))
    require([(r["region"], r["positions"], r["equal"], r["weighted"], r["upward"], r["downward"])
             for r in rows] == [("WFC3/UVIS1", 78, 40, 37, 0, 3),
                                ("WFC3/UVIS2", 86, 47, 44, 0, 3),
                                ("ZTF/Orion CCD8 q1", 83, 35, 21, 0, 14)]
            and all(r["ideal"] == r["positions"] for r in rows), "BANK_COUNTS")
    dependencies = parent["dependencies"]
    limits = [
        "WFC3 uses observed per-exposure pixel uncertainty; ZTF uses calibrated quadrant sky noise.",
        "The 64 perturbation corners are sampled stresses and the threshold 0.1 is diagnostic.",
        "These monochromatic banks do not establish matched-scale native CFA results.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V305", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(physicalWeights=dict(groups=rows, conditionThreshold=0.1), limits=limits)))
    links = {
        "CFA_DITHER_DRIZZLE/2": "Carry registration uncertainty into independent matched-scale native comparisons.",
        "CFA_DITHER_DRIZZLE/3": "Verify how weights and coverage affect native CFA products on the frozen support.",
    }
    for key, next_check in links.items():
        axis = axes[key]
        require("additionalEvidenceV305" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV305"] = dict(references=["physicalWeights"],
                                               nextCheck=next_check, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V305", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV305=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV305"]
    del reverse["reconciliationV305"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v305.json", knowledge),
                        ("rendiconto-v305.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
