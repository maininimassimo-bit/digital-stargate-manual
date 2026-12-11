"""Reconcile the M20 resampling and joint-fit evidence with BKL-046 v287."""
from hashlib import sha256
import json
from pathlib import Path
import sys

INDEX = "f3ea660baf0d17d96e6237d872e89c8bd66fd939fe2eef3ee3ff846d75fd0849"
PROPAGATION = "ztfSingleAndComposedBilinearCovariance"
STACK = "ztfWeightedWcsStackCovariance"
JOINT = "ztfOriginalPixelFitTransferM20Orion"
LINKS = {
    "CFA_DITHER_DRIZZLE/3": [STACK],
    "NOISE_FLUX/2": [STACK],
    "NOISE_FLUX/3": [PROPAGATION, STACK, JOINT],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": [PROPAGATION, STACK, JOINT],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": [PROPAGATION, STACK, JOINT],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": [PROPAGATION, STACK, JOINT],
}


def demand(valid, error):
    if not valid:
        raise ValueError(error)

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False,ensure_ascii=False)+"\n").encode()

def pinned(path, expected):
    raw = path.read_bytes()
    demand(sha256(raw).hexdigest()==expected,f"{path.name}: changed bytes")
    return json.loads(raw.decode("utf-8-sig"))

def pair_keys(rows):
    return [(row["bright"],row["dark"]) for row in rows]

def verify_parent(ledger, knowledge, sources):
    demand(ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V287"
           and knowledge["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V287"
           and ledger["knowledgeSha256"]==sources["knowledge"]["sha256"],"Parent mismatch")
    demand(ledger["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
                                   scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
           and len(ledger["axes"])==25 and all(row["open"] for row in ledger["axes"])
           and len({row["id"].partition("/")[0] for row in ledger["axes"]})==7
           and len(ledger["ownerCriteria"])==19
           and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
           and not ledger["completeGithubTransferVerified"] and not ledger["finalKnowledgeAccepted"]
           and not knowledge["finalKnowledgeAccepted"] and not knowledge["scientificClosures"],
           "Parent scope differs")



def summarize(data,sources):
    single,composed,stack,joint,orion=(data[k] for k in ("single","composed","stack","joint","orion"))
    demand(all(v["nativeExecutions"]==v["scientificClosures"]==0 for v in data.values()),"Scope promoted")
    keys=pair_keys(single["pairs"])
    demand(len(keys)==5 and len(set(keys))==5 and all(pair_keys(v["pairs"])==keys for v in (composed,stack,joint)),
           "M20 scope differs")
    extra=[(r["first"],r["second"]) for r in orion["pairs"]]
    demand(len(extra)==2 and len({v for pair in extra for v in pair})==4
           and not {v for pair in extra for v in pair}&{v for pair in keys for v in pair},"Orion roster changed")
    for later,pin,earlier in (
        ("composed","singleInterpolationReport","single"), ("stack","composedInterpolationReport","composed"),
        ("joint","wcsStackReport","stack"), ("orion","m20Joint","joint"),
    ):
        demand(data[later]["pins"][pin]==sources[earlier]["sha256"],"Evidence derivation link differs")
    demand(composed["equalNetDisplacementControls"] and stack["supportIdenticalAcrossWeightsAndBothReferenceGrids"]
           and joint["previousStackExactReplay"] and joint["identicalInputPixelsWithinReferenceGrid"]
           and orion["identicalInputPixelsWithinReferenceGrid"],"Scope safeguards missing")
    demand(all(a["commonPositions"]==b["commonPositions"]
               for a,b in zip(stack["pairs"],joint["pairs"],strict=True)),"Joint-fit support differs")
    demand(all(v["positions"]==768 for v in single["summary"].values())
           and all(v["positions"]==574 for v in composed["summary"].values()),"Noise denominator differs")
    demand(all(v["positions"]==332 for grid in joint["summary"].values() for v in grid.values())
           and all(v["positions"]==581 for grid in orion["summary"].values() for v in grid.values()),
           "Matched-fit denominator differs")
    return {
        PROPAGATION:dict(sources=[sources[k] for k in ("single","composed")],
                         oneStep=single["summary"], equalNetDisplacement=composed["summary"],
                         preExistingInputNoiseCovarianceMeasured=False,
                         sourcePhotonNoiseIncluded=False),
        STACK:dict(sources=[sources["stack"]], commonStampPositions=332,
                   resultsByReferenceGrid=stack["summary"], numberOfInputExposures=2,
                   sameUnflaggedSupportForAllWeights=True, controlledCoverageHolesOrCfaMeasured=False),
        JOINT:dict(sources=[sources[k] for k in ("joint","orion")], m20=joint["summary"],
                   orion=orion["summary"], distinctOrionExposurePairs=2,
                   matchedPhotometricAndBackgroundModel=True,sameInstrumentAndFilter=True,
                   generalizationToPixInsightEstablished=False),
    }


def main(index, inputs, output):
    sources = pinned(index,INDEX)
    data = {n:pinned(inputs/f"{n}.json",value["sha256"]) for n,value in sources.items()}
    ledger,parent=data.pop("ledger"),data.pop("knowledge")
    verify_parent(ledger,parent,sources)
    findings=summarize(data,sources)
    linked=set()
    for rows in (ledger["axes"],ledger["ownerCriteria"]):
        for row in rows:
            if row["id"] in LINKS:
                linked.add(row["id"])
                row["additionalEvidenceV288"]=dict(references=LINKS[row["id"]],statusChanged=False)
    demand(linked==set(LINKS),"Unresolved requirement link")
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V288",baseVersion=parent["baseVersion"],
                          delivery=parent["delivery"],parentSha256=sources["knowledge"]["sha256"],
                          additions=findings,finalKnowledgeAccepted=False,scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V288",previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(),scientificClosuresAdded=0,
                  reconciliationV288=dict(sources=sources,findings=findings,criteriaSupplemented=sorted(linked)))
    output.mkdir()
    for name,payload in (("conoscenza-v288.json",knowledge),("rendiconto-v288.json",encode(ledger))):
        with (output/name).open("xb") as writer:
            writer.write(payload)
        print(name,sha256(payload).hexdigest())

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))

