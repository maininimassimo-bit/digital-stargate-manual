"""Add pinned UVIS1 joint-color evidence to the BKL-046 ledger."""
from hashlib import sha256
import json
from pathlib import Path
import sys

SOURCES = {
    "rendiconto-v281.json": {
        "commit": "f83ddf8e08692a6ab2b33f33b265f84a8b432b33",
        "path": "docs/project/bkl046-residual-evidence-v281/rendiconto-v281.json",
        "sha256": "33a53208d8d37b42c9c232138022a03a7e4b0f9335ddd42fee991acd3ee986f8",
    },
    "conoscenza-v281.json": {
        "commit": "f83ddf8e08692a6ab2b33f33b265f84a8b432b33",
        "path": "docs/project/bkl046-residual-evidence-v281/conoscenza-v281.json",
        "sha256": "e332331b65a6da26f91a3ffcdfa2d449608d27f7695c440e01897b0fa4f6c372",
    },
    "riscontro.json": {
        "commit": "12297ba01565f576ea060216dac3259613666512",
        "path": "docs/project/bkl046-wfc3-uvis1-joint-color-20261207/riscontro.json",
        "sha256": "b3cdb6c8485d6fe969d6fb6300306f1169c9c810104a3bfa9c25bf337fe274ea",
    },
}
COVERAGE = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
LINKS = {
    "FILTER_COLOR/2",
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04",
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05",
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03",
}
FINDING = "uvis1JointColorTwoStandards"


def load(path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SOURCES[path.name]["sha256"]:
        raise ValueError(f"Unexpected input: {path.name}")
    return json.loads(raw)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def main(parent, source, output):
    ledger = load(parent / "rendiconto-v281.json")
    knowledge_parent = load(parent / "conoscenza-v281.json")
    evidence = load(source / "riscontro.json")
    if (ledger["coverage"] != COVERAGE or len(ledger["axes"]) != 25
            or not all(row["open"] for row in ledger["axes"])
            or len({row["id"].partition("/")[0] for row in ledger["axes"]}) != 7
            or len(ledger["ownerCriteria"]) != 19
            or any(row["status"] != "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            or ledger["knowledgeSha256"] != SOURCES["conoscenza-v281.json"]["sha256"]
            or ledger["completeGithubTransferVerified"] or ledger["finalKnowledgeAccepted"]
            or knowledge_parent["finalKnowledgeAccepted"] or knowledge_parent["scientificClosures"]):
        raise ValueError("Unexpected parent state")
    if (evidence["schema"] != "BKL046_WFC3_UVIS1_JOINT_COLOR_V1"
            or evidence["chip"] != 1 or evidence["scientificClosures"] or evidence["nativeExecutions"]
            or set(evidence["apertures"]) != {"5", "10"}
            or not 0 <= evidence["maximumClosureErrorMmag"] <= 1e-6):
        raise ValueError("Unexpected evidence scope")

    apertures = {}
    for radius, row in evidence["apertures"].items():
        if (len(row["visitScores"]) != 4 or set(row["meanByStar"]) != {"GD153", "GRW70"}
                or set(row["leaveOneVisitOut"]) != set(row["visitScores"])
                or set(row["leaveOneStarOut"]) != {"GD153", "GRW70"}):
            raise ValueError(f"Unexpected visit or holdout scope at {radius} px")
        scores = row["meanScore"]
        if set(scores) != {"official", "filter002", "qe002", "both002"}:
            raise ValueError(f"Unexpected response models at {radius} px")
        apertures[radius] = dict(
            meanMmag=scores,
            byStandardMmag=row["meanByStar"],
            selectedWhenExcludingVisit={k: v["selected"] for k, v in row["leaveOneVisitOut"].items()},
            selectedWhenExcludingStandard={k: v["selected"] for k, v in row["leaveOneStarOut"].items()},
        )

    findings = {FINDING: dict(
        source=SOURCES["riscontro.json"], chip=1, standards=["GD153", "GRW70"],
        physicalVisitsPerStandard=2, orthonormalContrasts=2, apertures=apertures,
        maximumClosureErrorMmag=evidence["maximumClosureErrorMmag"],
        hardwareCalibration=False, independentNativeValidation=False,
        scope="Il confronto riusa quattro visite di due standard. Le perturbazioni non sono misure di risposta fisica."
    )}
    touched = set()
    for rows in (ledger["axes"], ledger["ownerCriteria"]):
        for row in rows:
            if row["id"] in LINKS:
                touched.add(row["id"])
                row["additionalEvidenceV282"] = dict(references=[FINDING], statusChanged=False)
    if touched != LINKS:
        raise ValueError("Missing criterion links")
    knowledge = dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V282",
                     baseVersion=knowledge_parent["baseVersion"], delivery=knowledge_parent["delivery"],
                     parentSha256=SOURCES["conoscenza-v281.json"]["sha256"],
                     additions=findings, finalKnowledgeAccepted=False, scientificClosures=0)
    knowledge_raw = encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V282",
                  previousLedgerSha256=SOURCES["rendiconto-v281.json"]["sha256"],
                  knowledgeSha256=sha256(knowledge_raw).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV282=dict(sources=SOURCES, findings=findings, criteriaSupplemented=sorted(touched)))
    output.mkdir()
    for name, raw in (("conoscenza-v282.json", knowledge_raw), ("rendiconto-v282.json", encode(ledger))):
        with (output / name).open("xb") as writer:
            writer.write(raw)
        print(name, sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
