"""Reconcile the M20 observing-background and recovery evidence with BKL-046 v285."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median
import sys

INDEX = "e87fa6a48d9a46e754b137fd1c0b85696e048b71fb0960bd58d04ff58ed80fb2"
SKY = "m20IndependentLunarBackground"
DEPTH = "m20PipelinePointSourceDepth"
CAT = "m20CatalogRecoveryAndQuality"
INJECT = "m20TargetedAndBlindInjection"
LINKS = {
    "DIFFUSE_BACKGROUND/2": [SKY, DEPTH],
    "NOISE_FLUX/1": [DEPTH, INJECT],
    "NOISE_FLUX/2": [SKY, DEPTH, INJECT],
    "PSF_PIXEL/4": [CAT, INJECT],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": [SKY, DEPTH, CAT, INJECT],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": [SKY, DEPTH, CAT, INJECT],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": [SKY, DEPTH, CAT, INJECT],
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
    demand(ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V285"
           and knowledge["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V285"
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
    geometry, sky, depth, retention, catalog, forced, blind = (
        data[k] for k in ("geometry","pairedSky","depth","retention","catalog","forced","blind"))
    demand(all(v["nativeExecutions"]==v["scientificClosures"]==0 for v in data.values()),"Scope promoted")
    sky = sky["report"]["strict"]
    names = pair_keys(sky["pairs"])
    demand(sky["complete"]==sky["positive"]==len(set(names))==len(names)==5
           and len({v[:8] for pair in names for v in pair})==10
           and geometry["nights"]==9 and not geometry["weatherIndependentlyMeasured"],"Sky scope differs")
    demand(names==pair_keys(catalog["pairs"])==pair_keys(forced["pairs"])==pair_keys(blind["pairs"])==
           [(row["bright"]["ref"],row["dark"]["ref"]) for row in depth["pairs"]],"Unexpected joins")
    partial = [row for row in forced["pairs"] if row.get("missing")]
    demand(len(partial)==2 and not forced["sourcePhotonNoiseAdded"]
           and blind["sourcePhotonNoiseAdded"],"Injection scope differs")
    cat_195 = []
    for row in catalog["pairs"]:
        demand(not row["missing"],"New catalog missing")
        metrics={}
        for radius, group in row["counts"].items():
            interval=next(x for x in group if x["magRange"]==[19.5,20])
            demand(interval["reference"]==542,"Changed PS1 denominator")
            deltas = {key:100*(interval["bright"][key]-interval["dark"][key])/interval["reference"]
                      for key in ("matched","cleanSnr5")}
            demand(max(deltas.values())<0,"Sign differs")
            metrics[radius]=deltas
        cat_195.append(metrics)
    injection_205=[]
    for row in blind["pairs"]:
        sides=[next(x for x in row["cases"][side]["rows"] if x["magnitude"]==20.5)
               for side in ("bright","dark")]
        n=row["commonPositions"]
        demand(all(len(x["recovered"])==3 and max(x["recovered"])<=n for x in sides),"Replicate mismatch")
        delta=100*(mean(sides[0]["recovered"])-mean(sides[1]["recovered"]))/n
        demand(delta<0,"Injection sign differs")
        injection_205.append(dict(pair=[row["bright"],row["dark"]],positions=n,deltaPp=delta))
    retention_bin=next(x for x in retention["results"] if x["range"]==[18,18.5])
    demand(pair_keys(retention_bin["pairs"])==names and retention_bin["referenceCount"]==1085,
           "Changed Zubercal denominator")
    return {
        SKY: dict(sources=[sources[k] for k in ("geometry","pairedSky")],
                  olderSampleNights=geometry["nights"], prospectivelyPaired2019=len(names),
                  brighterSkyPairs=sky["positive"], medianSkyIncreaseDn=sky["medianDifferenceDn"],
                  extinctionIndependentlyMeasured=False, additiveGradientSeparatedFromMultiplicative=False),
        DEPTH: dict(sources=[sources["depth"]], same2019Pairs=len(names), summary=depth["summary"],
                    pipelineInputsReconstructArchive=True, independentSensitivityCurveMeasured=False),
        CAT: dict(sources=[sources[k] for k in ("retention","catalog")], matchedPairs=len(names),
                  zubercalReferenceCount=retention_bin["referenceCount"],
                  zubercalR18To185MedianAnyDeltaPp=retention_bin["medianAnyDeltaPp"],
                  zubercalR18To185MedianStrictDeltaPp=retention_bin["medianDeltaPp"],
                  ps1R195To20Denominator=542, ps1AllRadii=cat_195,
                  ps1OneArcsecMedianDeltaPp={key:median(x["1.0"][key] for x in cat_195)
                                            for key in ("matched","cleanSnr5")},
                  crowdedCompletenessMeasured=False),
        INJECT: dict(sources=[sources[k] for k in ("forced","blind")],
                     forcedPairs=len(names)-len(partial), blindPairs=len(names),
                     blindR205=injection_205, blindR205MedianDeltaPp=median(x["deltaPp"] for x in injection_205),
                     asymmetricEmpiricalPsfUsed=False, pixInsightDetectorEquivalenceEstablished=False),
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
                row["additionalEvidenceV286"]=dict(references=LINKS[row["id"]],statusChanged=False)
    demand(linked==set(LINKS),"Unresolved requirement link")
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V286",baseVersion=parent["baseVersion"],
                          delivery=parent["delivery"],parentSha256=sources["knowledge"]["sha256"],
                          additions=findings,finalKnowledgeAccepted=False,scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V286",previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(),scientificClosuresAdded=0,
                  reconciliationV286=dict(sources=sources,findings=findings,criteriaSupplemented=sorted(linked)))
    output.mkdir()
    for name,payload in (("conoscenza-v286.json",knowledge),("rendiconto-v286.json",encode(ledger))):
        with (output/name).open("xb") as writer:
            writer.write(payload)
        print(name,sha256(payload).hexdigest())

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))

