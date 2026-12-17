"""Reconcile conditional MUSE covariance and ZTF background evidence."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def need(condition,message):
    if not condition:
        raise ValueError(message)


def main(root,out):
    inputs=json.loads((root/"fonti.json").read_text(encoding="utf-8-sig"))
    docs={}
    for name,(_,_,expected) in inputs.items():
        raw=(root/"fonti"/(name+".json")).read_bytes()
        need(digest(raw)==expected,"SOURCE:"+name)
        docs[name]=json.loads(raw)
    parent,previous=docs["knowledge"],docs["ledger"]
    names=("m20Line","background","museLine","museSpatial","museCombined")
    need(previous["knowledgeSha256"]==inputs["knowledge"][2] and len(previous["axes"])==25
         and len(previous["ownerCriteria"])==19 and not previous["finalKnowledgeAccepted"]
         and all(docs[k]["scientificClosures"]==docs[k]["nativeExecutions"]==0 for k in names),"EVIDENCE_SCOPE")
    line=docs["m20Line"]
    checks=docs["background"]
    joint=docs["museLine"]
    spatial=docs["museSpatial"]
    combined=docs["museCombined"]
    need(line["shassaPixels"]==252 and not line["independentLineValidation"] and
         sum(rows["total"] for rows in checks["result"].values())==112 and
         joint["epochComparisons"]==40 and len(spatial["results"])==12 and len(combined["results"])==36,
         "RESULT_RECONCILIATION")
    uncertainty=[r["jointConditionalSigma"] for item in joint["results"] for r in item["passband"]]
    correlations=[item["epochCorrelation"][a][b] for item in joint["results"] for a in range(4) for b in range(a)]
    evidence=dict(m20Line=dict(ratio=line["modeledRPerNbLineAdu"],
         correlations={k:v["rank"]["NB659/ZTF-r"]["all"] for k,v in line["result"]["headerOverlap"]["models"].items()}),
         geometryGuard={field:rows["summary"] for field,rows in checks["result"].items()},
         jointLineCovariance=dict(epochComparisons=40,conditionalSigma=[min(uncertainty),max(uncertainty)],
                                  minimumSharedFitEpochCorrelation=min(correlations)),
         heldWindowSpatial=spatial["summary"],heldWindowSeparable=combined["summary"],
         limits=["The modeled line removal does not isolate a calibrated continuum.",
                 "The geometric forecast does not eliminate false acceptance in the independent field.",
                 "Local AR1 line errors and held continuum covariance tests are conditional. They cannot be treated as independent multipliers."])
    references={"FILTER_COLOR/4":["m20Line","museLine"],"DIFFUSE_BACKGROUND/3":["m20Line","background"],
                "NOISE_FLUX/3":["museLine","museSpatial","museCombined"]}
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V321",baseVersion=parent["baseVersion"],
                  parentSha256=inputs["knowledge"][2],delivery=parent["delivery"],dependencies=parent["dependencies"],
                  scientificClosures=0,finalKnowledgeAccepted=False,
                  additions=dict(continuumSensitivityAndConditionalCovariance=evidence)))
    ledger=deepcopy(previous)
    touched=set()
    for axis in ledger["axes"]:
        name=axis["id"]
        if name in references:
            need("additionalEvidenceV321" not in axis and name not in touched,"AXIS_STATE:"+name)
            axis["additionalEvidenceV321"]=dict(references=references[name],statusChanged=False)
            touched.add(name)
    need(touched==references.keys(),"AXIS_ROSTER")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V321",previousLedgerSha256=inputs["ledger"][2],
                  knowledgeSha256=digest(knowledge),scientificClosuresAdded=0,
                  reconciliationV321=dict(sources=inputs,criteriaSupplemented=list(references),
                                          dependencies=parent["dependencies"]))
    reverse=deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] in touched:
            del axis["additionalEvidenceV321"]
    del reverse["reconciliationV321"]
    for key in ("schema","previousLedgerSha256","knowledgeSha256","scientificClosuresAdded"):
        reverse[key]=previous[key]
    need(reverse==previous,"UNSCOPED_CHANGE")
    out.mkdir()
    for name,data in (("conoscenza-v321.json",knowledge),("rendiconto-v321.json",encode(ledger))):
        with (out/name).open("xb") as stream:
            stream.write(data)
        print(name,digest(data))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
