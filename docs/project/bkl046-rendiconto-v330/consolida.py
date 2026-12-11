"""Bind M8 chromatic PSF and local background evidence to the BKL-046 ledger."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(report):
    return (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def flatten(detectors):
    return [row for detector in detectors.values() for row in detector.values()]


def main(root, output):
    pins = json.loads((root / "fonti.json").read_bytes())
    inputs = {}
    for name,pin in pins.items():
        raw=(root/"fonti"/f"{name}.json").read_bytes()
        need(sha256(raw).hexdigest()==pin["sha256"],"SOURCE:"+name)
        inputs[name]=json.loads(raw)
    knowledge,ledger=(inputs[k] for k in ("knowledge","ledger"))
    need(knowledge["schema"]=="BKL046_KNOWLEDGE_ADDENDUM_V329"
         and ledger["schema"]=="BKL046_RESIDUAL_LEDGER_V329"
         and ledger["knowledgeSha256"]==pins["knowledge"]["sha256"]
         and not ledger["completeGithubTransferVerified"]
         and not ledger["finalKnowledgeAccepted"],"PARENT_V329")
    need(ledger["coverage"]==dict(criteria=14521,requirements=4920,ownerCriteriaOpen=19,
                                  scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
         and all(row["status"]=="NOT_YET_SATISFIED" for row in ledger["ownerCriteria"])
         and len(ledger["ownerCriteria"])==19 and len(ledger["axes"])==25
         and all(row["open"] for row in ledger["axes"]),"COVERAGE")
    stars,kernels,diffuse,absolute,synthetic,background=(
        inputs[k] for k in ("stars","kernels","diffuse","absolute","synthetic","background"))
    need(all(row["nativeExecutions"]==row["scientificClosures"]==0
             for row in (stars,kernels,diffuse,absolute,background)),"EVIDENCE_SCOPE")
    need(not stars["diffuseTransferQualified"] and not stars["absoluteFourArcsecResponseQualified"]
         and kernels["targetIsPerCcdBroadestTrainingBand"] and not kernels["absoluteFourArcsecResponseQualified"]
         and kernels["pins"]["BKL046-M8-VPHAS-PSF-20261207/riscontro.json"]==pins["stars"]["sha256"]
         and diffuse["inputTransferSha256"]==pins["kernels"]["sha256"]
         and diffuse["sourceSupportShared"] and diffuse["ztfScaleAndVisitsUnchanged"]
         and not diffuse["absolutePsfOrDiffuseCalibrationQualified"],"DIFFUSE_CHAIN")
    measured=stars["ccds"]
    need(len(measured)==len(kernels["kernels"])==6 and set(measured)==set(kernels["kernels"])
         and stars["heldFolds"]==12 and all(row["status"]=="MEASURED" for row in measured.values())
         and stars["numberOfImprovedFoldsByAperture"]==[10,10,6],
         "RELATIVE_PSF")
    relative=dict(references=["stars","kernels"],sixCcdCount=len(measured),
                  threeBandMatchedStars=sum(row["acceptedMatchedStars"] for row in measured.values()),
                  heldFolds=stars["heldFolds"],aperturesNativePixels=stars["aperturesNativePixels"],
                  improvedFolds=stars["numberOfImprovedFoldsByAperture"],
                  pairedSampleCentersBefore=kernels["nativeThreeBandQuality90"],
                  pairedSampleCentersAfter=kernels["commonThreeBandKernelSupport"],
                  absoluteFourArcsecQualified=False)
    pairs={}
    labels=("NB659/ZTF2018","NB659/ZTF2019","ZTF2018/ZTF2019")
    for field,levels in diffuse["shassaFields"].items():
        pairs[field]={}
        for level,panel in levels.items():
            first,second=(panel[mode] for mode in ("native","matched"))
            need(all(first[k]==second[k] for k in ("cells","pixels","samples","visitIds"))
                 and first["pixels"]<250,"EXACT_COMMON_SUPPORT")
            scores={role:{label: values["results"]["MAGZP_relative_background"]["models"]["plane+r+i"]["rank"][label]["all"]
                          for label in labels} for role,values in panel.items()}
            pairs[field][level]=dict(pixels=first["pixels"],cells=first["cells"],samples=first["samples"],ranks=scores)
    need(set(pairs)=={"119","153"} and all(set(variant)=={"1","2"} for variant in pairs.values()),
         "DIFFUSE_PANELS")
    need(absolute["pins"]["BKL046-M8-VPHAS-PSF-20261207/riscontro.json"]==pins["stars"]["sha256"]
         and absolute["referencePixelIntegratedCircularGaussian"] and absolute["targetFwhmArcsec"]==4
         and absolute["tolerance"]==dict(medianAbsoluteBias=.03,p90AbsoluteError=.08,minimumHeldStars=8)
         and synthetic["sourceSha256"]==background["inputDriverSha256"]
         and background["inputReportSha256"]==pins["absolute"]["sha256"]
         and background["constantBaselineReplayed"] and not background["referenceVphasZtfPsfQualified"],
         "ABSOLUTE_CHAIN")
    counts={}
    for band, detector in dict(absolute["visual"],ztf=absolute["transient"]).items():
        folds=flatten(detector)
        valid=[x for x in folds if x["status"]!="INSUFFICIENT_HELD_STARS"]
        passing=sum(x["status"]=="WITHIN_TOLERANCE" for x in valid)
        need(len(folds)==12 and passing==dict(ha=2,r=8,i=6,ztf=12)[band],"ABSOLUTE_FOLDS")
        counts[band]=dict(measurable=len(valid),attempted=len(folds),withinTolerance=passing,
                          maxP90=max(max(row["p90AbsoluteError"]) for row in valid))
    positives=[r["maxAbsoluteFractionError"] for r in synthetic["cases"] if r["case"]=="matching"]
    negatives=[r["maxAbsoluteFractionError"] for r in synthetic["cases"] if r["case"]=="incorrect_kernel"]
    need(len(positives)==len(negatives)==6 and max(positives)<.03<min(negatives),"SYNTHETIC_CONTROLS")
    background_summary={}
    for band,detector in background["visual"].items():
        fits=flatten(detector)
        paired=[x for x in fits if "paired" in x]
        modes={}
        for mode in ("constant","plane","quadratic"):
            outputs=[row["paired"][mode] for row in paired]
            p90=[max(row["p90AbsoluteError"]) for row in outputs]
            modes[mode]=dict(withinTolerance=sum(row["withinTolerance"] for row in outputs),
                             medianOfFoldMaxP90=median(p90),worstP90=max(p90))
        need(len(fits)==12 and len(paired)==(9 if band=="ha" else 12),"PAIRED_ROSTER")
        background_summary[band]=dict(pairedFolds=len(paired),estimators=modes)
    evidence=dict(m8RelativeStellarPsf=relative,
                  m8DiffuseIdenticalSupport=dict(references=["kernels","diffuse"],panels=pairs,
                      calibratedAbsoluteFlux=False,sameSkyAcrossShassaGrids=True),
                  m8NominalFourArcsec=dict(references=["absolute","synthetic"],folds=counts,
                      biggestSyntheticCorrectError=max(positives), smallestSyntheticWrongError=min(negatives),
                      jointVphasZtfReferenceQualified=False),
                  m8LocalBackground=dict(references=["background"],byBand=background_summary,
                      diffuseSignalPreservationVerified=False))
    knowledge_raw=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V330",baseVersion=knowledge["baseVersion"],
                              parentSha256=pins["knowledge"]["sha256"],delivery=knowledge["delivery"],
                              dependencies=knowledge["dependencies"],scientificClosures=0,
                              finalKnowledgeAccepted=False,additions=evidence))
    links={
        "FILTER_COLOR/1":["diffuse"],
        "FILTER_COLOR/3":["stars","kernels","diffuse","absolute","synthetic","background"],
        "FILTER_COLOR/4":["diffuse","background"],
        "PSF_PIXEL/3":["stars","absolute","background"],
    }
    axes=[]
    matched=set()
    for previous in ledger["axes"]:
        axis=dict(previous)
        key=axis["id"]
        if key in links:
            need("additionalEvidenceV330" not in axis,"EXISTING_EVIDENCE")
            axis["additionalEvidenceV330"]=dict(references=links[key],statusChanged=False)
            matched.add(key)
        need({k:v for k,v in axis.items() if k!="additionalEvidenceV330"}==previous,"AXIS_STATE_CHANGED")
        axes.append(axis)
    need(matched==links.keys(),"AXIS_BINDING")
    updated=dict(ledger,schema="BKL046_RESIDUAL_LEDGER_V330",axes=axes,
                 previousLedgerSha256=pins["ledger"]["sha256"],knowledgeSha256=sha256(knowledge_raw).hexdigest(),
                 scientificClosuresAdded=0,reconciliationV330=dict(sources=pins,criteriaSupplemented=sorted(matched),
                 jointFourArcsecResponseAccepted=False, absolutePhotometryAccepted=False))
    output.mkdir()
    for name,raw in (("conoscenza-v330.json",knowledge_raw),("rendiconto-v330.json",encode(updated))):
        with (output/name).open("xb") as file:
            file.write(raw)
        print(name,sha256(raw).hexdigest())


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
