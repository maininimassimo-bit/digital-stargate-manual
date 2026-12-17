"""Attach verified temporal color results to the BKL-046 residual ledger."""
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
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V296"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V296"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage
            and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    m51, fields, mse = (documents[key] for key in ("m51", "fields", "decomposition"))
    for report in (m51, fields, mse):
        require(report["nativeExecutions"] == report["scientificClosures"] == 0, "SCOPE")
    require(m51["stars"] == 58 and m51["unorderedContrasts"] == 1653
            and m51["constantReferenceAndCommonShiftInvarianceVerified"]
            and not m51["independentContrastsAssumed"]
            and set(m51["results"]) == {"1-2", "1-3", "2-3"}, "M51_BASELINE")
    m51_gaps = {}
    for pair, row in m51["results"].items():
        gap = row["bilinearMinusDirectMag"]
        require(len(gap) == 2 and max(gap) < 0
                and row["singleStarDeletion"]["bilinearLowerCounts"] == [58, 58]
                and len(row["quadrantDeletion"]) == 4
                and all(max(region["gap"]) < 0 for region in row["quadrantDeletion"].values()),
                "M51_PAIRED_TESTS")
        m51_gaps[pair] = gap
    require(fields["exactAbsoluteErrorReplay"] and fields["staticReferenceInvarianceVerified"]
            and not fields["singleImageReplication"] and fields["interlacedHalfComparisonsPerField"] == 1
            and mse["exactExternalAndTemporalReplays"] and mse["perStarSquaredErrorIdentityVerified"]
            and mse["halfDifferenceReferenceInvariant"], "TRANSFER_SCOPE")
    compare = {}
    squares = {}
    for field, count, preferred in (("IC1805", 8, "debayer"), ("M8M20", 16, "CFA")):
        row = fields["fields"][field]
        squared = mse["fields"][field]
        require(count == row["measuredBothCalibrations"] == squared["heldOut"], "COHORT_SCOPE")
        compare[field] = dict(heldOut=count, lowerTemporalP90=preferred, calibrationGapsMag={})
        squares[field] = {}
        for calibration in "AB":
            temporal = row["calibrations"][calibration]
            gap = temporal["debayerMinusDirectMag"]
            require(len(gap) == 2 and ((max(gap) < 0) if preferred == "debayer" else (min(gap) > 0)),
                    "P90_DIRECTION")
            deletions = temporal["singleStarDeletion"]["bilinearLowerCounts"]
            require(deletions == ([7,7] if preferred == "debayer" else [0,0]), "OMISSION_DIRECTION")
            compare[field]["calibrationGapsMag"][calibration] = gap
            profiles = squared["calibrations"][calibration]
            require(len(profiles) == 2, "SPECTRAL_PROFILE_SCOPE")
            squares[field][calibration] = {}
            time_terms = []
            for name, profile in profiles.items():
                reference = {}
                require(set(profile) == {"sharedCfaOffset", "routeSpecificOffsets"}, "ZERO_SCOPE")
                for zero, outcome in profile.items():
                    difference = outcome["debayerMinusDirectSquareMag"]
                    time = difference["halfDrift"] + difference["halfCentered"]
                    require(abs(sum(difference[k] for k in ("sharedZero", "sharedCentered", "halfDrift", "halfCentered"))
                                - difference["total"]) < 1e-16, "MSE_IDENTITY")
                    time_terms.append(time)
                    reference[zero] = difference["total"]
                squares[field][calibration][name] = reference
                if field == "IC1805":
                    require(reference["sharedCfaOffset"] < 0 < reference["routeSpecificOffsets"], "IC1805_ZERO_EFFECT")
                else:
                    require(all(gap < 0 for gap in reference.values()) == name.startswith("siril"), "M8_REFERENCE_EFFECT")
                    require(all(gap > 0 for gap in reference.values()) == name.startswith("pixSony"), "M8_SIGN")
            require(max(time_terms) - min(time_terms) < 1e-16, "REFERENCE_FREE_TIME_TERM")
    revisions = {
        "CFA_DITHER_DRIZZLE/4": dict(references=["m51","fields","decomposition"], statusChanged=False,
            nextCheck="Run the qualified native paired methods at matched angular scale on frozen independent acquisitions. Preserve both repetition and external residual endpoints for the same stars and aperture."),
        "FILTER_COLOR/2": dict(references=["decomposition"], statusChanged=False,
            nextCheck="Keep Sony, Siril and Canon curves as separate response assumptions until an effective response with uncertainty is measured for each actual optical train."),
        "FILTER_COLOR/4": dict(references=["m51","fields","decomposition"], statusChanged=False,
            nextCheck="Use fixed fit and holdout populations in an independent acquisition with comparable timing. Retain both zero rules, P90, squared-error terms and failures without selecting the favorable endpoint."),
    }
    for key, evidence in revisions.items():
        require("additionalEvidenceV297" not in axes[key], "IMMUTABLE_LINK")
        axes[key]["additionalEvidenceV297"] = evidence
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V297", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0,
        additions=dict(referenceFreeSingleSeriesM51=dict(pairGapsMag=m51_gaps, stars=58),
            externalFieldsInterlaced=compare, totalMseGapSquareMag=squares,
            interpretation=dict(independentAcquisitionsCompared=True, matchedTemporalDesignAcrossFields=False,
                absoluteOpticalResponseMeasured=False, sharedErrorAttributionEstablished=False,
                nextNativeRequirementsInherited=True))))
    changes = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V297", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV297=dict(sources=sources, criteriaSupplemented=sorted(revisions)))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        row.pop("additionalEvidenceV297", None)
    del reverse["reconciliationV297"]
    for key in changes:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, data in (("conoscenza-v297.json", knowledge), ("rendiconto-v297.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(data)
        print(name, digest(data))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))