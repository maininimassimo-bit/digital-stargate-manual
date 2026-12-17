"""Consolidate v377 without promoting retrospective or incomplete prospective results."""
from hashlib import sha1,sha256
import json
from pathlib import Path
from statistics import median
import sys

PIN = "ba4f5569af4472968de4f7aa8f47a2666c5b42692a633355ab6f88018601cc69"
PARENT = ("5860bf467ba54ee784388d37076e51515ff09078edb3ee7de2cfab0523a8d098",
          "b828a151efba4e4eb82380d248ad9dcd35ae3cab3b703c9e8211c2f80a75761c")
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
    require(len(pins)==37 and len(lineage)==6 and len(manifest["archives"])==6, "Frozen scope")
    require(lineage[0]["parent"]==manifest["base"] and lineage[-1]["commit"]==manifest["head"]
            and all(a["commit"]==b["parent"] for a,b in zip(lineage,lineage[1:])), "Lineage")
    archives = {entry["file"]:entry for entry in manifest["archives"]}
    require(len(archives)==6 and all(entry["copies"]==["H","K"] for entry in archives.values()), "Custody scope")
    require(all(pins[path]["members"] and archives[pins[path]["archive"]]["commit"]==pins[path]["commit"]
                for path in pins if not path.startswith("v376/")), "Archive verification")
    require(all(pins[path]["members"] and pins[path]["archive"]==manifest["parentArchive"]["file"]
                for path in pins if path.startswith("v376/")), "Parent archive verification")
    return manifest, pins, content


SUFFIX = "-20261209/"
JULY15 = "20180715425949"
VISITS = ["20180701398715",JULY15,"20180730366562","20180814427847"]


def report(content, stem, leaf="riscontro.json"):
    return json.loads(content[stem+SUFFIX+leaf])


def science(data):
    m20_visit = report(data,"ztf-m20-visit-sensitivity")
    require(m20_visit["stamps"] == 287 and len(m20_visit["visits"]) == 10 and not m20_visit["refitted"],
            "M20 sensitivity scope")
    tight = m20_visit["strata"][1]["arms"]
    require(all(tight[x+"/recalibratedTotal"]["full"]["pairs"] == 7
                and all(v["medianMag"] < 0 for key in ("dropVisit","dropPair")
                        for v in tight[x+"/recalibratedTotal"][key].values())
                for x in ("global","local")), "Tight M20 omission checks")
    exchange = report(data,"ztf-external-scalar-transfer")
    counts = {entry["target"]+str(entry["width"]): sum(row["pairs"]["externalMinusNominal"]<0
                                                       for row in entry["byVisit"])
              for entry in exchange["comparisons"]}
    require(counts == {"Cigno0.9":4,"Orione0.9":1,"Cigno1.1":0,"Orione1.1":1}
            and not exchange["supportMetBothFields"], "Reciprocal field scope")
    footprints = report(data,"ztf-orion-archive-footprint","verifica.json")
    coverage = {item["test"]:len(item["visits"]) for item in footprints["footprintChecks"]}
    require(coverage["pair-a"]==2 and coverage["margin-pair-a"]==0 and coverage["margin-pair-b"]==4
            and footprints["fitsAcquired"]==5 and not footprints["completeScienceMaskPairs"],
            "Orion archive coverage")
    m20 = report(data,"ztf-m20-external-offsets")
    require(m20["completePairs"]==23 and m20["strataCounts"]==[5,5,13] and m20["coverageFloorMet"]
            and m20["priorFitsExact"] and m20["donorSourceSha256"]==sha(data["ztf-external-scalar-transfer"+SUFFIX+"riscontro.json"]),
            "M20 fixed width scope")
    by_width = {arm["width"]:{donor:details["nominal"]["improved"]
                              for donor,details in arm["summaries"].items()}
                for arm in m20["strata"][1]["arms"]}
    require(by_width=={0.9:{"Cigno":4,"Orione":4},1.1:{"Cigno":1,"Orione":1}}, "Tight M20 arm counts")
    ngc = report(data,"ztf-ngc663-prospective-cohort","coorte-r4.json")
    products = report(data,"ztf-ngc663-product-preflight","preflight.json")
    require(ngc["coverageFloorMet"] and ngc["catalogCandidateCounts"]==[6,31,32] and ngc["fitsRead"]==0
            and len(ngc["candidates"])==69 and ngc["selected"]["detector"]==[807,5,1]
            and products["cohortSha256"]==sha(data["ztf-ngc663-prospective-cohort"+SUFFIX+"coorte-r4.json"])
            and not products["photometryExecuted"] and products["completeVisits"]==0
            and sum(len(r["checked"]) for r in products["reviews"])==1, "Prospective/archive evidence scope")
    require(all(report["nativeExecutions"]==0 for report in (m20_visit,exchange,footprints,m20,ngc,products))
            and not m20["absoluteFluxQualified"] and not m20["crossFieldQualified"]
            and not exchange["absoluteFluxQualified"] and not exchange["crossFieldQualified"], "No validation promotion")
    return dict(m20OmissionPairs=7, m20ExternalFieldCompletePairs=23, m20ExternalPairsByStratum=[5,5,13],
                tighterPairsImproved={str(k):v for k,v in by_width.items()},
                externalTransferVisitsImprovedVsNominal=counts, orionFirstPairCenterCoveredVisits=2,
                orionSecondPairMarginCoveredVisits=4, ngcProvisionalCandidates=69, ngcCompleteVisitsAtPinnedPreflight=0,
                absoluteFluxValidated=False, crossFieldValidated=False, scientificClosures=0,nativeExecutions=0)


