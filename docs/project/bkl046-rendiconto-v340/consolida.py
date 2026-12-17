import hashlib
import json
from pathlib import Path
import sys


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def main(root, dest):
    pins = json.loads((root / "fonti.json").read_bytes())
    raw_sources = {}
    for pin in pins:
        raw = (root / "fonti" / pin["file"]).read_bytes()
        git_blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        require((len(raw), sha(raw), git_blob) ==
                (pin["bytes"], pin["sha256"], pin["gitBlob"]), pin["name"])
        require(pin["name"] not in raw_sources, "duplicate source")
        raw_sources[pin["name"]] = raw
    source = {name: json.loads(raw) for name, raw in raw_sources.items()}
    require(set(source) == {"knowledge", "ledger", "envelope", "years", "held", "bracket", "flat"},
            "source scope")
    ledger, knowledge = source["ledger"], source["knowledge"]
    require(ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V339" and
            knowledge["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V339" and
            ledger["knowledgeSha256"] == sha(raw_sources["knowledge"]), "parent chain")
    require(ledger["coverage"] == dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
            scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7), "parent coverage")
    require(len(ledger["axes"]) == 25 and all(a["open"] for a in ledger["axes"]) and
            len(ledger["ownerCriteria"]) == 19, "parent criteria")
    require(not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "parent delivery state")

    for name in ("envelope", "years", "held", "bracket", "flat"):
        require(source[name]["nativeExecutions"] == source[name]["scientificClosures"] == 0, name)
    envelope = source["envelope"]["summary"]
    years = source["years"]
    require(set(years["sharedYears"]) == {"2024"}, "shared cohort")
    require(envelope["lunar"]["eligible"] == 13 and envelope["control"]["eligible"] == 4 and
            envelope["lunar"]["absoluteExceedanceCount"] == 4 and
            envelope["lunar"]["simulations"] == 512, "conditional noise roster")
    held, bracket = source["held"], source["bracket"]
    require(held["nCommon"] == 1786 and bracket["nCommon"] == 1582, "held overlap")
    models = source["flat"]["summary"]["all"]["models"]
    constant = models["constantPerParity"]["wholePairMedianAbsolute"]
    linear = models["linearPerParity"]["wholePairMedianAbsolute"]
    quadratic = models["linearQuadraticPerParity"]["wholePairMedianAbsolute"]
    require(len(constant) == len(linear) == len(quadratic) == source["flat"]["heldWholePairs"] == 7
            and source["flat"]["summary"]["all"]["heldRows"] == 252, "flat roster")
    improved = sum(new < old for new, old in zip(linear, constant))
    quadratic_improved = sum(new < old for new, old in zip(quadratic, linear))
    require((improved, quadratic_improved) == (7, 3), "flat out-of-fit gains")

    observation_raw = (root / "osservazione.json").read_bytes()
    observation = json.loads(observation_raw)
    pr = observation["pullRequest"]
    require(pr["number"] == 666 and pr["draft"] and pr["state"] == "open" and
            pr["head"] == "70e5dcf5c6a6b4cececdbc8d43c79ef02043f8e4" and pr["changedFiles"] == 181
            and len(pr["checks"]) == 6 and all(
                c["status"] == "completed" and c["conclusion"] == "success" for c in pr["checks"]),
            "live PR scope")
    require(observation["host"].upper() == "DSG-SHARED" and
            not observation["scm"]["nativeAdmissionRequested"], "observation scope")

    evidence = {
        "m20ConditionalNoise": {"envelope": envelope, "groupsByYear": years["groups"],
                               "sharedYears": years["sharedYears"], "causalAttributionEstablished": False},
        "m20HeldTemporalControls": {name: {key: source[name][key] for key in
            ("nCommon", "magnitudeZeroPointRange", "contrastsDn", "status")} for name in ("held", "bracket")},
        "asi2600mcFlatTransfer": {
            "summary": source["flat"]["summary"],
            "linearImprovedPairs": improved,
            "quadraticImprovedOverLinearPairs": quadratic_improved,
            "independentAcquisitionDoses": 1,
            "gainQualified": False,
        },
        "productionAndDeliveryObservation": observation,
    }
    knowledge.update(schema="BKL046_KNOWLEDGE_INCREMENT_V340", baseVersion=339,
                     parentSha256=sha(raw_sources["knowledge"]), scientificClosures=0,
                     finalKnowledgeAccepted=False, incrementV340=evidence,
                     sourcePinsV340=pins, observationSha256V340=sha(observation_raw))
    knowledge_raw = encode(knowledge)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V340",
                  knowledgeSha256=sha(knowledge_raw), previousLedgerSha256=sha(raw_sources["ledger"]),
                  reconciliationV340={
                      "axesReferenced": ["NOISE_FLUX/1", "NOISE_FLUX/2", "NOISE_FLUX/3"],
                      "allScientificAxesPreserved": True,
                      "allOwnerCriteriaPreserved": True,
                      "evidence": evidence,
                      "sourcePins": pins,
                      "observationSha256": sha(observation_raw),
                  })
    parent = json.loads(raw_sources["ledger"])
    for key in ("axes", "ownerCriteria", "coverage", "executionMatrixSha256",
                "completeGithubTransferVerified", "finalKnowledgeAccepted", "scientificClosuresAdded"):
        require(ledger[key] == parent[key], key)
    dest.mkdir()
    with (dest / "conoscenza-v340.json").open("xb") as file:
        file.write(knowledge_raw)
    with (dest / "rendiconto-v340.json").open("xb") as file:
        file.write(encode(ledger))


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
