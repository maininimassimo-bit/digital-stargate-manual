"""Consolidate v379 without promoting a peak disagreement or diagnostic launcher evidence."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN = "5c05afc833798dcc208f4c749da9c4ff8cebfccb1752d16af41d21d95d3389a3"
PARENT = ("89ee76f1b0a201cc60dd5faced07ee3484f6391dc28cad571a1a4d00995f844a",
          "fb5f9d587ed30a7e4a43fa1532b07590ae48fbf5f0292a7ca9f2369ecf3d6592")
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
    require(len(pins)==35 and len(lineage)==5 and len(manifest["archives"])==5, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==5 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v378/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v378/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/"
JULY15 = "20180715425949"
VISITS = ["20180701398715",JULY15,"20180730366562","20180814427847"]


def report(content, stem, leaf="riscontro.json"):
    return json.loads(content[stem+SUFFIX+leaf])


def science(data):
    residual=report(data,"acs-ngc288-transition-residuals")
    peaks=report(data,"acs-ngc288-transition-image-peaks")
    transfer=report(data,"acs-ngc104-transition-image-peak-transfer")
    require(residual["caseCount"]==peaks["caseCount"]==40
            and residual["distinctSourceVisits"]==peaks["distinctSourceVisits"]==11
            and residual["priorReproduced"] and peaks["priorReproduced"] and transfer["priorReproduced"]
            and transfer["usesSamePeakDetector"] and transfer["matchedTrials"]==4
            and transfer["sourceCount"]==transfer["longExposureCount"]==1,
            "Shared and independent source domains")
    require(residual["summary"]["gaia"]["positiveLocalMaxima"]["higher"]==34
            and residual["summary"]["gaia"]["positiveLocalMaxima"]["sourceVisitHigher"]==11,
            "Residual peak endpoint")
    require(peaks["summary"]["3"]==peaks["summary"]["5"] and transfer["summary"]["3"]==transfer["summary"]["5"],
            "Matched threshold comparison")
    by_mode=peaks["summary"]["3"]
    earlier=transfer["summary"]["3"]
    require([by_mode[x]["unmatchedInBand"] for x in ("direct","gaia","wing")]==[0,10,14]
            and earlier["ngc288"]=={k:by_mode[k] for k in ("direct","wing")}
            and [earlier["ngc104"][x]["unmatchedInBand"] for x in ("direct","wing")]==[0,2],
            "Unmatched image peaks")
    require(all(x["nativeExecutions"]==0 and x["scientificClosures"]==0 for x in (residual,peaks,transfer))
            and not peaks["astrophysicalFalseDetectionValidated"] and not transfer["astrophysicalFalseDetectionValidated"],
            "No false-detection or native promotion")
    return dict(ngc288=dict(trials=40,sourceVisits=11,gaiaCasesMorePositiveResidualMaxima=34,
                           unmatched=dict(direct=0,gaia=10,wing=14)),
                ngc104=dict(trials=4,sources=1,longExposures=1,unmatched=dict(direct=0,wing=2)),
                astrophysicalFalseDetectionValidated=False,scientificClosures=0,nativeExecutions=0)


def launcher(data):
    cases=("r18-r2-synchronous-create-refusal","r18-r2-broker-terminal-custody")
    for folder in cases:
        prefix=folder+SUFFIX
        arb, rq=(json.loads(data[prefix+role+"-tecnica.json"]) for role in ("ARB","RQ"))
        require(arb["reviewer"]!=rq["reviewer"] and rq["arbTechnicalSha256"].lower()==sha(data[prefix+"ARB-tecnica.json"])
                and arb["files"]==rq["files"] and len(arb["files"])==7
                and all(r["decision"]=="APPROVED_TECHNICAL_PREFLIGHT_ONLY" and r["fixtureOnly"]
                        and r["independentReplayMatches"] and not r["productionQualified"] for r in (arb,rq)),
                "Independent technical approvals")
        require(all(sha(data[prefix+name])==digest.lower() for name,digest in arb["files"].items()),
                "Reviewed sources differ")
    failure=report(data,cases[0],"rifiuto-simulato.json")
    terminal=report(data,cases[1],"riscontro-simulato.json")
    pre=report(data,cases[1],"preflight.json")
    require(failure["matrix"]["late"]["preservedPriorAttestations"]==3
            and failure["matrix"]["late"]["preservedPriorWitnesses"]==12
            and failure["syscall"]["staleErrorAndThreadOnlyRejectedAsUncertain"]
            and terminal["brokenProgress"]["result"]["noticeError"]["type"]=="BrokenPipeError"
            and terminal["brokenProgress"]["result"]["exitCode"]==terminal["ordinaryExit"]["exitCode"]==37
            and terminal["matrix"]["signalFailed"]["signalFailureReported"]
            and pre["connectionState"]==4 and not pre["elevationRequested"] and not pre["separateStationTested"],
            "Preflight/fixture limits")
    return dict(auditedTechnicalPackages=2,synchronousLaunchRefusalFixture=True,brokenProgressRetainedHandleFixture=True,
                ordinaryChildExitObserved=True,terminalWaitCanRemainPending=True,elevatedBrokerTested=False,
                separateStationTested=False,productionQualified=False,nativeExecutions=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v378/conoscenza-v378.json"]
    r_raw = content["v378/rendiconto-v378.json"]
    require((sha(k_raw),sha(r_raw))==PARENT, "Parent file pins")
    k, r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V378" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V378"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not k["finalKnowledgeAccepted"]
            and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = dict(note="NGC288 and NGC104 show more unmatched image peaks with the wing-aligned recomposition on their fixed common supports. NGC104 uses one long exposure and reused guide/reference assignments. Astrophysical false-detection rates, representative independent support and the native test remain open.", statusChanged=False)
    axes = [dict(row,additionalEvidenceV379=notes) if row["id"]=="SATURATION_BLEND/4" else row for row in r["axes"]]
    require(sum("additionalEvidenceV379" in row for row in axes)==1,"Science-axis binding")
    evidence = dict(science=science(content), launcherQualification=launcher(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=5),
                    publishedFilesVerified=len(pins)-2,pairedArchivesVerified=5,nativeExecutions=0)
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V379",baseVersion=378,parentSha256=sha(k_raw),incrementV379=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V379",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV379=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV379"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v379.json").write_bytes(data)
    (output/"rendiconto-v379.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
