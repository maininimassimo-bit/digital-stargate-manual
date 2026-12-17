"""Append ACS coverage and local decision stability to BKL-046 knowledge."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def encode(data):
    return (json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()

def main(root, output):
    pins=json.loads((root/"fonti.json").read_bytes())
    documents={}
    for name,pin in pins.items():
        raw=(root/"fonti"/f"{name}.json").read_bytes()
        need(sha256(raw).hexdigest()==pin["sha256"],f"Source changed: {name}")
        documents[name]=json.loads(raw)
    parent,previous,err,phase,gaps,flux,versions,operands=(documents[k] for k in
        ("knowledge","ledger","err","phase","gaps","flux","versions","operands"))
    need(previous["knowledgeSha256"]==pins["knowledge"]["sha256"]
         and previous["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
         and not previous["completeGithubTransferVerified"] and not previous["finalKnowledgeAccepted"]
         and all(d["nativeExecutions"]==d["scientificClosures"]==0 for d in (phase,gaps,flux,versions,operands))
         and err["nativeExecutions"]==0,"Unexpected predecessor or experiment scope")
    need(err["baselineReceiptsReproduced"]==3 and err["summary"]["bothPerVisit"]["paired"]==57
         and err["summary"]["bothPerVisit"]["unequalSigns"]==0 and phase["uniqueFitsVerified"]==8
         and len(phase["results"])==192 and gaps["phaseReplayReproduced"] and not gaps["scienceFluxCompared"]
         and len(gaps["results"])==768 and flux["phaseReplayReproduced"] and flux["simulatedConfigurations"]==768,
         "Unexpected ACS coverage")

    def index(rows, arm):
        return {(r["case"],r["seed"]):r["expected"] for r in rows if r["arm"]==arm}
    reference=index(versions["replies"],"v325")
    need(len(reference)==33 and all(index(operands["replies"],arm)==reference
         for arm in ("canonical","exchanged")),"Different deterministic semantics across adapter arms")
    need(all(len(d["replies"])==66 and d["independentConfirmatoryUnits"]==d["paidProviderCalls"]==0
             for d in (versions,operands))
         and sum(p["labelChanged"] for p in operands["pairs"])==15
         and not any(p["expectedChanged"] for p in operands["pairs"]),"Unexpected inference scope")

    evidence=dict(
        drizzle=dict(references=["err","phase","gaps","flux"],
            weightsOnCommonSupport=err["summary"],phaseGeometry=phase["summary"],
            artificialColumnGaps=gaps["separatedMinusSame"],syntheticSourceFlux=flux["summary"],
            limit="Geometry-only interventions do not establish native CFA drizzle performance. A geometrically filled pixel can still lack redundant exposures."),
        localModel=dict(references=["versions","operands"],knowledgeVersionSummary=versions["summary"],
            equivalentOperandSummary=operands["summary"],equivalenceLabelChanges=15,equivalencePairs=33,
            limit="Same model and known cases with three seeds. No independent confirmatory sample or production risk estimate."),
    )
    refs={"CFA_DITHER_DRIZZLE/2":["phase","gaps","flux"],"CFA_DITHER_DRIZZLE/3":["err","phase","gaps","flux"],
          "VERSION_BACKEND/1":["versions"],"VERSION_BACKEND/2":["operands"],
          "VERSION_BACKEND/3":["versions","operands"]}
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V326",baseVersion=parent["baseVersion"],
        parentSha256=pins["knowledge"]["sha256"],delivery=parent["delivery"],dependencies=parent["dependencies"],
        scientificClosures=0,finalKnowledgeAccepted=False,additions=evidence))
    ledger=deepcopy(previous)
    found=set()
    for row in ledger["axes"]:
        name=row["id"]
        if name in refs:
            need(row["open"] and "additionalEvidenceV326" not in row,"Unexpected axis state")
            row["additionalEvidenceV326"]=dict(references=refs[name],statusChanged=False)
            found.add(name)
    need(found==refs.keys(),"Missing axes")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V326",previousLedgerSha256=pins["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(),scientificClosuresAdded=0,
                  reconciliationV326=dict(sources=pins,criteriaSupplemented=sorted(found)))
    recovered=deepcopy(ledger)
    for row in recovered["axes"]:
        if row["id"] in found:
            del row["additionalEvidenceV326"]
    del recovered["reconciliationV326"]
    for key in ("schema","previousLedgerSha256","knowledgeSha256","scientificClosuresAdded"):
        recovered[key]=previous[key]
    need(recovered==previous,"Unexpected change outside the reconciliation")
    output.mkdir()
    for name,raw in (("conoscenza-v326.json",knowledge),("rendiconto-v326.json",encode(ledger))):
        with (output/name).open("xb") as stream:
            stream.write(raw)
        print(name,sha256(raw).hexdigest())

if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
