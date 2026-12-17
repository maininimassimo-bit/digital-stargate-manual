import copy
import hashlib
import json
from pathlib import Path
from statistics import median
import sys


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw_sources = {}
    for pin in pins:
        raw = (root / "fonti" / pin["file"]).read_bytes()
        header = f"blob {len(raw)}\0".encode()
        need(len(raw) == pin["bytes"] and digest(raw) == pin["sha256"]
             and hashlib.sha1(header + raw).hexdigest() == pin["gitBlob"], pin["name"])
        raw_sources[pin["name"]] = raw
    need(len(raw_sources) == len(pins) == 9, "source count")
    source = {key: json.loads(raw) for key, raw in raw_sources.items()}
    ledger, old_knowledge = (source[key] for key in ("ledger", "knowledge"))
    need(ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V338", "parent ledger")
    need(ledger["knowledgeSha256"] == digest(raw_sources["knowledge"]), "parent knowledge")
    need(ledger["coverage"] == {
        "criteria": 14521, "ownerCriteriaOpen": 19, "requirements": 4920,
        "scientificAxesOpen": 25, "scientificClosures": 0, "scientificFamiliesOpen": 7,
    }, "coverage")
    need(len(ledger["axes"]) == 25 and len(ledger["ownerCriteria"]) == 19, "scope")

    physical = ("intensity", "nativeNoise", "overlap", "stellar", "model", "cross", "noiseAfter")
    for key in physical:
        need(source[key]["nativeExecutions"] == source[key]["scientificClosures"] == 0, key)
    intensity, native, stellar, model, cross, noise_after = (
        source[key] for key in ("intensity", "nativeNoise", "stellar", "model", "cross", "noiseAfter")
    )
    need(len(intensity["pairs"]) == 28 and all(not row["missingProducts"] for row in intensity["pairs"]),
         "frozen products")
    need(intensity["summaries"]["lunar"]["measured"] == intensity["summaries"]["lunar"]["positive"] == 21
         and intensity["summaries"]["control"]["measured"] == 7, "intensity coverage")
    need(native["summary"]["lunar"]["matched"] == 21 and native["summary"]["control"]["matched"] == 7,
         "native noise coverage")
    need(len(stellar["visits"]) == len(model["visits"]) == 56 and model["holdoutCount"] == 681, "PSF scope")
    need(all(row["normalizedStamp"] is not None for row in model["visits"].values()), "kernel scope")
    need(len(cross["pairs"]) == len(noise_after["pairs"]) == 28, "cross convolution scope")
    main_stellar = [v for v in stellar["visits"].values() if v.get("centralTemplateLocalPedestal")]
    need(len(main_stellar) == 24, "central empirical scope")
    differences = [
        median(s["annularFluxFraction"] for s in v["accepted"].values()) -
        v["centralTemplateLocalPedestal"]["annularFluxFraction"] for v in main_stellar
    ]
    need(all(d < 0 for d in differences), "central empirical comparison")
    observation_raw = (root / "osservazione.json").read_bytes()
    observation = json.loads(observation_raw)
    need(observation["host"].upper() == "DSG-SHARED" and observation["draftPullRequest"]["number"] == 627
         and observation["draftPullRequest"]["head"] == next(p["commit"] for p in pins if p["name"] == "noiseAfter"),
         "live scope")

    additions = {
        "ztfM20CompleteFrozenPlan": {
            "scienceAndMaskProducts": 112, "pairs": 28, "intensity": intensity["summaries"],
            "nativeScaleNoise": native["summary"],
            "observationalOverlap": {k: {"count": v["count"], "outcomes": v["outcomes"]}
                                     for k, v in source["overlap"]["matched"].items()},
            "localStellarPsf": {
                "acceptedVisits": len(stellar["visits"]),
                "selectedStars": len(stellar["selectedStars"]),
                "comparisonCentreTemplates": len(main_stellar),
                "medianAnnularFluxDifferenceToCentre": median(differences),
                "holdouts": model["holdoutCount"],
                "holdoutErrors": model["errors"],
            },
            "crossConvolutionIntensity": cross["summaries"],
            "crossConvolutionNoise": noise_after["summaries"],
            "remainingScientificLimits": [
                "Narrow observational overlap and unisolated causal effect.",
                "PSF support and wings outside five arcsec.",
                "Noise covariance introduced by smoothing.",
            ],
        },
        "productionAndDeliveryObservation": observation,
    }
    knowledge = copy.deepcopy(old_knowledge)
    knowledge.update({
        "schema": "BKL046_KNOWLEDGE_INCREMENT_V339", "baseVersion": 338,
        "parentSha256": digest(raw_sources["knowledge"]), "scientificClosures": 0,
        "finalKnowledgeAccepted": False, "incrementV339": additions,
        "sourcePinsV339": pins, "observationSha256V339": digest(observation_raw),
    })
    knowledge_raw = encode(knowledge)
    updated = copy.deepcopy(ledger)
    updated.update({
        "schema": "BKL046_RESIDUAL_LEDGER_V339",
        "knowledgeSha256": digest(knowledge_raw),
        "previousLedgerSha256": digest(raw_sources["ledger"]),
        "reconciliationV339": {
            "allScientificAxesPreserved": True, "allOwnerCriteriaPreserved": True,
            "evidence": additions, "sourcePins": pins, "observationSha256": digest(observation_raw),
        },
    })
    for key in ("axes", "ownerCriteria", "coverage", "executionMatrixSha256",
                "completeGithubTransferVerified", "finalKnowledgeAccepted", "scientificClosuresAdded"):
        need(updated[key] == ledger[key], key)
    output.mkdir()
    with (output / "conoscenza-v339.json").open("xb") as file:
        file.write(knowledge_raw)
    with (output / "rendiconto-v339.json").open("xb") as file:
        file.write(encode(updated))


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))