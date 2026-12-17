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
    require(parent["schema"] == "BKL046_KNOWLEDGE_ADDENDUM_V303"
            and ledger["schema"] == "BKL046_RESIDUAL_LEDGER_V303"
            and ledger["knowledgeSha256"] == sources["knowledge"][2]
            and ledger["coverage"] == coverage and len(axes) == len(ledger["axes"]) == 25
            and len({key.split("/")[0] for key in axes}) == 7
            and all(row["open"] for row in axes.values())
            and len(owners) == len(ledger["ownerCriteria"]) == 19
            and all(row["status"] == "NOT_YET_SATISFIED" for row in owners.values())
            and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"],
            "PARENT_SCOPE")
    cap, donor_wing, peaks, anchors, wcs, gaia, donor_gaia = (documents[k] for k in (
        "fluxCap", "donorWing", "peaks", "anchors", "wcs", "gaia", "gaiaDonor"))
    require(all(report["nativeExecutions"] == report["scientificClosures"] == 0
                for report in (cap, donor_wing, peaks, anchors, wcs, gaia, donor_gaia)), "OFFLINE_SCOPE")
    require(len(cap["rows"]["NGC104"]) == 4 and len(cap["rows"]["NGC288"]) == 52
            and donor_wing["capPct"] == 2 and peaks["precedingExactReplay"]
            and peaks["precedingReportSha256"] == sources["donorWing"][2], "WING_REPLAY")
    nw = donor_wing["summaries"]["NGC288"]
    require(nw["decisions"] == {"DONOR_SUPPORT_INSUFFICIENT": 56, "SELECTED": 108}
            and nw["validated"] == {"MEASURED": 52, "NO_DECISION": 56, "REFERENCE_SUPPORT_INSUFFICIENT": 56}
            and nw["unvalidatedSelections"] == 56, "WING_DENOMINATOR")
    peak_comparison = {}
    for field in ("NGC104", "NGC288"):
        p = peaks["structuralDiagnostic"][field]
        require(p["statuses"] == {"MEASURED": len(cap["rows"][field])}, "PEAK_ROSTER")
        peak_comparison[field] = {m: data["levels"]["0.2"] for m, data in p["modes"].items()}
    require([peak_comparison["NGC288"][m]["anyUnmatchedCandidate"] for m in ("direct", "selected")]
            == [26, 14] and [peak_comparison["NGC104"][m]["anyUnmatchedCandidate"]
                             for m in ("direct", "selected")] == [0, 2], "PEAK_COUNTS")
    old_fit = {(row["root"], row["chip"]): row for row in anchors["shortFits"]}
    new_fit = {(row["root"], row["chip"]): row for row in wcs["shortFits"]}
    require(len(old_fit) == len(new_fit) == 4 and set(old_fit) == set(new_fit)
            and all(row["alternatives"]["unchangedWcs"]["status"] == "INSUFFICIENT_TRAINING"
                    for row in old_fit.values()), "OLD_ASTROMETRY")
    require(all(row["alternatives"]["unchangedWcs"]["status"] == "PASS"
                and row["alternatives"]["unchangedWcs"]["p90Px"] <= .75
                for row in new_fit.values()) and gaia["shortEvidenceSha256"] == sources["wcs"][2]
            and donor_gaia["shortEvidenceSha256"] == sources["wcs"][2], "NEW_ASTROMETRY")
    require(all(r["parentCaseStatuses"] == {"EVALUATED": 41, "PREVIOUS_SUPPORT_SCREEN_FAILED": 23}
                for r in (gaia, donor_gaia))
            and gaia["trialStatuses"] == {"COMMON_APERTURE_SUPPORT_INSUFFICIENT": 124, "MEASURED": 40}
            and donor_gaia["trialStatuses"] == {"MEASURED": 44, "NO_DECISION": 64,
                                              "REFERENCE_SUPPORT_INSUFFICIENT": 56}
            and donor_gaia["decisionCount"] == 100 and donor_gaia["unvalidatedChoices"] == 56,
            "GAIA_DENOMINATOR")
    require([gaia["summary"][m]["withinFivePct"] for m in ("direct", "gaia", "wing")] == [36, 25, 24]
            and [donor_gaia["summary"][m]["withinFivePct"] for m in ("direct", "fixedThree", "selected")]
            == [40, 29, 38], "GAIA_FLUX_COUNTS")
    dependencies = parent["dependencies"]
    limits = [
        "The archival WCS and recalibrated pixels were qualified on the four specific short-exposure chips.",
        "Independent Gaia alignment and donor-only selection preserve exclusions and do not validate missing reference data.",
        "Flux, boundary gradient and local-peak diagnostics can rank the same method differently.",
        "These stellar ACS cases do not establish applicability to extended sources or native PixInsight products.",
    ]
    knowledge = encode(dict(
        schema="BKL046_KNOWLEDGE_ADDENDUM_V304", baseVersion=parent["baseVersion"],
        parentSha256=sources["knowledge"][2], delivery=parent["delivery"],
        finalKnowledgeAccepted=False, scientificClosures=0, dependencies=dependencies,
        additions=dict(
            shortWcs=dict(qualifiedChips=4, chips=[dict(root=k[0], chip=k[1],
                medianCoordinateDifferencePx=r["wcsMedianDifferencePx"],
                heldOutP90Px=r["alternatives"]["unchangedWcs"]["p90Px"]) for k,r in sorted(new_fit.items())]),
            recomposition=dict(globalAdmission=gaia["parentCaseStatuses"], commonSupport=gaia["trialStatuses"],
                 gaiaSameSupport=gaia["summary"], donorOnlyEndpoint=donor_gaia["summary"],
                 donorOnlySupport=donor_gaia["trialStatuses"], unvalidatedSelections=56,
                 wingSelectedEndpoints=nw["result"], peaksAtTwentyPercent=peak_comparison),
            limits=limits)))
    links = {"SATURATION_BLEND/1": ["anchors", "wcs", "gaia", "gaiaDonor"],
             "SATURATION_BLEND/4": ["fluxCap", "donorWing", "peaks", "wcs", "gaia", "gaiaDonor"]}
    for key, references in links.items():
        axis = axes[key]
        require("additionalEvidenceV304" not in axis, "IMMUTABLE_LINK")
        axis["additionalEvidenceV304"] = dict(references=references, statusChanged=False)
    keys = ("schema", "previousLedgerSha256", "knowledgeSha256", "scientificClosuresAdded")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V304", previousLedgerSha256=sources["ledger"][2],
                  knowledgeSha256=digest(knowledge), scientificClosuresAdded=0,
                  reconciliationV304=dict(sources=sources, criteriaSupplemented=sorted(links),
                                          dependencies=dependencies))
    reverse = deepcopy(ledger)
    for row in reverse["axes"]:
        if row["id"] in links:
            del row["additionalEvidenceV304"]
    del reverse["reconciliationV304"]
    for key in keys:
        reverse[key] = previous[key]
    require(reverse == previous, "UNSCOPED_CHANGE")
    destination.mkdir()
    for name, value in (("conoscenza-v304.json", knowledge),
                        ("rendiconto-v304.json", encode(ledger))):
        with (destination / name).open("xb") as stream:
            stream.write(value)
        print(name, digest(value))


if __name__ == "__main__":
    consolidate(Path(sys.argv[1]), Path(sys.argv[2]))