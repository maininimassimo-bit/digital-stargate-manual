"""Consolidate v373 with exact source custody and explicit open acceptance criteria."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "8802f4ee33317f67c1bdbe29f9fafdf63d239144258da8ee70768034eb01afd8"
PARENT = ("7ece9955491386275a51d5594149474ca80eb2a6c15b348093c52bbaa9624dbb",
          "513ccbaf06fac80f8ae5b3aa203179b20856f5ed35f0551e005277430ae1c413")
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
    require(len(pins)==22 and len(lineage)==5 and len(manifest["archives"])==5, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==5 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v372/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v372/")), "Parent archive verification")
    return manifest, pins, content




def science(content):
    labels = (
        "orion-differential-amplitude-transfer", "orion-m20-matched-support",
        "cygnus-differential-amplitude-transfer", "uncorrected-background-reference",
        "constant-vs-affine-background",
    )
    reports = {}
    evidence = {}
    for label in labels:
        path = "ztf-" + label + "-20261209/riscontro.json"
        raw = content[path]
        record = json.loads(raw)
        require(record["nativeExecutions"] == record["scientificClosures"] == 0, path)
        reports[label] = record
        evidence[label] = sha(raw)

    orion, matched, cygnus, uncorrected, constant = (reports[label] for label in labels)
    transfers = {}
    for name, record, cells, expected in (
        ("Orion", orion, 1185, [[1, 2, 4, 8]] * 3),
        ("Cygnus", cygnus, 593, [[1, 2, 4, 8], [], []]),
    ):
        require(record["strictCells"] == cells and sum(record["strictSectorCounts"]) == cells
                and record["fitExecuted"] and record["supportQualified"] and record["commonSkyVerified"], name)
        require([arm["multiplier"] for arm in record["arms"]] == [None, 1, .75], name + " model roster")
        summary = []
        for arm in record["arms"]:
            observed = arm["maximumP90Ratio"]
            trials = arm["amplitudes"]
            require([row["peakDn"] for row in trials] == [1, 2, 4, 8], name + " amplitude roster")
            for row in trials:
                cases = row["tests"]
                require(len({(x["position"], x["visit"]) for x in cases}) == 8
                        and row["allThresholdsMet"] == (observed <= 1.1 and all(x["passes"] for x in cases))
                        and all(x["passes"] == (x["retention"] >= .9 and x["leakage"] <= .05) for x in cases)
                        and row["minimumRetention"] == min(x["retention"] for x in cases)
                        and row["maximumLeakage"] == max(x["leakage"] for x in cases), name + " synthetic predictions")
            summary.append(dict(multiplier=arm["multiplier"], worstP90Ratio=observed,
                                passingAmplitudes=[row["peakDn"] for row in trials if row["allThresholdsMet"]],
                                minimumRetention=min(row["minimumRetention"] for row in trials),
                                maximumLeakage=max(row["maximumLeakage"] for row in trials)))
        require([arm["passingAmplitudes"] for arm in summary] == expected, name + " acceptance")
        transfers[name] = dict(cells=cells, sectors=record["strictSectorCounts"], visits=record["visits"], arms=summary)
    require(cygnus["instrumentGroup"] == [768, 2, 4], "Detector transfer")
    transfers["Cygnus"]["instrumentGroup"] = cygnus["instrumentGroup"]

    require([c["cohort"] for c in matched["cohorts"]] ==
            ["footprint", "dispersed-1901", "dispersed-1902", "dispersed-1903"], "Matched set roster")
    compact, *dispersed = matched["cohorts"]
    require(all(row["cells"] == 154 and row["sectorCounts"] == [42, 31, 34, 47] for row in matched["cohorts"])
            and compact["apertureCells"] == [28, 15], "Matched geometry")
    compact_runs = [row for arm in compact["arms"] for row in arm["amplitudes"]]
    dispersed_runs = [row for cohort in dispersed for arm in cohort["arms"] for row in arm["amplitudes"]]
    require(len(compact_runs) == 6 and all(row["minimumRetention"] < .9 and not row["allThresholdsMet"]
                                         for row in compact_runs)
            and len(dispersed_runs) == 18 and all(row["minimumRetention"] >= .92 and row["maximumLeakage"] < .05
                                                 for row in dispersed_runs)
            and sum(row["allThresholdsMet"] for row in dispersed_runs) == 12, "Spatial support outcome")
    geometry = dict(cells=154, sectors=compact["sectorCounts"], apertureCells=compact["apertureCells"],
                    relativeFootprintRmsPx=compact["relativeFootprintRmsPx"],
                    relativeFootprintMaxPx=compact["relativeFootprintMaxPx"],
                    compactPasses=0, compactTrials=6, dispersedPasses=12, dispersedTrials=18)

    require(uncorrected["comparisonsPerArmAndField"] == 24
            and [r["field"] for r in uncorrected["fields"]] == [r["field"] for r in constant["fields"]]
            == ["Orion", "Cygnus", "M20"], "Held comparison roster")
    background = {}
    for base, trial in zip(uncorrected["fields"], constant["fields"], strict=True):
        name = base["field"]
        candidates = [arm["versusUncorrected"] for arm in base["arms"]]
        candidates += [base["standaloneVersusUncorrected"], trial["constantVersusUncorrected"]]
        require(base["cells"] == trial["cells"] and all(r["improvements"] == 24 and not r["degradations"]
                                                       for r in candidates), name + " uncorrected comparison")
        control = trial["constant"]["synthetic"]
        require([x["peakDn"] for x in control] == [1, 2]
                and all(len(x["tests"]) == 8 and
                        x["minimumRetention"] == min(case["retention"] for case in x["tests"]) and
                        x["maximumLeakage"] == max(case["leakage"] for case in x["tests"]) for x in control),
                name + " constant synthetic response")
        passes = [sum(case["passes"] for case in row["tests"]) for row in control]
        require(passes == ([4, 4] if name == "M20" else [8, 8]), name + " constant synthetic threshold")
        background[name] = dict(constantVersusUncorrected=trial["constantVersusUncorrected"],
                                olsVersusStandalone=base["arms"][0]["versusStandalone"],
                                olsVersusConstant=trial["affineVersusConstant"][0],
                                constantRetentionAtOneTwoDn=[r["minimumRetention"] for r in control],
                                constantPassingAtOneTwoDn=passes)
    require([background[name]["olsVersusConstant"]["improvements"] for name in background] == [23, 17, 20],
            "Incremental affine result")
    return dict(reportPins=evidence, transfer=transfers, matchedSpatialSupport=geometry, heldBackground=background,
                observedRealSourceFluxQualified=False, absoluteBackgroundQualified=False,
                instrumentGainQualified=False, nativeExecutions=0, scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v372/conoscenza-v372.json"]
    r_raw = content["v372/rendiconto-v372.json"]
    require((sha(k_raw), sha(r_raw)) == PARENT, "Parent file pins")
    k, r = json.loads(k_raw), json.loads(r_raw)
    require(k["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V372" and r["schema"] == "BKL046_RESIDUAL_LEDGER_V372"
            and r["knowledgeSha256"] == sha(k_raw) and r["coverage"] == COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"]) == 25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"]) == 19 and all(x["status"] == "NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")

    notes = {
        "DIFFUSE_BACKGROUND/2": "Zero-sum constant and affine fits constrain relative visit backgrounds. Absolute sky and instrumental gain remain open.",
        "DIFFUSE_BACKGROUND/3": "Orion and Cygnus transfer results are spatially conditional. At 154 cells, Orion matched to the M20 support fails at 1 and 2 DN, while dispersed selections retain the synthetic signal. M20 remains below 90 percent in four of eight cases per faint amplitude even with an offset-only fit.",
    }
    axes = [dict(row, additionalEvidenceV373=dict(note=notes[row["id"]], statusChanged=False))
            if row["id"] in notes else row for row in r["axes"]]
    require(sum("additionalEvidenceV373" in row for row in axes) == len(notes), "Source-to-axis binding")
    evidence = dict(science=science(content), sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"], head=manifest["head"], commits=5),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=5, nativeExecutions=0)
    knowledge = dict(k, schema="BKL046_KNOWLEDGE_INCREMENT_V373", baseVersion=372,
                     parentSha256=sha(k_raw), incrementV373=evidence)
    data = encode(knowledge)
    ledger = dict(r, schema="BKL046_RESIDUAL_LEDGER_V373", knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw), axes=axes, reconciliationV373=evidence)
    for key in r.keys()-{"schema", "knowledgeSha256", "previousLedgerSha256", "axes"}:
        require(ledger[key] == r[key], key)
    for old, new in zip(r["axes"], axes, strict=True):
        require({key: value for key, value in new.items() if key != "additionalEvidenceV373"} == old, old["id"])
    for key in k.keys()-{"schema", "baseVersion", "parentSha256"}:
        require(knowledge[key] == k[key], key)
    output.mkdir()
    (output / "conoscenza-v373.json").write_bytes(data)
    (output / "rendiconto-v373.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
