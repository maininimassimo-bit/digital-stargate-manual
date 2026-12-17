"""Reconcile the M20 PSF and blending evidence with BKL-046 v286."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median
import sys

INDEX = "de0925f7c883c073dd727550b9204fa04941cf1e3fd3a9194425680aa6ede094"
KERNEL = "m20RecoveryAcrossPsfAndDetector"
BLEND = "m20BlindVersusPriorPositionDeblend"
ERROR = "m20AstrometricErrorAndCompanionLeakage"
LINKS = {
    "PSF_PIXEL/1": [KERNEL],
    "PSF_PIXEL/2": [KERNEL, ERROR],
    "PSF_PIXEL/4": [BLEND, ERROR],
    "SATURATION_BLEND/2": [BLEND, ERROR],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_04": [KERNEL, BLEND, ERROR],
    "OWNER_FINAL_CONSOLIDATED_KNOWLEDGE_FILE_05": [KERNEL, BLEND, ERROR],
    "OWNER_FINAL_COMPLETE_GITHUB_TRANSFER_03": [KERNEL, BLEND, ERROR],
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
    demand(ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V286"
           and knowledge["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V286"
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
    empirical,crossed,blind,exact,offset,ghost=(data[k] for k in ("empirical","crossed","blind","exact","offset","ghost"))
    demand(all(v["nativeExecutions"]==v["scientificClosures"]==0 for v in data.values()),"Scope promoted")
    keys=pair_keys(empirical["pairs"])
    demand(len(keys)==5 and len(set(keys))==5 and all(pair_keys(v["pairs"])==keys for v in data.values()),
           "Pair scope differs")
    for later,pin,earlier in (
        ("crossed","priorEmpirical","empirical"), ("blind","crossedDetectorReport","crossed"),
        ("exact","blindBlendReport","blind"), ("offset","exactPositionReport","exact"),
        ("ghost","astrometricErrorReport","offset"),
    ):
        demand(data[later]["pins"][pin]==sources[earlier]["sha256"],"Evidence derivation link differs")
    fingerprints=("depth","metadata","ps1","empiricalPsfIndex","recupero-maschere.json")
    demand(all(len({v["pins"][k] for v in data.values()})==1 for k in fingerprints),
           "Archived input bindings differ")
    demand(empirical["gaussianControlReplayExact"] and len(empirical["perVisitPsf"])==10
           and crossed["identicalPixelRealizationAcrossDetectors"]
           and blind["identicalTargetPhotonsAcrossScenes"] and exact["positionPriorsProvided"]
           and offset["exactPositionControlReplay"] and offset["identicalPixelsAcrossFits"]
           and ghost["previousArmsReplay"] and not ghost["targetPlanted"],"Expected controls absent")
    contrasts={}
    for profile in ("interpolatedGaussian","centerDaoPhot"):
        contrasts[profile]={}
        for detector in ("gaussian","daoPhot"):
            deltas=[]
            for row in crossed["pairs"]:
                bright,dark=[next(x for x in row["cases"][side]["rows"] if x["magnitude"]==20.5)
                             ["models"][profile][detector]["recovered"] for side in ("bright","dark")]
                demand(len(bright)==len(dark)==3,"Unexpected recovery repeats")
                deltas.append(100*(mean(bright)-mean(dark))/row["commonPositions"])
            contrasts[profile][detector]=dict(pairedDifferencesPp=deltas,medianDifferencePp=median(deltas))
    denominator=sum(row["commonPositions"] for row in blind["pairs"])*3
    demand(denominator==600 and all([r["commonPositions"] for r in v["pairs"]]==
                                   [r["commonPositions"] for r in blind["pairs"]]
                                   for v in (exact,offset,ghost)),"Blend position support changed")
    blend_results=[]
    ghost_results=[]
    for mag in (19.75,20.25):
        for sep in (2,4,6):
            def collect(report,side,key="magnitude"):
                return [next(x for x in row["cases"][side] if x["separationArcsec"]==sep and x[key]==mag)
                        for row in report["pairs"]]
            result=dict(magnitude=mag,separationArcsec=sep)
            false_positive=dict(absentTargetMagnitude=mag,separationArcsec=sep)
            for side in ("bright","dark"):
                blind_counts=[next(x for x in row["cases"][side]["rows"] if x["magnitude"]==mag)
                              ["scenes"][str(sep)]["both"] for row in blind["pairs"]]
                exact_counts=collect(exact,side)
                result[side]=dict(blindBothPeaks=sum(sum(x) for x in blind_counts),
                                  exactPriorBoth5Sigma=sum(x["both"] for r in exact_counts for x in r["doubleSource"]))
                astrometric=collect(offset,side)
                false=collect(ghost,side,"magnitudeIfTargetPresent")
                false_positive[side]={}
                for label in offset["perturbationsPixels"]:
                    measured=[x for r in false for x in r["companionOnly"][label]]
                    injected=[x for r in astrometric for x in r["doubleSource"][label]]
                    demand(len(measured)==len(injected)==15,"Astrometric repeat count differs")
                    false_positive[side][label]=dict(falseTargetCount=sum(x["apparentTarget5Sigma"] for x in measured),
                        medianAbsentTargetFluxFraction=median(x["medianGhostOverAbsentTarget"] for x in measured),
                        medianPlantedTargetBiasFraction=median(x["targetMedianBiasFraction"] for x in injected))
            blend_results.append(result)
            ghost_results.append(false_positive)
    return {
        KERNEL:dict(sources=[sources[k] for k in ("empirical","crossed")], psfStamps=10,
                    contrastR205=contrasts, detectorEquivalenceToPixInsightEstablished=False,
                    spatiallyVaryingPsfOrMoffatMeasured=False),
        BLEND:dict(sources=[sources[k] for k in ("blind","exact")], observationsPerCell=denominator,
                   separationMagnitudeResults=blend_results, sourceContrastMag=1.0,
                   extendedSourceOverlapOrSaturationMeasured=False),
        ERROR:dict(sources=[sources[k] for k in ("offset","ghost")], observationsPerCell=denominator,
                   astrometricOffsetPixels=offset["perturbationsPixels"], tests=ghost_results,
                   maxAdditivityErrorDn=ghost["maxLinearReplayDifferenceDn"],
                   estimatedPopulationFalseDiscoveryRate=False),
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
                row["additionalEvidenceV287"]=dict(references=LINKS[row["id"]],statusChanged=False)
    demand(linked==set(LINKS),"Unresolved requirement link")
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V287",baseVersion=parent["baseVersion"],
                          delivery=parent["delivery"],parentSha256=sources["knowledge"]["sha256"],
                          additions=findings,finalKnowledgeAccepted=False,scientificClosures=0))
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V287",previousLedgerSha256=sources["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(),scientificClosuresAdded=0,
                  reconciliationV287=dict(sources=sources,findings=findings,criteriaSupplemented=sorted(linked)))
    output.mkdir()
    for name,payload in (("conoscenza-v287.json",knowledge),("rendiconto-v287.json",encode(ledger))):
        with (output/name).open("xb") as writer:
            writer.write(payload)
        print(name,sha256(payload).hexdigest())

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))

