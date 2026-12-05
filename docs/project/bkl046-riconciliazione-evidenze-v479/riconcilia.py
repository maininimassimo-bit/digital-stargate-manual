from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile


HERE = Path(__file__).parent
STORE = HERE.parent
OPEN = "NOT_YET_SATISFIED"
AXES = {
    "FILTER_COLOR/2": {
        "evidence": ["v471", "v472", "v473", "v475"],
        "established": "Five response tracings bound observed sensitivity. None passes all 16 v473 folds against either DELVE reference.",
        "remainingProof": "Measure response bounds and use independent fields with matched band, detector and PSF calibration."
    },
    "FILTER_COLOR/4": {
        "evidence": ["v471", "v472", "v473", "v474", "v475"],
        "established": "NGC1365 archive test 12/12 for each tracing. NGC2207 prospective central 7/16 with weighted DELVE and 10/16 using disjoint best exposures. Repeated stars and shared calibration remain.",
        "remainingProof": "Resolve independent catalogue calibration, obtain independent fields and cohorts, and compare the fixed native response with those references."
    },
    "DIFFUSE_BACKGROUND/2": {
        "evidence": ["v476"],
        "established": "Separate-control injection on six archived exposures. On 24 eligible tiles total recovered within 5% in 23 while joint component recovery was 0. Oracle 24/24. Twelve support failures retained.",
        "remainingProof": "Test independently calibrated detector and illumination at multiple measured levels, then verify decomposition and signal recovery in a qualified native run."
    },
}
OWNER = {
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03": ["v471", "v472", "v473", "v474", "v475", "v476"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": ["v476", "v478"],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": ["v473", "v475", "v476"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_02": ["v471", "v472", "v473", "v474", "v475", "v476", "v478"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": ["v473", "v474", "v475", "v476", "v478"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04": ["v476", "v478"],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_09": ["v473", "v475", "v476"],
}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def hashed(path, pin):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == pin, f"Source pin differs: {path.name}")
    return raw


def archived(row):
    from io import BytesIO
    raw = hashed(STORE / row["file"], row["sha256"])
    with ZipFile(BytesIO(raw)) as archive:
        check(archive.namelist().count(row["member"]) == 1, "Ambiguous archive member")
        return json.loads(archive.read(row["member"]))


def validate_evidence(rows):
    check(rows["v471"]["centralImprovedAll"] == 3 and rows["v471"]["priorRmsComparisonsReproduced"] == 40,
          "v471 evidence differs")
    check(rows["v472"]["field"] == "NGC1365" and rows["v472"]["allMetricsImprovedPerVariant"] == 12,
          "v472 evidence differs")
    check(rows["v473"]["centralPassing"] == 7 and rows["v473"]["primaryMet"] is False
          and rows["v473"]["sensitivityPassing"] == [6, 6, 12, 13], "v473 evidence differs")
    check(rows["v474"]["bestExposureMatches"] == 0 and rows["v474"]["targetExposures"] == 24
          and rows["v474"]["weightedEpochMembershipKnown"] is False, "v474 evidence differs")
    check(rows["v475"]["singleExposurePassing"] == [10, 6, 7, 13, 14]
          and rows["v475"]["qualifiedObjectsBothEndpoints"] == 294, "v475 evidence differs")
    check(rows["v476"]["eligible"] == 24 and rows["v476"]["discardedInsufficientSupport"] == 12
          and rows["v476"]["totalCorrectionWithin5"] == {"joint": 23, "verticalSecondDifference": 23}
          and rows["v476"]["separateComponentsWithin5"] == {"joint": 0, "verticalSecondDifference": 0}
          and rows["v476"]["oracleBothComponentsWithin5"] == 24, "v476 evidence differs")
    check(rows["v478"]["elevatedInspectVerified"] is False and rows["v478"]["session0Verified"] is False,
          "v478 fixture scope differs")
    check(all(row["scientificClosures"] == 0 and row["pixInsightStarted"] is False for row in rows.values()),
          "Evidence has a changed scope")


