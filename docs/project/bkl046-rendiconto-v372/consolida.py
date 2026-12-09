"""Consolidate v372 with exact source custody and explicit open acceptance criteria."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "b0dcbeee74eadf33b6cbba37a4a630e4dd0b285e5e0f687840d0719ef0b6c820"
PARENT = ("f628b75d86efea71e6e7b1c3753c6864e27d1502788b83e927392a3c5ab41607",
          "4a929165b1e8d55b1c54af0ab65b8d5dfed93f7dd8328a7ff19552ac38a5cb19")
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
    require(len(pins)==30 and len(lineage)==5 and len(manifest["archives"])==5, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==5 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v371/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v371/")), "Parent archive verification")
    return manifest, pins, content



def diagnostics(content):
    labels = (
        "python-private-runtime-custody", "python-private-runtime-namespace-acl",
        "restricted-loader-diagnostic", "private-desktop-diagnostic",
    )
    reports = {}
    reviews = {}
    for label in labels:
        folder = "r18-r2-" + label + "-20261209/"
        reports[label] = json.loads(content[folder + "riscontro.json"])
        arb_raw = content[folder + "ARB-tecnica.json"]
        rq_raw = content[folder + "RQ-tecnica.json"]
        arb, rq = json.loads(arb_raw), json.loads(rq_raw)
        for role, verdict in (("ARB", arb), ("RQ", rq)):
            require(verdict["role"] == role and verdict["decision"] == "APPROVED_TECHNICAL"
                    and verdict["independentReplayMatches"] and not verdict["productionQualified"], folder + role)
        require(rq["arbTechnicalSha256"].lower() == sha(arb_raw), "ARB/RQ linkage differs")
        reviews[label] = dict(arbSha256=sha(arb_raw), rqSha256=sha(rq_raw),
                              reportSha256=sha(content[folder + "riscontro.json"]))
    custody, acl, loader, desktop = (reports[label] for label in labels)
    require(custody["privateFiles"] == custody["result"]["worker"]["heldIdentitiesVerified"] == 781
            and custody["negativeCases"] == ["extra-file", "missing-file", "changed-bytes"]
            and not any(custody[key] for key in ("serviceIdentityQualified", "admissionRequested",
                                                "pixInsightStarted", "canonicalRegistryAccessed", "signatures",
                                                "workerOperationInvoked")), "Runtime custody scope")
    require(acl["protectedFiles"] == 781 and acl["runtimeBytesPreserved"]
            and acl["protectedRuntimeDirs"] == 56 and not acl["bothChildrenRanImportProbe"]
            and all(row["restrictedProcess"]["primarySidVerifiedBeforeResume"]
                    and row["restrictedProcess"]["exitCode"] == 0xC0000142 for row in acl["records"])
            and len(acl["records"]) == 2, "Restricting ACL and startup scope")
    loader_codes = [row["status"]["exitCode"] for row in loader["cases"]]
    require(sorted(loader_codes) == [37] * 4 + [0xC0000142] * 8, "Loader controls")
    require([row.get("createWin32") for row in desktop["stations"]] == [5, 183, None]
            and desktop["stations"][-1]["desktopWin32"] == 0
            and [row["status"]["exitCode"] for row in desktop["cases"]] == [37, 0xC0000142]
            and desktop["restoredCallingProcessDesktop"], "Private desktop outcome")
    require(all(not row["productionQualified"] and row["nativeExecutions"] == 0
                for row in (acl, loader, desktop)), "Production scope")
    return dict(reviews=reviews, runtimeFiles=781, protectedDirectories=56,
                loaderControlsReached=4, loaderRestrictedFailures=8,
                restrictedExit="0xC0000142", freshDesktopRestrictedExit="0xC0000142",
                freshWindowStationTested=False, serviceIdentityQualified=False, productionQualified=False)


def amplitude(content):
    path = "ztf-m20-differential-amplitude-response-20261209/riscontro.json"
    raw = content[path]
    record = json.loads(raw)
    require(record["baselineRobustReplayExact"] and record["fixedAmplitudeCasesPerArm"] == 32
            and record["sharedInjectionControlsPerArm"] == 8 and not record["independentValidation"]
            and record["nativeExecutions"] == record["scientificClosures"] == 0, "Amplitude scope")
    arms = []
    for arm in record["arms"]:
        p90 = arm["maximumP90Ratio"]
        by_peak = []
        for row in arm["amplitudeResponse"]:
            tests = row["injections"]
            require(len({(test["position"], test["visitIndex"]) for test in tests}) == len(tests) == 8,
                    "Unbalanced injection support")
            passes = [test["retention"] >= .9 and test["leakage"] <= .05 for test in tests]
            require(passes == [test["passes"] for test in tests] and sum(passes) == row["passingInjections"]
                    and row["minimumRetention"] == min(t["retention"] for t in tests)
                    and row["maximumLeakage"] == max(t["leakage"] for t in tests)
                    and row["allThresholdsMet"] == (all(passes) and p90 <= 1.1), "Amplitude metrics differ")
            by_peak.append({key: value for key, value in row.items() if key != "injections"})
        require([row["peakDn"] for row in by_peak] == [1, 2, 4, 8], "Amplitude design differs")
        arms.append(dict(threshold=arm["huberScaleMultiplier"], maximumP90Ratio=p90, peakResponse=by_peak))
    require([arm["threshold"] for arm in arms] == [None, 1, .75, .5], "Huber design differs")
    require([[row["peakDn"] for row in arm["peakResponse"] if row["allThresholdsMet"]] for arm in arms]
            == [[], [8], [4, 8], []], "Amplitude acceptance matrix differs")
    return dict(reportSha256=sha(raw), arms=arms, independentValidation=False, nativeExecutions=0,
                scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v371/conoscenza-v371.json"]
    r_raw = content["v371/rendiconto-v371.json"]
    require((sha(k_raw), sha(r_raw)) == PARENT, "Parent file pins")
    k, r = json.loads(k_raw), json.loads(r_raw)
    require(k["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V371" and r["schema"] == "BKL046_RESIDUAL_LEDGER_V371"
            and r["knowledgeSha256"] == sha(k_raw) and r["coverage"] == COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"]) == 25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"]) == 19 and all(x["status"] == "NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")

    axis = "DIFFUSE_BACKGROUND/3"
    note = ("On the same M20 sample Huber 0.75x met the registered thresholds at 4 and 8 DN only. "
            "At 1 and 2 DN all arms missed acceptance. Check an independent faint field before qualifying transfer.")
    axes = [dict(row, additionalEvidenceV372=dict(note=note, statusChanged=False))
            if row["id"] == axis else row for row in r["axes"]]
    require(sum("additionalEvidenceV372" in row for row in axes) == 1, "Source-to-axis binding")
    evidence = dict(amplitudeResponse=amplitude(content), launcherDiagnostics=diagnostics(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"], head=manifest["head"], commits=5),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=5, nativeExecutions=0)
    knowledge = dict(k, schema="BKL046_KNOWLEDGE_INCREMENT_V372", baseVersion=371,
                     parentSha256=sha(k_raw), incrementV372=evidence)
    data = encode(knowledge)
    ledger = dict(r, schema="BKL046_RESIDUAL_LEDGER_V372", knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw), axes=axes, reconciliationV372=evidence)
    for key in r.keys()-{"schema", "knowledgeSha256", "previousLedgerSha256", "axes"}:
        require(ledger[key] == r[key], key)
    for old, new in zip(r["axes"], axes, strict=True):
        require({key: value for key, value in new.items() if key != "additionalEvidenceV372"} == old, old["id"])
    for key in k.keys()-{"schema", "baseVersion", "parentSha256"}:
        require(knowledge[key] == k[key], key)
    output.mkdir()
    (output / "conoscenza-v372.json").write_bytes(data)
    (output / "rendiconto-v372.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