def main(root, output):
    manifest, pins, content = load(root)
    k_raw = content["v376/conoscenza-v376.json"]
    r_raw = content["v376/rendiconto-v376.json"]
    require((sha(k_raw),sha(r_raw))==PARENT, "Parent file pins")
    k, r = json.loads(k_raw),json.loads(r_raw)
    require(k["schema"]=="BKL046_KNOWLEDGE_INCREMENT_V376" and r["schema"]=="BKL046_RESIDUAL_LEDGER_V376"
            and r["knowledgeSha256"]==sha(k_raw) and r["coverage"]==COVERAGE
            and not r["completeGithubTransferVerified"] and not k["finalKnowledgeAccepted"]
            and not r["finalKnowledgeAccepted"], "Parent state")
    require(len(r["axes"])==25 and all(x["open"] for x in r["axes"])
            and len(r["ownerCriteria"])==19 and all(x["status"]=="NOT_YET_SATISFIED" for x in r["ownerCriteria"]),
            "Inherited open rows")
    notes = dict(note="M20 external offsets pass archival sample coverage with 23 complete pairs and mixed photometric results. Orion narrow support remains insufficient. A prospective NGC 663 cohort has 69 geometric candidates and an incomplete pinned archive preflight. Cross-field and native scientific validation remain open.", statusChanged=False)
    axes = [dict(row,additionalEvidenceV377=notes) if row["id"]=="PSF_PIXEL/4" else row for row in r["axes"]]
    require(sum("additionalEvidenceV377" in row for row in axes)==1,"Science-axis binding")
    evidence = dict(science=science(content),
                    sourceManifestSha256=PIN, parentArchive=manifest["parentArchive"],
                    sourceInterval=dict(base=manifest["base"],head=manifest["head"],commits=6),
                    publishedFilesVerified=len(pins)-2,pairedArchivesVerified=6,nativeExecutions=0)
    knowledge = dict(k,schema="BKL046_KNOWLEDGE_INCREMENT_V377",baseVersion=376,parentSha256=sha(k_raw),incrementV377=evidence)
    data = encode(knowledge)
    ledger = dict(r,schema="BKL046_RESIDUAL_LEDGER_V377",knowledgeSha256=sha(data),
                  previousLedgerSha256=sha(r_raw),axes=axes,reconciliationV377=evidence)
    for key in r.keys()-{"schema","knowledgeSha256","previousLedgerSha256","axes"}:
        require(ledger[key]==r[key],key)
    for old,new in zip(r["axes"],axes,strict=True):
        require({key:value for key,value in new.items() if key!="additionalEvidenceV377"}==old,old["id"])
    for key in k.keys()-{"schema","baseVersion","parentSha256"}:
        require(knowledge[key]==k[key],key)
    output.mkdir()
    (output/"conoscenza-v377.json").write_bytes(data)
    (output/"rendiconto-v377.json").write_bytes(encode(ledger))


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))
