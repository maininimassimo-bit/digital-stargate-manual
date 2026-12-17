"""Consolidate WFC3 transfer and aperture evidence without promoting BKL-046 criteria."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

SOURCES = {
    "rendiconto-v282.json": (
        "0ac3bbf61e2175882fcc909f60289254f9ccb0cb",
        "bkl046-residual-evidence-v282",
        "fcd0eba48a50444d56ab542e4342155db3aab55e2670ea8397c3a717c5495dd9",
    ),
    "conoscenza-v282.json": (
        "0ac3bbf61e2175882fcc909f60289254f9ccb0cb",
        "bkl046-residual-evidence-v282",
        "ef3d5e43ebf9be48fe6a7c66db22ce9733aec67686fd49992fa5e72f1d7fbf18",
    ),
    "uvis2": (
        "440eafa8005cd4003afb4f9940561d5273cf98ad",
        "bkl046-wfc3-joint-color-uvis2-transfer-20261207",
        "de12a5a946c29158e81b963067fd2763f443f46c6b5c45dc801a89a4f9232c46",
    ),
    "aperture": (
        "743ba2fd9547208b638227d3647e0a760a5fc13a",
        "bkl046-wfc3-color-aperture-projection-20261207",
        "cc7aba22640ecbd62bc0e984cc634a3e5758297866284e89c75e7da85b8456e3",
    ),
}
TRANS = "uvis2JointColorTransfer"
AP = "wfc3ColorApertureProjection"
LINKS = {
    "FILTER_COLOR/2": [TRANS, AP],
    "FILTER_COLOR/3": [AP],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": [TRANS, AP],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": [TRANS, AP],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": [TRANS, AP],
}


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def load(source, path):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SOURCES[source][2]:
        raise ValueError(f"Source differs: {source}")
    return json.loads(raw)


def transfer(result):
    if (result["schema"] != "BKL046_WFC3_JOINT_COLOR_CROSS_CHIP_RESULT_V1"
            or set(result["apertures"]) != {"5", "10"}):
        raise ValueError("Unexpected transfer schema")
    apertures = {}
    for radius, group in result["apertures"].items():
        if len(group["heldOutScores"]) != 6 or set(group["heldOutScores"]) != set(group["winningModels"]):
            raise ValueError("Unexpected transfer support")
        counts = dict(Counter(group["winningModels"].values()))
        scores = group["heldOutMean"]
        if group["trainedModel"] != "official" or min(scores, key=scores.get) != group["trainedModel"]:
            raise ValueError("Transfer ranking differs")
        apertures[radius] = dict(trainedModel=group["trainedModel"], heldOutMeanMmag=scores,
                                 visitWins=counts, reverse=group["reverseSameStandard"])
    return dict(apertures=apertures, heldOutStandard="GRW70", heldOutVisits=6,
                trainingStandards=2, trainingVisits=4, chipEffectIsolated=False)


def aperture(result):
    if result["schema"] != "BKL046_WFC3_COLOR_APERTURE_PROJECTION_V1":
        raise ValueError("Unexpected aperture schema")
    cohorts = result["cohorts"]
    if {key: len(rows) for key, rows in cohorts.items()} != {"GD153/UVIS1": 2, "GRW70/UVIS1": 2, "GRW70/UVIS2": 6}:
        raise ValueError("Unexpected aperture support")
    switches = []
    for cohort, visits in cohorts.items():
        for visit, details in visits.items():
            for variant, row in details["variantMeans"].items():
                if abs(row["delta10"] - row["delta5"] - row["apertureProjection"]) > 1e-6:
                    raise ValueError(f"Invalid decomposition: {visit}/{variant}")
                if row["delta5"] * row["delta10"] < 0:
                    switches.append(dict(cohort=cohort, visit=visit, variant=variant, **row))
    if len(switches) != 3 or any(row["variant"] != "qe002" or row["delta5"] >= 0 for row in switches):
        raise ValueError("Unexpected aperture switches")
    return dict(aperturePx=[5, 10], physicalVisits=10, pairedSwitchesMmagSquared=switches,
                expression="2 * (r10 - r5) dot (variant - nominal)",
                chromaticPsfEffectIsolated=False, hardwareCalibration=False)


def main(prior, uv, ap, output):
    ledger = load("rendiconto-v282.json", prior / "rendiconto-v282.json")
    parent = load("conoscenza-v282.json", prior / "conoscenza-v282.json")
    if (ledger["coverage"] != dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                                   scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)
            or len(ledger["axes"]) != 25 or not all(row["open"] for row in ledger["axes"])
            or len({row["id"].partition("/")[0] for row in ledger["axes"]}) != 7
            or len(ledger["ownerCriteria"]) != 19
            or any(row["status"] != "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            or ledger["knowledgeSha256"] != SOURCES["conoscenza-v282.json"][2]
            or ledger["completeGithubTransferVerified"] or ledger["finalKnowledgeAccepted"]
            or parent["finalKnowledgeAccepted"] or parent["scientificClosures"]):
        raise ValueError("Unexpected predecessor state")
    inputs = {key: load(key, path) for key, path in (("uvis2", uv), ("aperture", ap))}
    if any(row["nativeExecutions"] or row["scientificClosures"] for row in inputs.values()):
        raise ValueError("Unexpected scientific promotion")
    sources = {
        key: dict(commit=commit, path=f"docs/project/{folder}/{key if key.endswith('.json') else 'riscontro.json'}",
                  sha256=digest)
        for key, (commit, folder, digest) in SOURCES.items()
    }
    findings = {TRANS: dict(source=sources["uvis2"], **transfer(inputs["uvis2"])),
                AP: dict(source=sources["aperture"], **aperture(inputs["aperture"]))}
    visited = set()
    for rows in (ledger["axes"], ledger["ownerCriteria"]):
        for row in rows:
            if row["id"] in LINKS:
                visited.add(row["id"])
                row["additionalEvidenceV283"] = dict(references=LINKS[row["id"]], statusChanged=False)
    if visited != set(LINKS):
        raise ValueError("Missing linked criterion")
    knowledge = encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V283",
                            baseVersion=parent["baseVersion"], delivery=parent["delivery"],
                            parentSha256=SOURCES["conoscenza-v282.json"][2],
                            additions=findings, finalKnowledgeAccepted=False, scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V283",
                  previousLedgerSha256=SOURCES["rendiconto-v282.json"][2],
                  knowledgeSha256=sha256(knowledge).hexdigest(), scientificClosuresAdded=0,
                  reconciliationV283=dict(sources=sources, findings=findings, criteriaSupplemented=sorted(visited)))
    output.mkdir()
    for filename, raw in (("conoscenza-v283.json", knowledge), ("rendiconto-v283.json", encode(ledger))):
        with (output / filename).open("xb") as writer:
            writer.write(raw)
        print(filename, sha256(raw).hexdigest())


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
