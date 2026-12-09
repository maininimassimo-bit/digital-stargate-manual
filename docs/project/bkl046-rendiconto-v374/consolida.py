"""Consolidate v374 with exact source custody and explicit open acceptance criteria."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN = "cfe6ec82ce9f76809ebda36b99a3987546647590f6769482bb795c5f976132f1"
PARENT = ("440d8127b17e0ff71df4838f30a722fc09bda611bbaa37153560c7b918e2fe33",
          "c63d134d98868e6a59de97ae370b823192bb18bd0d5c17f8686a756ebc584195")
COVERAGE = dict(criteria=14521, ownerCriteriaOpen=19, requirements=4920,
                scientificAxesOpen=25, scientificClosures=0, scientificFamiliesOpen=7)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(value):
    return sha256(value).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode()


def load(root):
    raw = (root/"fonti.json").read_bytes()
    require(sha(raw)==PIN, "Source manifest changed")
    manifest = json.loads(raw)
    pins = {}
    content = {}
    for entry in manifest["files"]:
        file = entry["file"]
        raw = (root/"fonti"/file).read_bytes()
        blob = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
        require(file not in pins and (len(raw),sha(raw),blob)==(entry["bytes"],entry["sha256"],entry["gitBlob"]), file)
        pins[file] = entry
        content[file] = raw
    lineage = manifest["lineage"]
    require(len(pins)==35 and len(lineage)==7 and len(manifest["archives"])==7, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==7 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v373/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v373/")), "Parent archive verification")
    return manifest, pins, content





def source_report(content, stem, file="riscontro.json"):
    path = "ztf-" + stem + "-20261209/" + file
    raw = content[path]
    record = json.loads(raw)
    require(record["nativeExecutions"] == record["scientificClosures"] == 0, path)
    return record, sha(raw)


def observed_background(record):
    ranks = record["realContrastRanks"]
    require(record["referenceCells"] == 124 and record["fixedReferenceRanks"]
            and record["correctedJointP90Reproduced"] and not record["absoluteFluxValidated"]
            and [r["rank"] for r in ranks] == ["haContinuumResidual", "broadR"], "Reference support")
    result = []
    for rank, count, improved in zip(ranks, (27, 22), (16, 12), strict=True):
        arms = rank["arms"]
        require(rank["pairs"] == len(rank["outcomes"]) == count and rank["supportQualified"]
                and arms["constant"] == arms["raw"] and arms["affine"]["temporalMadImproved"] == improved
                and arms["affine"]["temporalMadWorsened"] == count - improved, rank["rank"])
        result.append(dict(rank=rank["rank"], pairs=count, rawTemporalMadDn=arms["raw"]["medianTemporalMadDn"],
                           affineTemporalMadDn=arms["affine"]["medianTemporalMadDn"],
                           improved=improved, worsened=count-improved))
    return dict(referenceCells=124, measuredContrasts=result, absoluteFluxValidated=False)


def crowded_m20(faint, both, zero):
    require(faint["commonStamps"] == both["commonStamps"] == zero["targets"] == 287
            and faint["pairCount"] == 29 and both["priorPixelFitsReproduced"] and both["priorCatalogEstimatesReproduced"]
            and not both["nonpositiveModels"] and zero["priorReplayExact"], "Common fits")
    require(len(zero["controlCohorts"]) == 50 and all(27 <= x["controls"] <= 30 for x in zero["controlCohorts"]),
            "Calibration support")
    arms = {}
    for label, contrast_improved in (("global", 12), ("local", 14)):
        by_stratum = []
        for a,b,c in zip(faint["strata"], both["strata"], zero["strata"], strict=True):
            require(a["separationArcsec"] == b["separationArcsec"] == c["separationArcsec"]
                    and a["pairs"] == b["pairs"] == c["pairs"], "Overlap stratum")
            full, recalibrated = b["arms"][label], c["arms"][label]
            require(full["total"]["medianDeltaMag"] == recalibrated["commonZeroTotal"]["medianDeltaMag"]
                    and a["arms"][label]["catalog"]["medianDeltaMag"] == recalibrated["commonZeroFaint"]["medianDeltaMag"],
                    "Scalar comparison baseline")
            by_stratum.append(dict(separationArcsec=c["separationArcsec"], pairs=c["pairs"],
                                   contrastImproved=full["contrast"]["improved"],
                                   commonTotalImproved=full["total"]["improved"],
                                   recalibratedTotalImproved=recalibrated["recalibratedTotal"]["improved"],
                                   commonTotalDeltaMag=full["total"]["medianDeltaMag"],
                                   recalibratedTotalDeltaMag=recalibrated["recalibratedTotal"]["medianDeltaMag"]))
        require(sum(x["contrastImproved"] for x in by_stratum) == contrast_improved
                and sum(x["commonTotalImproved"] for x in by_stratum) == 6
                and sum(x["recalibratedTotalImproved"] for x in by_stratum) == 12, "Crowded improvement counts")
        arms[label] = by_stratum
    return dict(observedStamps=287, pairs=29, arms=arms, absoluteFluxValidated=False)


def independent_orion(isolated, narrow, wide, expanded, acquisition):
    require(isolated["exactOrionNominalReplay"] and isolated["baselineCommonStars"] == isolated["commonWidthsStars"] == 79
            and len(isolated["folds"]) == 4 and not isolated["crowdedFieldTransferQualified"], "Independent isolated sample")
    arms = []
    for index, width in enumerate((.9, 1, 1.1)):
        observations = []
        repeated = []
        for fold in isolated["folds"]:
            require(not set(fold["trainingIds"]) & set(fold["heldIds"])
                    and len(fold["trainingIds"]) + len(fold["heldIds"]) == 79, "Held IDs overlap")
            arm, baseline = fold["models"][index], fold["models"][1]
            require(arm["width"] == width and baseline["width"] == 1, "Width roster")
            observations.extend((r, n) for r, n in zip(arm["visits"], baseline["visits"], strict=True))
            repeated.extend((r, n) for r, n in zip(arm["repeats"], baseline["repeats"], strict=True))
        arms.append(dict(width=width, catalogCommonMag=median(r["common"]["median"] for r,_ in observations),
                         catalogCalibratedMag=median(r["calibrated"]["median"] for r,_ in observations),
                         calibratedCatalogWins=sum(r["calibrated"]["median"] < n["calibrated"]["median"] for r,n in observations),
                         calibratedRepeatWins=sum(r["calibrated"]["median"] < n["calibrated"]["median"] for r,n in repeated)))
    require([a["calibratedCatalogWins"] for a in arms] == [1, 0, 14]
            and [a["calibratedRepeatWins"] for a in arms] == [0, 0, 7], "Isolated comparison metrics")
    require([r["completePairs"] for r in (narrow, wide, expanded)] == [0, 3, 10]
            and [r["candidatePairs"] for r in (narrow, wide, expanded)] == [2, 4, 13]
            and all(not x["fullTransferSupport"] and x["calibrationControlsDisjoint"]
                    for x in (narrow, wide, expanded)), "Crowded support")
    require([r["completePairs"] for r in expanded["bySeparation"]] == [1, 4, 5]
            and expanded["originalCompletePairsRecovered"] == 3 and expanded["exactOverlapRows"] == 2000
            and acquisition["rows"] == expanded["expandedCatalogRows"] == 6509
            and acquisition["catalogSha256"] == expanded["catalogSha256"], "Expanded catalog evidence")
    return dict(isolatedStars=79, isolatedArms=arms, crowdedPairsBeforeExpansion=3, crowdedPairsAfterExpansion=10,
                bySeparation=expanded["bySeparation"], publicCatalogSha256=acquisition["catalogSha256"],
                fullCrowdedTransferQualified=False)


def science(content):
    labels = (
        "m20-real-vphas-region-contrasts", "m20-donor-psf-ps1-paired-endpoints",
        "m20-donor-psf-contrast-total", "m20-donor-psf-differential-zero",
        "orion-psf-differential-zero-transfer", "orion-crowded-psf-coverage",
        "orion-expanded-ps1-crowded-psf",
    )
    pairs = [source_report(content, label) for label in labels]
    records, hashes = zip(*pairs, strict=True)
    broad, broad_sha = source_report(content, labels[-2], "riscontro-ampio.json")
    acq = json.loads(content["ztf-orion-expanded-ps1-crowded-psf-20261209/acquisizione.json"])
    return dict(reportPins=dict(zip(labels, hashes, strict=True), wideCrowdedReportSha256=broad_sha),
                observedBackground=observed_background(records[0]),
                crowdedPhotometry=crowded_m20(*records[1:4]),
                independentField=independent_orion(*records[4:6], broad, records[6], acq),
                nativeExecutions=0, scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v373/conoscenza-v373.json"]
    r_raw = content["v373/rendiconto-v373.json"]
    require((sha(k_raw), sha(r_raw)) == PARENT, "Parent file pins")
    k, r = json.loads(k_raw), json.loads(r_raw)
    require(k["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V373" and r["schema"] == "BKL046_RESIDUAL_LEDGER_V373"
            and r["knowledgeSha256"] == sha(k_raw) and r["coverage"] == COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"]) == 25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"]) == 19 and all(x["status"] == "NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")

    notes = {
        "DIFFUSE_BACKGROUND/3": "External VPHAS-selected M20 contrasts have mixed cross-visit temporal dispersion after the sky fit; this does not establish real absolute diffuse flux.",
        "PSF_PIXEL/1": "Width-specific isolated-star zero offsets reduce the PS1 discrepancy on held Orion isolated stars, using distinct train and validation stars. This does not resolve physical profile or absolute flux suitability.",
        "PSF_PIXEL/4": "Differential zero removes much of a crowded M20 total-magnitude bias from width changes. The independent Orion catalog yields ten complete crowded pairs and only one in the tightest stratum, below preregistered support.",
    }
    axes = [dict(row, additionalEvidenceV374=dict(note=notes[row["id"]], statusChanged=False))
            if row["id"] in notes else row for row in r["axes"]]
    require(sum("additionalEvidenceV374" in row for row in axes) == len(notes), "Source-to-axis binding")
    evidence = dict(science=science(content), sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"], head=manifest["head"], commits=7),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=7, nativeExecutions=0)
    knowledge = dict(k, schema="BKL046_KNOWLEDGE_INCREMENT_V374", baseVersion=373,
                     parentSha256=sha(k_raw), incrementV374=evidence)
    data = encode(knowledge)
    ledger = dict(r, schema="BKL046_RESIDUAL_LEDGER_V374", knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw), axes=axes, reconciliationV374=evidence)
    for key in r.keys()-{"schema", "knowledgeSha256", "previousLedgerSha256", "axes"}:
        require(ledger[key] == r[key], key)
    for old, new in zip(r["axes"], axes, strict=True):
        require({key: value for key, value in new.items() if key != "additionalEvidenceV374"} == old, old["id"])
    for key in k.keys()-{"schema", "baseVersion", "parentSha256"}:
        require(knowledge[key] == k[key], key)
    output.mkdir()
    (output / "conoscenza-v374.json").write_bytes(data)
    (output / "rendiconto-v374.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
