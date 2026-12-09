"""Reconcile five matched science packages without changing residual dispositions."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

PIN = "ec319189835425db1640ee5d68f38e6cc340a8340f75bd6d7b2819cd8d448bfd"
PARENT = ("06d79b009097041cbb6e1184202d99e1b0c0634833b3de06d4aada550fbb49a8",
          "488c696b74b083a64ec7229cefa9de9f26f7f83a98741b9c5dbca806dd1b24fe")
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
    require(len(pins)==47 and len(lineage)==5 and len(manifest["archives"])==5, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==5 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v384/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v384/")), "Parent archive verification")
    return manifest, pins, content



SUFFIX = "-20261209/"
def record(files, folder, name="riscontro.json"):
    return json.loads(files[folder+SUFFIX+name])

def main(root, output):
    manifest, pins, files = load(root)
    k_raw, r_raw = (files["v384/"+name] for name in ("conoscenza-v384.json","rendiconto-v384.json"))
    require((sha(k_raw),sha(r_raw))==PARENT,"Parent file pins")
    k,r=json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V384" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V384"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not k["finalKnowledgeAccepted"] and not r["finalKnowledgeAccepted"]
            and not r["completeGithubTransferVerified"],"Parent state")
    require(len(r["axes"])==25 and all(row["open"] for row in r["axes"])
            and len(r["ownerCriteria"])==19 and all(row["status"]=="NOT_YET_SATISFIED" for row in r["ownerCriteria"]),
            "Inherited open rows")

    colors=record(files,"gaia-dr4-acs-joint-color")
    cohort=record(files,"gaia-dr4-acs-held-cohort")
    bounds=record(files,"gaia-dr4-acs-held-cohort-formal-bounds")
    previous=record(files,"r18-r2-private-station-journal-r3","riscontro-live-fallito.json")
    dispatch=record(files,"r18-r2-private-station-journal-consent","riscontro-consenso.json")
    require(all(report["nativeExecutions"]==report["scientificClosures"]==0
                for report in (colors,cohort,bounds)),"Science disposition")
    require(colors["modelTreatedAsFixed"] and not colors["totalUncertaintyEstablished"] and cohort["cohort"]==bounds["cohort"]==3
            and not bounds["crossReleaseCorrelationKnown"] and not bounds["systematicsIncluded"],
            "Gaia scopes")
    name="f658n/f660n"
    narrow={}
    for star in sorted(cohort["comparisons"]):
        c=cohort["comparisons"][star][name]
        b=bounds["comparisons"][star][name]
        require(c["relativeChange"]<0 and (c["dr3"],c["dr4"])==(b["dr3"],b["dr4"])
                and b["maximumFormalSigma"]>=b["independentSigma"]>=b["minimumFormalSigma"],"Band ratio replay")
        narrow[star]=dict(relativeChange=c["relativeChange"],maxFormalSigma=b["maximumFormalSigma"],
                          minChangeInFormalSigma=b["minAbsoluteChangeInFormalSigma"])
    require(sum(row["minChangeInFormalSigma"]>2 for row in narrow.values())==2,"Formal bounds scope")
    joint={}
    for star,item in colors["stars"].items():
        require(item["independentColorDegreesOfFreedom"]==2 and len(item["bases"])==3
                and max(row["chiSquare"] for row in item["bases"])-min(row["chiSquare"] for row in item["bases"])<1e-10,
                "Joint log-color basis")
        joint[star]=item["bases"][0]["tailProbability"]
    require(previous["processExit"]==1 and not previous["caseAndResultRecorded"] and not previous["liveReportCreated"]
            and previous["temporaryBrokerCountAfter"]==0 and previous["pixInsightCountAfter"]==0
            and dispatch["win32"]==1223 and not dispatch["diagnosticReportCreated"] and dispatch["pixInsightCountAfter"]==0
            and not previous["reservationPresentAfter"] and not dispatch["reservationPresentAfter"],"Journal diagnostics scope")
    folder="r18-r2-private-station-journal-consent"+SUFFIX
    require(sha(files[folder+"ARB-tecnica.json"]).upper()==dispatch["arbSha256"]
            and sha(files[folder+"RQ-tecnica.json"]).upper()==dispatch["rqSha256"],"Diagnostic review binding")
    notes={
        "FILTER_COLOR/1":"The held cohort adds three observed cross-release spectra. The narrow F658N/F660N ratio decreases in all three sources. Two decreases exceed two formal sigma even at the conservative maximum cross-release variance.",
        "FILTER_COLOR/4":"The broader F658N/F606W trend changes direction by source. The cohort has no modeled release systematics and cannot establish a global spectral correction or absolute calibration.",
    }
    axes=[dict(row,additionalEvidenceV385=dict(note=notes[row["id"]],statusChanged=False))
          if row["id"] in notes else row for row in r["axes"]]
    require({row["id"] for row in axes if "additionalEvidenceV385" in row}==notes.keys(),"Science-axis binding")
    evidence=dict(sourceManifestSha256=PIN,parentArchive=manifest["parentArchive"],
                  sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=5),
                  publishedFilesVerified=len(pins)-2,pairedArchivesVerified=5,
                  gaiaNarrowRatios=narrow,jointFormalColorTail=joint,totalUncertaintyEstablished=False,
                  privateStationJournal=dict(earlierMismatchPreserved=True,windowsConsentCode=1223,
                                             restrictedReadbackQualified=False,productionQualified=False),
                  nativeExecutions=0)
    knowledge=dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V385",baseVersion=384,
                   parentSha256=sha(k_raw),incrementV385=evidence)
    data=encode(knowledge)
    ledger=dict(r,schema="BKL046_RESIDUAL_LEDGER_V385",knowledgeSha256=sha(data),
                previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV385=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV385"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v385.json").write_bytes(data)
    (output/"rendiconto-v385.json").write_bytes(encode(ledger))

if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))