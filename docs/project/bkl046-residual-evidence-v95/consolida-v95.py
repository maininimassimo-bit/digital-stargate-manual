from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from subprocess import check_output
import sys
from zipfile import ZIP_DEFLATED,ZipFile

REPO="maininimassimo-bit/digital-stargate-manual"
SOURCES={
   "axes":("3cfe4ce2c86757fb05c3d67494ab05a0d30346c1","bkl046-residual-evidence-v91/rendiconto.json"),
   "previousLedger":("d74c19bef9ddc01569fa4a996cc0b0f0067344fc","bkl046-residual-evidence-v94/rendiconto-v94.json"),
   "previousKnowledge":("d74c19bef9ddc01569fa4a996cc0b0f0067344fc","bkl046-residual-evidence-v94/conoscenza-v94.json"),
   "additionalExposures":("41874470a78aadbd6bd01ff564e00fd02f031709","bkl046-wfc3-additional-acquisition-v1/trasferimento.json"),
   "peripheralScreen":("16e9c361f905d65be9eb9980f2cebcd76ac894c7","bkl046-wfc3-peripheral-field-screen-v1/riscontro.json"),
   "archiveScreen":("0f57add2afe204725ec53b519d984e651e934c96","bkl046-wfc3-archive-screen-v1/riscontro.json"),
   "flagAudit":("5fd97f356220ea75f95190ce7a7faa8a1b7593c1","bkl046-wfc3-isolation-dq-audit-v1/riscontro.json"),
   "repeatNeighbors":("4ad0fbb57f0bec5a8fe82b60522718504a22158b","bkl046-wfc3-f606w-repeatability-v1/riscontro.json"),
   "threeBandRetest":("08b62ffccb47384e0c566cc71ada58322561d834","bkl046-wfc3-three-band-isolation-retest-v1/riscontro.json"),
   "centralRetest":("08b62ffccb47384e0c566cc71ada58322561d834","bkl046-wfc3-three-band-isolation-retest-v1/centro-riscontro.json"),
}
COVERAGE=dict(requirements=4920,criteria=14521,ownerCriteriaOpen=19,scientificAxesOpen=25,
              scientificFamiliesOpen=7,scientificClosures=0)

def sha(raw):
    return sha256(raw).hexdigest()

