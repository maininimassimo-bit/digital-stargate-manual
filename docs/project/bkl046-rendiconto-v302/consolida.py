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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V301"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V301"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    blanks, shot, inversion, mismatch, stars, ps1 = (documents[k] for k in
                                                     ("blanks", "shot", "inversion", "mismatch", "stars", "ps1"))
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (blanks, shot, inversion, mismatch, stars, ps1)), "SCOPE")
    require(blanks["uniqueNights"] == 14 and len(blanks["routes"]) == 8
            and all(len(result["summary"]) == 2 for fields in blanks["routes"].values()
                    for result in fields.values()), "BLANK_SCOPE")
    require(all(report["positions"] == 581 and report["drawsPerPosition"] == 16
                and report["baselineReplayed"] for report in (shot, inversion, mismatch))
            and inversion["priorInjectionsSha256"] == mismatch["priorInjectionsSha256"] == sources["shot"][2]
            and set(shot["results"]) == set(inversion["intervals"]) == set(mismatch["results"])
            and len(shot["results"]) == 48, "INJECTION_SCOPE")
    max_delta = 0.
    bright_bias = []
    for key, counts in shot["results"].items():
        estimated = inversion["intervals"][key]
        alternative = mismatch["results"][key]
        total = counts["draws"]
        require(total == estimated["draws"] == alternative["draws"]
                and counts["coveredSource"] == estimated["coveredInverted"]
                and estimated["coveredPlugIn"] == alternative["coveredMatched"], "COVERAGE_REPLAY")
        max_delta = max(max_delta, abs(estimated["coveredPlugIn"] - estimated["coveredInverted"]) / total)
        if key.endswith("/16.0"):
            require(alternative["coveredGaussian"] == 0, "PSF_BRIGHT_LOSS")
            bright_bias.append(alternative["medianFractionalResponseBias"])
    require(max_delta < .0011 and len(bright_bias) == 16, "COVERAGE_SHIFT")
    s0, s1 = stars["pairs"]
    id_sets = [{row["id"] for row in pair["measurements"]} for pair in (s0, s1)]
    require([len(ids) for ids in id_sets] == [80, 79] and len(set.intersection(*id_sets)) == ps1["sharedStars"] == 79
            and stars["allowedSourceMaskBits"] == [1, 11] and ps1["pins"]["stars"] == sources["stars"][2],
            "REAL_STAR_SCOPE")
    first = []
    for cases in ps1["partitions"].values():
        for fold in cases.values():
            train, held = set(fold["trainingIds"]), set(fold["heldIds"])
            require(train.isdisjoint(held) and train | held == set.intersection(*id_sets),
                    "STAR_SPLIT_SCOPE")
            fit = fold["pairs"][0]["fits"]["gaussian"]
            first.append({key: value["medianAbsolute"] for key, value in fit["betweenVisits"].items()})
    require(len(first) == 4 and all(row["calibrated"] < row["raw"] for row in first),
            "EXPOSURE_SPECIFIC_CALIBRATION")
    dependencies = parent["dependencies"]
    limits = [
        "Orion shot-noise injection evidence uses two pairs, one detector configuration and synthetic flux.",
        "PSF mismatch simulation does not estimate error on real stars.",
        "PS1 tests report relative photometric-system agreement without a stellar color transform.",
        "PixInsight scientific execution and validation of final-domain applicability remain open.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V302", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(
            blankCoverage=dict(nights=14, routes=8),
            orionPointSource=dict(positions=581, draws=16, scenarios=48,
                 maxEstimatedVersusInvertedCoverageDifference=max_delta,
                 zeroBrightCoverageWithMismatchedProfile=True, brightBiasRange=[min(bright_bias), max(bright_bias)]),
            orionStars=dict(pairedRosters=[80, 79], commonRosters=79,
                           firstGaussianPairHeldoutCalibration=first),
            limits=limits)))
    links = {"NOISE_FLUX/1": ["shot", "inversion"],
             "NOISE_FLUX/3": ["blanks", "shot", "inversion"],
             "PSF_PIXEL/2": ["mismatch", "stars"],
             "PSF_PIXEL/3": ["mismatch", "stars", "ps1"],
             "FILTER_COLOR/4": ["ps1"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV302" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV302"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V302", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV302=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV302"]
    del reverse["reconciliationV302"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v302.json", knowledge),
                        ("rendiconto-v302.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))