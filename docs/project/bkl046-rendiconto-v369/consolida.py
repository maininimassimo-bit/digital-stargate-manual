"""Consolidate v369 with exact source custody and explicit open acceptance criteria."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "0c8e5893a96796f3715ff5a10f253dd9581661b744b21d54747f383a4bbe9311"
PARENT = ("62d860a5530fe485fc79ca4f431ccbb76c537fdda7094023677e67e07404ff58",
          "dc9247c3921ecabbf2d72acb1094a36f10d82ea417b775bea5959d71098acd60")
GATE_FLAGS = ("canonicalRegistryAccessed", "admissionRequested", "pixInsightStarted")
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
    require(len(pins)==62 and len(lineage)==7 and len(manifest["archives"])==7, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==7 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v368/")), "Archive verification")
    return manifest, pins, content


def technical(content):
    result = {}
    stems = ("restricted-token-ntfs-acl", "signed-consumption-journal",
             "journal-issuer-integration", "worker-byte-binding")
    reports = []
    for stem in stems:
        folder = "r18-r2-"+stem+"-20261209/"
        raw = content[folder+"riscontro.json"]
        report = json.loads(raw)
        reports.append(report)
        require(not report["productionQualified"] and all(report[key] is False for key in GATE_FLAGS), folder)
        a, q = (json.loads(content[folder+role+"-tecnica.json"]) for role in ("ARB", "RQ"))
        for role, doc in (("ARB", a), ("RQ", q)):
            require(doc["role"] == role and doc["decision"] == "APPROVED_TECHNICAL" and doc["fixtureOnly"]
                    and not doc["productionQualified"] and doc["independentReplayMatches"], folder+role)
            require(doc["files"]["riscontro.json"] == sha(raw), folder+" report pin")
            for file, digest in doc["files"].items():
                require(sha(content[folder+file]) == digest, folder+file)
        require(a["reviewer"] != q["reviewer"] and q["arbTechnicalSha256"] == sha(content[folder+"ARB-tecnica.json"]),
                folder+" review order")
        result[stem] = dict(reportSha256=sha(raw), arbSha256=sha(content[folder+"ARB-tecnica.json"]),
                            rqSha256=sha(content[folder+"RQ-tecnica.json"]))
    acl, log, issuer, worker = reports
    roles = {r["role"]:r["win32"] for r in acl["results"]}
    custodian, rq = (roles[k] for k in ("custodian", "rq"))
    require(acl["distinctChildProcesses"] and acl["journalPreserved"] and not acl["scmTouched"]
            and acl["verifiedProtectedAclObjects"] == 5
            and all(r["effectiveRestrictedSidVerified"] for r in acl["results"])
            and sum(map(len, roles.values())) == 26 and custodian["appendJournal"] == 0
            and rq["appendJournal"] == rq["readCustodianMaterial"] == 5, "NTFS qualification")
    require(all(v[key] == 5 for v in roles.values() for key in
                ("truncateJournal","overwriteJournal","deleteJournal","renameJournal","changeJournalDacl","changeJournalOwner")),
            "NTFS journal operations")
    modes = {item["mode"]:item for item in log["cases"]}
    require(len(modes) == 7 and log["rqSignInvoked"] is False
            and modes["rollback-exact-object"]["sameObjectRestored"]
            and modes["rollback-exact-object"]["result"] == "HOLD_AUTHENTICATED_CONSUMPTION"
            and not modes["rollback-exact-object"]["retryAllowed"], "Journal rollback unit")
    require(len(issuer["cases"]) == 29 and len(worker["cases"]) == 30
            and issuer["ephemeralKeysOnly"] and worker["ephemeralKeysOnly"]
            and [r["mode"] for r in worker["cases"][:-1]] == [r["mode"] for r in issuer["cases"]], "Issuer lineage")
    j, s, t, p = issuer["cases"][-4:]
    require(j["mode"] == "after-journal" and j["signerExitCode"] == 74 and j["signingInvocations"] == 0
            and [s["stopPhase"],t["stopPhase"]] == ["JOURNAL_CONSUMED","JOURNAL"]
            and all(x["receiptPreviouslyPublished"] and not x["retryAllowed"] and x["signingInvocations"] == 1
                    for x in (s,t))
            and p["verifiedReceiptPreserved"] and not p["retryAllowed"], "Issuer loss cases")
    require(worker["cases"][-1] == dict(mode="worker-source-replacement", replacementRefusedOnFreshRead=True,
                                        signingInvocations=0, verifiedBytesExecuted=True), "Worker source case")
    return dict(reviews=8, banks=result, aclAccessChecks=26, journalCases=7, issuerCases=29, workerCases=30,
                sameObjectRollbackHeldIfJournalSurvives=True, completeTrustDomainRollbackQualified=False,
                runtimeDependenciesQualified=False, productionScmQualified=False, productionQualified=False)


def science(content):
    source, cross, cal = (json.loads(content["ztf-diffuse-"+stem+"-20261209/riscontro.json"])
                          for stem in ("correlated-residuals","residual-transfer","residual-calibration"))
    for item in (source, cross, cal):
        require(item["nativeExecutions"] == item["scientificClosures"] == 0, "Offline scope")
    require(source["primary"] == cross["cygnusPrimary"] ==
            dict(commonCells=123, status="INSUFFICIENT_CELLS", threshold=.8), "Primary Cygnus")
    orion, m20 = cross["transfer"]
    o = orion["primary"]
    require((orion["field"],m20["field"],o["commonCells"],m20["primary"]["commonCells"])
            == ("Orion","M20",999,0) and m20["sensitivity"][0]["commonCells"] == 7
            and o["status"] == "MEASURED", "Transfer support")
    paired = list(zip(*(case["sectors"] for case in o["cases"]),strict=True))
    def improved(metric):
        return sum(b["metrics"][metric]["observedLayout"] < a["metrics"][metric]["observedLayout"] for a,b in paired)
    require((improved("absAdditiveDN"),improved("absGainDN"),improved("heldTrueComponentRmseDN"))
            == (4,4,2), "Orion metric direction")
    require(cal["cells"] == 999 and cal["primaryReplayExact"]
            and len({(i["bias"],i["flat"]) for i in cal["substitutions"]}) == 16
            and not cal["allSubstitutionsSmallAt10Percent"], "Calibration coverage")
    changes = [i["fractionsOfObservedP90"][1] for i in cal["substitutions"]]
    require(.52 <= min(changes) <= max(changes) <= .57, "Calibration range")
    third_sector = sum(i["sectorsWithImprovedHeldPrediction"] == [0,1,2] for i in cal["substitutions"])
    require(third_sector == 14 and all(i["sectorsWithImprovedHeldPrediction"] in ([0,2],[0,1,2])
                                     for i in cal["substitutions"]), "Calibration sector direction")
    return dict(cygnusPrimaryCells=123, orionPrimaryCells=999, m20PrimaryCells=0, m20ExploratoryMaximum=7,
                orionPrimaryCoefficientImprovedSectors=[4,4], orionHeldPredictionImprovedSectors=2,
                biasFlatSubstitutions=16, allSubstitutionsBelowPrimaryTenPercent=False,
                ratioP90ChangeSecondPair=[min(changes),max(changes)], instrumentOnlyCovarianceQualified=False,
                nativeExecutions=0, scientificClosures=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v368/conoscenza-v368.json"]
    r_raw = content["v368/rendiconto-v368.json"]
    require((sha(k_raw),sha(r_raw))==PARENT,"v368 file pins")
    k,r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V368" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V368"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not r["finalKnowledgeAccepted"],"v368 state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = {
        "DIFFUSE_BACKGROUND/2": dict(evidence="science", note="Measured inter-visit residual layouts, an independent Orion replay and a sensitivity bound using measured bias and flat maps. Quantify instrument-only noise using independently calibrated inputs and then perform the admitted native controls. The 80% support criteria were met only by Orion."),
    }
    axes = []
    for row in r["axes"]:
        note = notes.get(row["id"])
        axes.append(dict(row,additionalEvidenceV369=dict(note,statusChanged=False)) if note else row)
    require(sum("additionalEvidenceV369" in row for row in axes)==len(notes),"Source-to-axis binding")
    evidence = dict(technical=technical(content), science=science(content), sourceManifestSha256=PIN,
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=7),
                    publishedFilesVerified=len(pins)-2, pairedArchivesVerified=7, axes=list(notes))
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V369",baseVersion=368,parentSha256=sha(k_raw),
                     incrementV369=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V369",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV369=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV369"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v369.json").write_bytes(data)
    (output/"rendiconto-v369.json").write_bytes(encode(ledger))


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))

