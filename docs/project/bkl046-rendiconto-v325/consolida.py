"""Append saturated-core alignment sensitivity to the BKL-046 knowledge."""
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
    names=["ngc288Fixed","ngc104Fixed","gaia","empirical","robust"]
    parent,previous=(documents[name] for name in ("knowledge","ledger"))
    ngc288,ngc104,gaia,empirical,robust=(documents[name] for name in names)
    need(previous["knowledgeSha256"]==pins["knowledge"]["sha256"]
         and previous["coverage"]==dict(criteria=14521,ownerCriteriaOpen=19,requirements=4920,
            scientificAxesOpen=25,scientificClosures=0,scientificFamiliesOpen=7)
         and not previous["completeGithubTransferVerified"] and not previous["finalKnowledgeAccepted"]
         and all(documents[name]["nativeExecutions"]==documents[name]["scientificClosures"]==0 for name in names),
         "Unexpected predecessor or source scope")
    need(ngc288["baselineReproduced"] and ngc288["strictCommonSupport"]==26
         and ngc288["perturbationInsufficientSupport"]==18
         and ngc104["baselineReproduced"] and [r["commonSupportCases"] for r in ngc104["summary"]]==[2,0]
         and gaia["publishedFitReproduced"] and gaia["heldAnchors"]==1327
         and empirical["baselineReproduced"] and robust["empiricalReplayReproduced"],
         "Unexpected experiment scope")

    def index(rows):
        result={(r["root"],r["source"],r["donor"],r["reference"],tuple(r["skyAnnulusPx"])):r for r in rows}
        need(len(result)==len(rows),"Duplicate comparison cases")
        return result

    first,second=index(empirical["trials"]),index(robust["trials"])
    need(first.keys()==second.keys() and len(first)==164,"Comparison identities differ")
    for mode in ("tileMedians","directionalRepresentatives"):
        common_first={key for key,row in first.items()
                      if row.get("scenarios",{}).get(mode,{}).get("status")=="MEASURED"}
        common_second={key for key,row in second.items()
                       if row.get("scenarios",{}).get(mode,{}).get("status")=="MEASURED"}
        need(common_first==common_second,"Held-reference support cohorts differ")
        for key in common_first:
            a,b=first[key]["scenarios"][mode],second[key]["scenarios"][mode]
            need(a["commonPixels"]==b["commonPixels"] and a["testedVectors"]==b["testedVectors"],
                 "Changed common support or stress roster")
    evidence=dict(
        references=names,
        ngc288Fixed=dict(strictCommonSupport=ngc288["strictCommonSupport"],
                         insufficientCommonSupport=ngc288["perturbationInsufficientSupport"],
                         summary=ngc288["summary"]),
        ngc104Fixed=dict(sourceCount=ngc104["sourceCount"],summary=ngc104["summary"]),
        gaia=dict(heldAnchors=gaia["heldAnchors"],byChip=[
            dict(exposure=row["exposure"],chip=row["chip"],matches=row["matchedAnchors"],
                 radialPercentilesPx=row["radialPercentilesPx"],
                 countsBeyondStressRadius=row["countsBeyondStressRadius"],
                 regionalMedianRadiusP90Px=row["regionalMedianRadiusP90Px"]) for row in gaia["groupedByExposureChip"]]),
        measuredDonorShifts=empirical["summary"],
        donorOnlyRobustSelection=robust["summary"],
        supportedDecision="Check common aperture and saturation-trail support before comparing any blend. In NGC 288 the reference-blind robust choice partly recovers flux performance at the cost of a larger boundary residual.",
        limits=["The perturbations sample measured anchor residuals but are not uncertainty intervals for individual saturated targets.",
                "NGC 104 contributes one source and one nominally usable long exposure.",
                "The tests use offline recomposition and fixed short references. Native and wider scientific validation remain open."])
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V325",baseVersion=parent["baseVersion"],
        parentSha256=pins["knowledge"]["sha256"],delivery=parent["delivery"],dependencies=parent["dependencies"],
        scientificClosures=0,finalKnowledgeAccepted=False,additions=dict(saturationDonorRegistration=evidence)))
    ledger=deepcopy(previous)
    axes=[row for row in ledger["axes"] if row["id"]=="SATURATION_BLEND/4"]
    need(len(axes)==1 and axes[0]["open"] and "additionalEvidenceV325" not in axes[0],"Unexpected axis state")
    axes[0]["additionalEvidenceV325"]=dict(references=names,statusChanged=False)
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V325",previousLedgerSha256=pins["ledger"]["sha256"],
                  knowledgeSha256=sha256(knowledge).hexdigest(),scientificClosuresAdded=0,
                  reconciliationV325=dict(sources=pins,criteriaSupplemented=["SATURATION_BLEND/4"],
                      scope="Gaia donor perturbations and reference-blind selection under common support"))
    recovered=deepcopy(ledger)
    for row in recovered["axes"]:
        if row["id"]=="SATURATION_BLEND/4":
            del row["additionalEvidenceV325"]
    del recovered["reconciliationV325"]
    for key in ("schema","previousLedgerSha256","knowledgeSha256","scientificClosuresAdded"):
        recovered[key]=previous[key]
    need(recovered==previous,"Unexpected change outside the reconciliation")
    output.mkdir()
    for name,raw in (("conoscenza-v325.json",knowledge),("rendiconto-v325.json",encode(ledger))):
        with (output/name).open("xb") as stream:
            stream.write(raw)
        print(name,sha256(raw).hexdigest())

if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
