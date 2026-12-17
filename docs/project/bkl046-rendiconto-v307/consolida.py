"""Reconcile LMC reconstruction and the fifth-exposure crossover to the BKL-046 ledger."""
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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V306"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V306"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    mse, crossover = documents["mse"], documents["crossover"]
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (mse, crossover)) and mse["geometryReplayed"] and mse["stressReplayed"]
            and mse["syntheticSignalCovariance"] == "identity" and crossover["modelReplayed"]
            and crossover["originalThreeLevelsReproduced"]
            and crossover["onePerturbedExposurePerScenario"]
            and not mse["simultaneousUncertaintyMeasured"], "RECONSTRUCTION_SCOPE")
    metrics = ("component0", "averageComponents")
    levels = ("0.05", "0.2", "1.0")
    nominal = mse["nominal"]
    require([r["plane"] for r in nominal] == [1, 2], "NOMINAL_PLANES")
    for row, count in zip(nominal, (72, 73), strict=True):
        require(all(row[k]["better"] == row[k]["observations"] == count
                    and row[k]["tied"] == row[k]["worse"] == 0 for k in metrics), "NOMINAL_COUNTS")
    stress = mse["measuredResidualScenarios"]
    thresholds = crossover["results"]
    require(len(stress) == len(thresholds) == 8, "SCENARIO_COUNT")
    support = {"component0": [11367, 13979, 18078], "averageComponents": [12342, 15125, 18400]}
    for a, b in zip(stress, thresholds, strict=True):
        require(all(a[key] == b[key] for key in ("plane", "reference", "target")), "SCENARIO_IDENTITY")
        for metric in metrics:
            for level in levels:
                cases = a["scores"][level][metric]
                require(cases["observations"] == cases["better"] + cases["tied"] + cases["worse"]
                        == b["outcomes"][metric]["observations"]
                        and b["outcomes"][metric]["below"][level] == cases["better"], "SCENARIO_TOTALS")
    for metric in metrics:
        result = crossover["combined"][metric]
        require(result["observations"] == sum(r["outcomes"][metric]["observations"] for r in thresholds)
                == 18705 and [result["below"][level] for level in levels] == support[metric]
                == [sum(row["scores"][level][metric]["better"] for row in stress) for level in levels]
                and result["strictlyBetterAtZero"] == result["thresholdZero"]
                == sum(r["outcomes"][metric]["strictlyBetterAtZero"] for r in thresholds), "COMBINED")
    require(parent["additions"]["lmc"]["qualifyingJointPairs"] == 0, "JOINT_LIMIT")
    dependencies = parent["dependencies"]
    limits = [
        "Nominal expected variance is a reconstruction-model endpoint on the frozen 145 LMC nodes.",
        "Residual scenarios perturb one exposure and share stars and nodes. Their quantiles are descriptive.",
        "The crossover is normalized to an assumed synthetic signal covariance and is not an acquisition rule.",
        "The matched-scale native CFA comparison and the simultaneous-perturbation criterion remain open.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V307", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(lmcReconstruction=dict(nominal=nominal, relativeNoiseAmplitudes=levels,
            crossovers=crossover["combined"], scenarioGroups=len(stress), applicableJointPairs=0),
            limits=limits)))
    links = {"CFA_DITHER_DRIZZLE/2": ["mse", "crossover"],
             "CFA_DITHER_DRIZZLE/3": ["mse"],
             "CFA_DITHER_DRIZZLE/4": ["mse", "crossover"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV307" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV307"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V307", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV307=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV307"]
    del reverse["reconciliationV307"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v307.json", knowledge),
                        ("rendiconto-v307.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
