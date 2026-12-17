"""Consolidate v375 while retaining unqualified science and launcher states."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN = "37d3160299dc5ab49f75ccb7e7687781462914ae590c94f0c8656f8f26c6705d"
PARENT = ("7eaa067a8926fa99a8a3e888f75502971c9e0d6553f7d51ba17144351781d87a",
          "e45d89db0e0bcdbfc61643bc8559ff4df2f8f2aee493b0a5045cb990478b8507")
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
    require(len(pins)==88 and len(lineage)==13 and len(manifest["archives"])==13, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==13 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v374/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v374/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/"
DIRECTIONS = ("20180701398715", "20180730366562")


def report(content, stem, leaf="riscontro.json"):
    return json.loads(content[stem+SUFFIX+leaf])


def science(content):
    inputs = report(content, "ztf-cygnus-crowded-psf-inputs", "riscontro-recupero.json")
    joint = report(content, "ztf-cygnus-crowded-psf-two-visit-zero")
    sample = report(content, "ztf-cygnus-two-visit-psf-zero-transfer")
    require((inputs["catalogRows"], inputs["candidatePairs"], inputs["supportAllFour"]) == (48870, 31, 21)
            and tuple(inputs["verifiedInputVisits"]) == DIRECTIONS and not inputs["fullTransferSupport"]
            and [row["supportAllFour"] for row in inputs["bySeparation"]] == [6, 10, 5], "Cygnus support")
    require((joint["completeTwoVisitPairs"], joint["controlStars"], len(joint["folds"])) == (21, 60, 4)
            and not joint["fourVisitTransferQualified"] and sample["reproducedPriorReceipt"]
            and not sample["fourVisitTransferQualified"], "Frozen transfer cohort")
    for record in (inputs, joint, sample):
        require(record["nativeExecutions"] == record["scientificClosures"] == 0, "Offline-only scope")
    medians = {}
    metrics = "medianOverFoldsOfMedianAbsoluteResidual"
    detailed = sample["measurements"]
    require(len(detailed) == 12, "Measurement roster")
    for key, count, label in (("pairs", 21, "pairs"), ("heldStars", 30, "isolatedHeldStars")):
        values = sample[key+"Summary"]
        expected = {(width, visit) for width in (.9, 1, 1.1) for visit in DIRECTIONS}
        require(len(values) == len(expected) and {(x["width"], x["targetVisit"]) for x in values} == expected,
                "Cross-visit scope")
        for value in values:
            width, visit = value["width"], value["targetVisit"]
            cases = [v for row in detailed if row["width"] == width for v in row["byVisit"] if v["targetVisit"] == visit]
            require(len(cases) == value["foldCount"] == 4 and value["countPerFold"] == [count]
                    and all(v["sourceVisit"] in DIRECTIONS and v["sourceVisit"] != visit
                            and len({row["id"] for row in v[key]}) == count == len(v[key]) for v in cases),
                    "Frozen paired cohort")
            measured = {term: median(median(abs(row[term]) for row in v[key]) for v in cases)
                        for term in ("common", "withinVisit", "transferred")}
            require(measured == value[metrics], "Measurement summary mismatch")
        medians[label] = values
    pairs, stars = medians["pairs"], medians["isolatedHeldStars"]
    require(all(v[metrics]["transferred"] < v[metrics]["common"] for v in pairs if v["width"] == .9),
            "Width 0.9 outcomes")
    j = next(v for v in pairs if v["width"] == 1.1 and v["targetVisit"] == DIRECTIONS[1])[metrics]
    h = next(v for v in stars if v["width"] == 1.1 and v["targetVisit"] == DIRECTIONS[1])[metrics]
    require(j["transferred"] > j["common"] and h["transferred"] < h["common"], "Divergent endpoint")
    return dict(catalogRows=48870, candidatePairs=31, allFourGeometryPairs=21, verifiedPsfVisits=list(DIRECTIONS),
                medians=medians, nominalAnchorTransferred=False, fourVisitTransferQualified=False,
                absoluteFluxValidated=False, nativeExecutions=0, scientificClosures=0)


def launcher(manifest, content):
    revisions = {}
    for entry in manifest["files"]:
        path = entry["file"]
        if not path.startswith("r18-") or not path.endswith("/RQ-tecnica.json"):
            continue
        folder = path.rsplit("/", 1)[0]
        arb_raw = content[folder+"/ARB-tecnica.json"]
        arb, rq = json.loads(arb_raw), json.loads(content[path])
        decision = "APPROVED_TECHNICAL_PREFLIGHT_ONLY" if "private-station-disconnected" in folder else "APPROVED_TECHNICAL"
        require([arb["role"], rq["role"]] == ["ARB", "RQ"] and arb["reviewer"] != rq["reviewer"]
                and rq["arbTechnicalSha256"].lower() == sha(arb_raw) and [arb["decision"], rq["decision"]] == [decision]*2
                and all(x["fixtureOnly"] and x["independentReplayMatches"] and not x["productionQualified"] for x in (arb, rq)),
                folder)
        revisions[folder] = dict(commit=entry["commit"], scope=rq["decision"], arbSha256=sha(arb_raw), rqSha256=entry["sha256"])
    require(len(revisions) == 10, "Technical review roster")
    stdio = report(content, "r18-r2-detached-python-startup", "stdio-riscontro.json")
    restricted = {x["phase"]: x["exitCode"] for x in stdio["cases"] if x["profile"] == "restricted"}
    require(restricted == {"interpreter":37, "json":37, "ctypes":1}, "Detached Python evidence")
    imports = report(content, "r18-r2-detached-python-native-import-matrix")
    blocked = [x["module"] for x in imports["cases"] if x["profile"] == "restricted" and x["plain"]["exitCode"] == 1]
    require(blocked == ["_hashlib", "ssl", "_ctypes", "ctypes"], "Blocked imports")
    graph = report(content, "r18-r2-detached-direct-windows-dependency-check")
    failed = sorted(x["name"] for x in graph["records"] if x["profile"] == "restricted" and x["exit"] == 65536+1114)
    require(failed == ["gdi32.dll", "gdi32full.dll", "imm32.dll", "ole32.dll", "user32.dll"], "Windows dependency evidence")
    desk = report(content, "r18-r2-private-desktop-permissions")
    require(desk["existingDescriptorsUnchanged"] and desk["fixtureDesktopsRetired"] == 2
            and all(desk["access"]["restricted"]["desktops"]["restrictedRoleGranted"].values())
            and not any(desk["access"]["restricted"]["station"].values())
            and all(x["exitCode"] == 65536+1114 for x in desk["records"] if x["profile"] == "restricted"
                    and x["target"] in ("gdi32.dll", "user32.dll")), "Desktop fixture")
    preflight = report(content, "r18-r2-private-station-disconnected-preflight", "preflight.json")
    require(preflight["connectionState"] == 4 and preflight["disconnectedRefused"]
            and not preflight["elevationRequested"] and not preflight["stationCreated"], "Disconnected only")
    for item in (stdio, imports, graph, desk, preflight):
        require(not item["productionQualified"] and item["nativeExecutions"] == 0, "Diagnostic only")
    return dict(reviews=revisions, detachedRestrictedPython=restricted, blockedImports=blocked,
                failedDirectSystemDlls=failed, desktopGrantChangesLoadOutcome=False, stationElevatedBranchTested=False,
                nativeExecutions=0, productionQualified=False)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v374/conoscenza-v374.json"]
    r_raw = content["v374/rendiconto-v374.json"]
    require((sha(k_raw), sha(r_raw)) == PARENT, "Parent file pins")
    k, r = json.loads(k_raw), json.loads(r_raw)
    require(k["schema"] == "BKL046_KNOWLEDGE_INCREMENT_V374" and r["schema"] == "BKL046_RESIDUAL_LEDGER_V374"
            and r["knowledgeSha256"] == sha(k_raw) and r["coverage"] == COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"]
            and not k["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"]) == 25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"]) == 19 and all(x["status"] == "NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = dict(note="In Cygnus the width 0.9 differential correction transfers in both directions against the common-zero arm on two exact PSFs. Width 1.1 diverges between isolated stars and pairs on July 30. The fixed four-visit PSF transfer and real absolute flux remain open.", statusChanged=False)
    axes = [dict(row, additionalEvidenceV375=notes) if row["id"] == "PSF_PIXEL/4" else row for row in r["axes"]]
    require(sum("additionalEvidenceV375" in row for row in axes) == 1, "Science-axis binding")
    evidence = dict(science=science(content), launcherQualification=launcher(manifest, content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"], head=manifest["head"], commits=13),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=13, nativeExecutions=0)
    knowledge = dict(k, schema="BKL046_KNOWLEDGE_INCREMENT_V375", baseVersion=374,
                     parentSha256=sha(k_raw), incrementV375=evidence)
    data = encode(knowledge)
    ledger = dict(r, schema="BKL046_RESIDUAL_LEDGER_V375", knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw), axes=axes, reconciliationV375=evidence)
    for key in r.keys()-{"schema", "knowledgeSha256", "previousLedgerSha256", "axes"}:
        require(ledger[key] == r[key], key)
    for old, new in zip(r["axes"], axes, strict=True):
        require({key: value for key, value in new.items() if key != "additionalEvidenceV375"} == old, old["id"])
    for key in k.keys()-{"schema", "baseVersion", "parentSha256"}:
        require(knowledge[key] == k[key], key)
    output.mkdir()
    (output / "conoscenza-v375.json").write_bytes(data)
    (output / "rendiconto-v375.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