def reconcile(plan):
    sources = {key: archived(row) for key, row in plan["sourceArchives"].items()}
    baseline, criteria, ledger = (sources[name] for name in ("domain", "criteria", "ledger"))
    contact = json.loads(hashed(HERE / "fonti-github.json", plan["evidenceReceiptSha256"]))
    evidence = contact["verifiedEvidence"]
    check(set(evidence) == {"v471", "v472", "v473", "v474", "v475", "v476", "v478"}, "Unexpected evidence IDs")
    rows = {tag: json.loads(hashed(STORE / row["local"], row["sha256"])) for tag, row in evidence.items()}
    validate_evidence(rows)

    domain = baseline["coverage"]
    check(domain == {"criteria": 14521, "ownerCriteriaOpen": 19, "requirements": 4920,
                     "scientificAxesOpen": 25, "scientificClosures": 0, "scientificFamiliesOpen": 7},
          "Inherited domain differs")
    families = deepcopy(baseline["families"])
    original_axes = {item["id"]: item for item in ledger["axes"]}
    registered_ids = [axis["id"] for value in families.values() for axis in value["axes"]]
    check(len(families) == 7 and len(registered_ids) == len(set(registered_ids)) == 25
          and set(registered_ids) == original_axes.keys() and set(AXES) <= original_axes.keys(), "Axis set changed")
    for value in families.values():
        for axis in value["axes"]:
            old = original_axes[axis["id"]]
            check(old["open"] is True and axis["title"] == old["title"]
                  and axis["closureCriterion"] == old["closureCriterion"], "Axis definition differs")
            axis.update(open=True, previousCards=old["previousCards"],
                        inheritedNextAction=old["nextActionInherited"])
            if axis["id"] in AXES:
                axis["addedEvidence"] = AXES[axis["id"]]

    owners = deepcopy(criteria["criteria"])
    owner_ids = [row["id"] for row in owners]
    old_status = {row["id"]: row["status"] for row in baseline["ownerCriteria"]}
    check(len(owner_ids) == len(set(owner_ids)) == 19 and set(owner_ids) == old_status.keys()
          and set(OWNER) <= old_status.keys(), "Owner criteria ID differs")
    for row in owners:
        check(row["status"] == old_status[row["id"]] == OPEN, "Owner criterion promoted")
        if row["id"] in OWNER:
            row["scopedAdditionalEvidence"] = OWNER[row["id"]]

    inspect = json.loads(hashed(
        STORE / "BKL046-MARS-ripresa-portatile-v478/ispezione-annullata.json", plan["inspectionReceiptSha256"]))
    check(inspect["host"] == "DSG-SHARED" and inspect["elevatedReceiptPresent"] is False
          and inspect["result"] == "WINDOWS_ELEVATION_CANCELED_BEFORE_PROCESS_START"
          and inspect["service"] == {"State": "Stopped", "ExitCode": 1077, "ProcessId": 0},
          "Inspection evidence differs")
    candidate = contact["candidateReleaseDestination"]
    check(candidate["identity"] == {"id": 1316252823, "private": True, "visibility": "private"}
          and candidate["atLeastOneRelease"] is False, "Candidate release scope changed")
    check(contact["reopening"]["state"] == "MERGED"
          and contact["reopening"]["mergeCommit"]["oid"] == "7e87a62e29b6abb2919d39f89ccf0c21a2bcf323",
          "Reopening differs")
    result = {"schema": plan["schema"], "inheritedCoverage": domain, "families": families, "ownerCriteria": owners,
              "reopening": contact["reopening"], "selectedEvidenceHead": contact["githubEvidenceHead"],
              "selectedEvidence": {tag: {"path": row["remote"], "sha256": row["sha256"]} for tag, row in evidence.items()},
              "nativePrerequisites": {"v478": "Offline reviewed. Windows elevation closed before Inspect.",
                                      "observedStoppedCode": 1077, "pixInsightAdmission": False},
              "delivery": {"candidatePrivate": True, "candidateReleaseObserved": False,
                           "fullDeliveryVerified": False, "finalKnowledgeAccepted": False},
              "axesWithAdditionalEvidence": len(AXES), "criteriaWithAdditionalEvidence": len(OWNER),
              "criteriaPromoted": 0, "scientificClosures": 0}
    return result


if __name__ == "__main__":
    raw = (HERE / "protocollo.json").read_bytes()
    report = reconcile(json.loads(raw))
    report["protocolSha256"] = sha256(raw).hexdigest()
    with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False, ensure_ascii=False)
        out.write("\n")