def encode(data):
    return (json.dumps(data, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()

def preserve(path,data):
    if path.exists():
        assert path.read_bytes()==data,path
    else:
        with path.open("xb") as f:
            f.write(data)

def fetch(oid,path):
    doc=json.loads(check_output(["gh","api",f"repos/{REPO}/contents/docs/project/{path}?ref={oid}"]))
    if doc.get("encoding")!="base64":
        doc=json.loads(check_output(["gh","api",f"repos/{REPO}/git/blobs/{doc['sha']}"]))
    return b64decode(doc["content"])

def repeat_sums(fields):
    result=Counter()
    for f in fields:
        for c in f["chips"]:
            result.update(c["perVeto"])
    return result

def main():
    root,screen,mirror=map(Path,sys.argv[1:])
    evidence={k:fetch(*loc) for k,loc in SOURCES.items()}
    assert sha(evidence["previousLedger"])=="f874fc0215ba86c1b512bf4711a76b249c07500037cc77957fb45966322ca91f"
    assert sha(evidence["previousKnowledge"])=="b439a2be5295ef52691fd0c791ac62722da6c34daefa4ccb7f39c6b63362917c"
    evidence.update(shortScreen=(screen/"preflight.json").read_bytes(),ngc1850=(screen/"ngc1850-riscontro.json").read_bytes(),
                    shortScreenCustody=(screen/"custodia.json").read_bytes())
    docs={name:json.loads(raw) for name,raw in evidence.items()}
    past=docs["previousLedger"]
    assert past["coverage"]==docs["axes"]["coverage"]==COVERAGE
    assert len(past["ownerCriteria"])==19
    assert all(row["status"]=="NOT_YET_SATISFIED" for row in past["ownerCriteria"])
    axes=docs["axes"]["axes"]
    assert sorted(a["id"] for a in axes)==past["openAxes"] and all(a["open"] for a in axes)
    additional=docs["additionalExposures"]
    assert {(f["target"],sum(c["sampleSize"] for c in f["chips"])) for f in additional["fields"]}=={("NGC104",0),("NGC5139",0)}
    catalogue=docs["archiveScreen"]
    assert catalogue["counts"]["catalogRows"]==47302 and len(catalogue["groupsWithCandidate"])==73
    periphery=docs["peripheralScreen"]
    assert periphery["originalPublicFLC"]==226 and all(not g["qualified"] for g in periphery["groups"])
    flags=Counter()
    for group in docs["flagAudit"]["cohorts"].values():
        assert group["baselineMatched"] is True
        for field in group["fields"]:
            flags.update(field["bands"]["F606W"])
    assert (flags["strictVeto"],flags["onlyNonzeroDQ"],flags["onlyPureCosmicDQ"])==(145426,87,0)
    repeats=repeat_sums(docs["repeatNeighbors"]["fields"])
    assert (sum(repeats.values()),repeats["allOriginalNeighborsAbsentAtBothRepeats"],
            repeats["hasRepeatableUnflaggedNeighbor"])==(55445,11625,1961)
    three=docs["threeBandRetest"]
    assert docs["centralRetest"]["reportSha256"]==sha(evidence["threeBandRetest"])
    candidate_count=sum(c["diagnosticEligible"] for f in three["fields"] for c in f["chips"])
    center,=docs["centralRetest"]["candidates"]
    states=[r["status"] for x in center["bands"].values() for r in x["repeat"]]
    assert candidate_count==1 and states==["ABSENT_WITH_SENSITIVITY"]*6
    short=docs["shortScreen"]
    total_short=sum(len(g["checks"]) for g in short["groups"])
    assert total_short==26 and short["valid"]==0
    assert len(docs["ngc1850"])==5 and all(r["fltHeader"]["PCTECORR"]=="OMIT" for r in docs["ngc1850"])
    for key in ("additionalExposures","peripheralScreen","flagAudit","repeatNeighbors","threeBandRetest","centralRetest","shortScreen"):
        assert docs[key]["scientificClosures"]==0
    axis_evidence={
        "FILTER_COLOR/3":("additionalExposures","peripheralScreen","archiveScreen","threeBandRetest","centralRetest","shortScreen"),
        "PSF_PIXEL/4":("flagAudit","repeatNeighbors","threeBandRetest","centralRetest"),
    }
    key_findings=dict(
        screenedArchive=dict(rows=47302,groups=73,catalogOnly=True),
        screenedPeriphery=dict(originalFLC=226,tripletsWithinFrozenWindow=0),
        screenedShort=dict(assessed=total_short,qualified=0,scanTriplets=23,ngc1850TripletsWithoutFLC=3),
        clusters=dict(targets=["NGC104","NGC5139"],eligible=0),
        f606DQ=dict(vetoes=flags["strictVeto"],onlyFlagged=flags["onlyNonzeroDQ"],pureCosmicOnly=0),
        f606Repeat=dict(vetoes=sum(repeats.values()),allNeighborsBelowThresholdInBoth=11625,atLeastOneNeighborInBoth=1961),
        threeBandRepeat=dict(candidateCount=candidate_count,centralRepeatStatuses=states,stableCalibrationSample=0))
    knowledge=dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V95",baseVersion=docs["previousKnowledge"]["baseVersion"],
                   parentSha256=sha(evidence["previousKnowledge"]),findings=key_findings,
                   operatingDecision="Keep the original scientific isolation criterion. Use repeat exposure checks for diagnosis only.",
                   scientificClosures=0,finalKnowledgeAccepted=False)
    scoped=[]
    for axis in axes:
        row=dict(axis)
        row["additionalEvidenceV95"]=list(axis_evidence.get(row["id"],()))
        scoped.append(row)
    owner_next=[]
    for old in past["ownerCriteria"]:
        row=dict(old)
        row["additionalEvidenceV95"]=(["knowledgeAddendum","shortScreenCustody"]
                                       if old["id"] in ("OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_03",
                                                        "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_04") else [])
        owner_next.append(row)
    knowledge_bytes=encode(knowledge)
    ledger=dict(schema="BKL046_RESIDUAL_EVIDENCE_V95_ADDENDUM",coverage=COVERAGE,axes=scoped,
                previousLedgerSha256=sha(evidence["previousLedger"]),ownerCriteria=owner_next,
                sourcePins={k:dict(commit=oid,path="docs/project/"+p,sha256=sha(evidence[k])) for k,(oid,p) in SOURCES.items()},
                colocatedSourcePins={k:sha(evidence[k]) for k in ("shortScreen","ngc1850","shortScreenCustody")},
                knowledgeSha256=sha(knowledge_bytes),finalKnowledgeAccepted=False,completeGithubTransferVerified=False,
                scientificClosuresAdded=0)
    preserve(root/"conoscenza-v95.json",knowledge_bytes)
    preserve(root/"rendiconto-v95.json",encode(ledger))
    entries={n:(root/n).read_bytes() for n in ("README.md","consolida-v95.py","conoscenza-v95.json","rendiconto-v95.json")}
    entries.update({f"fonti/{key}.json":data for key,data in evidence.items()})
    archive=root/"BKL046-rendiconto-v95.zip"
    if not archive.exists():
        with ZipFile(archive,"x",ZIP_DEFLATED) as z:
            for n,data in entries.items():
                z.writestr(n,data)
    contents=archive.read_bytes()
    mirror.mkdir(exist_ok=True)
    preserve(mirror/archive.name,contents)
    for path in (archive,mirror/archive.name):
        with ZipFile(path) as z:
            assert z.namelist()==list(entries)
            assert all(z.read(n)==data for n,data in entries.items())
    preserve(root/"custodia.json",encode(dict(archive=archive.name,sha256=sha(contents),verifiedCopies=2,
                                                members={n:sha(data) for n,data in entries.items()})))
    print(sha(contents),len(entries))

if __name__=="__main__":
    main()

