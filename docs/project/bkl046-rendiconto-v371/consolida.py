"""Consolidate v371 with exact source custody and explicit open acceptance criteria."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "cfc5d0d0a5a7ed9537e927c78a9c17ceee2afae6d201cfcef6f4199f9deb098f"
PARENT = ("bc8717f515825872f7f1a5eae2f5e8ebd63f43e500f0f9eda84ba968d5bfef63",
          "4390c7108b415cac1eaab663521beaef9bbf78b7e897dc48e00653568d054edb")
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
    require(len(pins)==41 and len(lineage)==7 and len(manifest["archives"])==7, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==7 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v370/")), "Archive verification")
    return manifest, pins, content


def science(content):
    docs = {}
    stems = ("vphas-mask-coverage", "vphas-complementary-pair", "vphas-complementary-pixels",
             "vphas-alternates-native-confidence", "vphas-alternates-science-masks",
             "joint-differential-sky", "robust-differential-sky")
    for stem in stems:
        path = "ztf-m20-"+stem+"-20261209/riscontro.json"
        raw = content[path]
        entry = json.loads(raw)
        require(entry["nativeExecutions"] == entry["scientificClosures"] == 0, path)
        docs[stem] = (entry,sha(raw))
    vphas,geo,pixels,alternates,masks,joint,robust = (docs[x][0] for x in stems)
    require(vphas["cells"] == 154 and vphas["rankableCells"] == 115 and vphas["rankableSectorCounts"] == [36,21,26,32]
            and not vphas["referenceSupportQualified"], "Original VPHAS support")
    selected = geo["selectedCandidate"]
    require(geo["geometryOnly"] and not geo["newConfidenceFilesVerified"] and len(geo["candidates"]) == 27
            and selected["addedCellsUpperBound"] == 13 and selected["unionCellsUpperBound"] == 128
            and pixels["addedRankableCells"] == 0 and pixels["alternateRankableCells"] == 8
            and pixels["unionRankableCells"] == 115 and not pixels["referenceSupportQualified"], "First complement rejection")
    require(alternates["geometryOnly"] and alternates["nativeImageConfidenceExtensionMatches"] == 96
            and [c["nativeSameChip"]["unionCells"] for c in alternates["candidatePairs"]] == [124,118],
            "Alternative CCD geometry")
    native_folder = "ztf-m20-vphas-alternates-native-confidence-20261209/"
    confidence = json.loads(content[native_folder+"confidenza.json"])
    require(confidence["confidenceOnlyCouldQualify"] and not confidence["sciencePixelsRead"]
            and len(confidence["candidateRows"]) == 9
            and all(row["confidenceSamples"] == row["sameChipSamples"] == 25
                    for row in confidence["candidateRows"]), "Confidence-only qualification")
    require((masks["primaryRankableCells"],masks["addedRankableCells"],masks["unionRankableCells"])
            == (115,9,124) and masks["unionRankableSectors"] == [39,27,26,32]
            and masks["referenceSupportQualified"] and masks["rankUsesOnlyVphasSamples"]
            and not masks["absoluteContinuumQualified"], "Science-pixel support")
    arms = [case for mask in masks["masks"] for case in mask["cases"]]
    passing = [case for case in arms if case["passesBothCriteria"]]
    central = [row["retainedFraction"] for case in arms if case["position"]=="center" for row in case["pairs"]]
    require(len(arms) == 72 and len(passing) == 16 and max(central)<.9
            and all(x["position"]=="offset" for x in passing), "Independent mask endpoint")
    require(joint["cells"]==robust["cells"]==154 and joint["zeroSumGaugeVerified"]
            and not joint["absoluteCalibrationQualified"] and robust["baselineJointReplayExact"]
            and robust["commonAndMeanInvariantsVerified"], "Differential model support")
    p90 = joint["p90HeldDn"]
    wins = [sum(a<b for row,ref in zip(p90["joint"],p90[k],strict=True) for a,b in zip(row,ref,strict=True))
            for k in ("uncorrected","standalone")]
    require(wins == [24,15] and max(joint["p90LoopClosureDn"]["jointPrediction"])<1e-10,
            "Joint held prediction")
    comparison = []
    for arm in robust["arms"]:
        tests = arm["singleVisitChecks"]
        comparison.append(dict(threshold=arm["huberThresholdTrainingScale"], worstP90Ratio=arm["maxRatioToJointOls"],
                               worstRetention=min(t["retention"] for t in tests),
                               worstLeakage=max(t["leakageMaximum"] for t in tests),
                               passingSingleVisit=sum(t["passesTransient"] for t in tests)))
    require([a["threshold"] for a in comparison] == [None,1.,1.5,2.]
            and [a["passingSingleVisit"] for a in comparison] == [4,6,4,4]
            and all(not a["passesBothCriteria"] and len(a["singleVisitChecks"])==8 for a in robust["arms"])
            and .898<comparison[1]["worstRetention"]<.9 and comparison[1]["worstLeakage"]<.05,
            "Robust held thresholds")
    return dict(reportPins={stem:digest for stem,(_,digest) in docs.items()},
                vphasSupport=dict(original=115,firstComplementAdded=0,secondComplementAdded=9,
                                  union=124,sectors=masks["unionRankableSectors"],ranksUseReferenceOnly=True),
                vphasEvaluation=dict(configurations=72,jointPasses=16,centrePassing=0,
                                     centreRetentionRange=[min(central),max(central)]),
                differential=dict(heldComparisons=24,jointWins=wins,sharedSignalPreserved=True,
                                  robust=comparison,jointThresholdQualified=False),
                instrumentGainQualified=False, absoluteCalibrationQualified=False,
                productionQualified=False, nativeExecutions=0, scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v370/conoscenza-v370.json"]
    r_raw = content["v370/rendiconto-v370.json"]
    require((sha(k_raw),sha(r_raw))==PARENT,"v370 file pins")
    k,r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V370" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V370"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"],"v370 state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "DIFFUSE_BACKGROUND/1": dict(evidence="vphasSupport, vphasEvaluation", note="Independent VPHAS+ coverage passed after matching confidence and native CCDs. Mask rankings did not preserve the central synthetic source. Repeat with frozen transfer and a distinct observed morphology."),
        "DIFFUSE_BACKGROUND/2": dict(evidence="differential", note="Joint sky differences constrain relative offsets, leave the absolute common component unspecified, and do not establish detector gain. Independent calibration and native detector controls remain required."),
        "DIFFUSE_BACKGROUND/3": dict(evidence="differential", note="Held-sector P90 improves with joint relative modeling. The robust variants reduce leakage but retain less than 90 percent for some central single-visit injections. Keep both acceptance criteria for independent replication."),
    }
    axes = []
    for row in r["axes"]:
        note = notes.get(row["id"])
        axes.append(dict(row,additionalEvidenceV371=dict(note,statusChanged=False)) if note else row)
    require(sum("additionalEvidenceV371" in row for row in axes)==len(notes),"Source-to-axis binding")
    evidence = dict(science=science(content), sourceManifestSha256=PIN,
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=7),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=7, axes=list(notes))
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V371",baseVersion=370,parentSha256=sha(k_raw),
                     incrementV371=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V371",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV371=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV371"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v371.json").write_bytes(data)
    (output/"rendiconto-v371.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))

