"""Reconcile diffuse morphology and donor-mask contamination to the BKL-046 ledger."""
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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V308"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V308"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    attribution, shape, unanimity = (documents[k] for k in ("attribution", "shape", "unanimity"))
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (attribution, shape, unanimity))
            and attribution["appliesFluxThresholdOnly"] and attribution["fluxErrorThreshold"] == .05
            and shape["donorFieldsExactReplay"] and shape["measuredFluxAttributionReplayed"]
            and not shape["notEvaluatedMissingPinnedInputs"]
            and unanimity["originalShapeReplayed"]
            and unanimity["heldNightDoesNotAffectUnanimousMask"]
            and unanimity["unanimitySubsetVerified"], "DIFFUSE_SCOPE")
    expected = {"Cygnus": (48, 0, (30, 28), (24, 23)),
                "M20": (32, 16, (0, 0), (0, 0)),
                "Orion": (32, 16, (18, 24), (20, 24))}
    require(all(set(report["fields"]) == set(expected)
                for report in (attribution, shape, unanimity)), "FIELD_ROSTER")

    def index(rows):
        result = {(r["profile"], r["amplitude"], r["night"]): r for r in rows}
        require(len(result) == len(rows), "DUPLICATE_ROW")
        return result

    def p90(values):
        values = sorted(values)
        i, r = divmod(9 * (len(values)-1), 10)
        return values[i] if r == 0 else values[i] + r/10 * (values[i+1]-values[i])

    summary = {}
    for field, (n, excluded, shape_counts, donor_counts) in expected.items():
        a, b, d = (r["fields"][field] for r in (attribution, shape, unanimity))
        f_rows, s_rows, d_rows = (index(r["rows"]) for r in (a, b, d))
        require(set(f_rows) == set(s_rows) == set(d_rows) and len(f_rows) == n
                and a["rejected"] == b["rejected"] == d["priorRejected"]
                and sum(a["rejected"].values()) == excluded and d["paired"] == n
                and d["missingPair"] == 0, "REPLICA_SUPPORT:" + field)
        old_apparent, old_signal, old_with_offset, unanimous_with_offset = 0, 0, 0, 0
        offsets_before, offsets_after = [], []
        for key in f_rows:
            flux, profiles, masks = f_rows[key], s_rows[key]["modes"], d_rows[key]["modes"]
            require(all(abs(flux[mode] - profiles[mode]["flux"]) < 1e-10
                        for mode in ("fixedOriginalMask", "apparentAdaptive", "signalOnlyAdaptive")),
                    "ATTRIBUTION_MATCH")
            reference = profiles["signalOnlyAdaptive"]
            two, three = masks["twoOfThree"], masks["threeOfThree"]
            require(two["state"] == three["state"] == "MEASURED"
                    and abs(two["offset"] - flux["donorMaskOffset"]) < 1e-10
                    and abs(two["l2"] - reference["l2"]) < 1e-10
                    and abs(two["flux"] - reference["flux"]) < 1e-10, "ORIGINAL_MASK_MATCH")
            for rule in (two, three):
                passes = abs(rule["flux"] - 1) <= .05 and rule["l2"] <= .05
                require(rule["jointPass"] == passes
                        and rule["jointAndOffsetPass"] == (passes and abs(rule["offset"]) <= .05),
                        "RECALCULATE_DECISION")
            require(two["jointPass"] == reference["jointPass"] == three["jointPass"], "RULE_CHANGE")
            old_apparent += profiles["apparentAdaptive"]["jointPass"]
            old_signal += reference["jointPass"]
            old_with_offset += two["jointAndOffsetPass"]
            unanimous_with_offset += three["jointAndOffsetPass"]
            offsets_before.append(abs(two["offset"]))
            offsets_after.append(abs(three["offset"]))
        require((old_apparent, old_signal) == shape_counts and
                (old_with_offset, unanimous_with_offset) == donor_counts, "FIELD_COUNTS")
        require(abs(p90(offsets_before) - d["counts"]["twoOfThree"]["absoluteOffsetP90"]) < 1e-12
                and abs(p90(offsets_after) - d["counts"]["threeOfThree"]["absoluteOffsetP90"]) < 1e-12,
                "FIELD_QUANTILE")
        summary[field] = dict(evaluated=n, apertureExcluded=excluded,
                              apparentAndSignalJoint=shape_counts, jointWithOffsetByRule=donor_counts,
                              offsetP90ByRule=[p90(offsets_before), p90(offsets_after)],
                              offsetPairDifferences=d["offsetComparedToTwoOfThree"])
    dependencies = parent["dependencies"]
    limits = [
        "The 112 outcomes are injections and repeated comparisons within the three frozen ZTF fields.",
        "The 32 aperture exclusions remain excluded from both the flux and morphology endpoints.",
        "The morphology comparison is restricted to the sampled aperture.",
        "A lower offset P90 does not imply a lower offset for individual cases or a universal donor rule.",
        "Native PixInsight evidence and additional morphological coverage remain open.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V309", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(diffuseDonorMask=summary, limits=limits)))
    links = {"DIFFUSE_BACKGROUND/1": ["attribution", "shape", "unanimity"],
             "DIFFUSE_BACKGROUND/3": ["attribution", "shape", "unanimity"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV309" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV309"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V309", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV309=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV309"]
    del reverse["reconciliationV309"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v309.json", knowledge),
                        ("rendiconto-v309.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))
