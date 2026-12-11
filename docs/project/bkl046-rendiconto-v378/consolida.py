"""Consolidate v378 without promoting retrospective or incomplete prospective results."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN = "678396ca8cb65b82097f2f92751d88d00acfe02c4309538d00ee9af7f9c0486e"
PARENT = ("683bfd559e2ff8720208a6ba19c27005ec5e0166ee9a8c769c7939ec886c3b9e",
          "e4a1cd8f97c686d3e2199418cfafd237ea868fa6a5ca7010e131d8cb6ef0b7b9")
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
    require(len(pins)==50 and len(lineage)==5 and len(manifest["archives"])==5, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==5 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v377/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v377/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/"
JULY15 = "20180715425949"
VISITS = ["20180701398715",JULY15,"20180730366562","20180814427847"]


def report(content, stem, leaf="riscontro.json"):
    return json.loads(content[stem+SUFFIX+leaf])


def science(data):
    stem="ztf-ngc663-four-visit-photometry"
    phot=report(data,stem,"fotometria-quattro-visite.json")
    pre=report(data,stem,"preflight-completo.json")
    logs=report(data,stem,"riscontro-quattro-log.json")
    fit_sha=sha(data[stem+SUFFIX+"fotometria-quattro-visite.json"])
    require(phot["completePairs"]==67 and phot["completeControls"]==1689
            and phot["strataCounts"]==[6,30,31] and phot["coverageFloorMet"]
            and phot["visits"]==["20180901401736","20180908410498","20180916409560","20180923507083"],
            "Prospective sample size")
    require(pre["completeVisits"]==4 and pre["geometryCompletePairs"]==69
            and all(row["logMatched"] for row in logs["visits"])
            and [r["templateFwhmPixels"] for r in logs["visits"]]==[1.4426,2.044,2.0385,2.5671],
            "Exact four-visit PSF evidence")
    isolated=report(data,"ztf-ngc663-isolated-controls","controlli.json")
    require(len(isolated["controls"])==1715 and isolated["fitsRead"]==0 and
            [len(f["train"]) for f in isolated["folds"]]==[857,858,857,858],
            "Frozen catalog-only controls")
    stem="ztf-ngc663-archive-replay-sensitivity"
    replay=report(data,stem,"riscontro-archivi.json")
    sensitivity=report(data,stem,"sensibilita.json")
    require(replay["reportSha256"]==sensitivity["resultSha256"]==fit_sha and replay["fitsCount"]==12
            and len(replay["archivePairs"])==5 and not replay["usedWorkingFits"] and not sensitivity["refitted"],
            "FITS replay and omission scope")
    tight=phot["strata"][1]["arms"]
    broad=phot["strata"][0]["arms"]
    require([tight["0.9"][donor]["nominal"]["improved"] for donor in ("Cigno","Orione")]==[5,4]
            and all(tight["1.1"][donor]["nominal"]["improved"]==0 for donor in ("Cigno","Orione"))
            and all(broad["0.9"][donor]["nominal"]["medianDeltaMag"]>0 for donor in ("Cigno","Orione")),
            "Prospective direction and scope")
    test=[a for a in sensitivity["arms"] if a["bounds"]==[2,3] and a["width"]=="0.9"]
    require(len(test)==2 and all(r["medianDeltaMag"]<0 for a in test for key in ("omitPair","omitVisit")
                                for r in a[key].values()),"Tight-group sensitivity")
    require(all(x["nativeExecutions"]==0 for x in (phot,pre,logs,isolated,replay,sensitivity))
            and not phot["absoluteFluxQualified"] and phot["scientificClosures"]==0,
            "No scientific promotion")
    return dict(completeProspectiveField=True,prospectiveTightStratumScopeOnly=True,completePairs=67,
                completeControls=1689,completePairsByStratum=[6,30,31],exactVisitPsfs=4,
                replayFromArchivedFits=True,archivedFits=12,recipeResultSha256=fit_sha,
                tightAtWidth09={d:tight["0.9"][d]["nominal"] for d in ("Cigno","Orione")},
                wholeSampleAtWidth09={d:broad["0.9"][d]["nominal"] for d in ("Cigno","Orione")},
                tightDirectionStableInEverySingleOmission=True,absoluteFluxValidated=False,
                scientificClosures=0,nativeExecutions=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v377/conoscenza-v377.json"]
    r_raw = content["v377/rendiconto-v377.json"]
    require((sha(k_raw),sha(r_raw))==PARENT, "Parent file pins")
    k, r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V377" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V377"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not k["finalKnowledgeAccepted"]
            and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = dict(note="NGC 663 prospectively tests both fixed external corrections across all four visits with 67 complete pairs. At width 0.9 the six closest pairs favor correction under every one-visit and one-pair omission; the full sample has small positive median error changes. The full native and physical-domain criteria remain open.", statusChanged=False)
    axes = [dict(row,additionalEvidenceV378=notes) if row["id"]=="PSF_PIXEL/4" else row for row in r["axes"]]
    require(sum("additionalEvidenceV378" in row for row in axes)==1,"Science-axis binding")
    evidence = dict(science=science(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=5),
                    publishedFilesVerified=len(pins)-2,pairedArchivesVerified=5,nativeExecutions=0)
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V378",baseVersion=377,parentSha256=sha(k_raw),incrementV378=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V378",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV378=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV378"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v378.json").write_bytes(data)
    (output/"rendiconto-v378.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
