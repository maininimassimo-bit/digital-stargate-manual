"""Reconcile the 18-visit M20 diffuse and disjoint-repeat evidence."""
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
    need(previous["knowledgeSha256"]==inputs["knowledge"][2] and len(previous["axes"])==25
         and len(previous["ownerCriteria"])==19 and not previous["finalKnowledgeAccepted"],"PARENT_STATE")
    names=("coverage","stellar","diffuse","split","proxy")
    need(all(docs[name]["scientificClosures"]==docs[name]["nativeExecutions"]==0 for name in names),
         "EVIDENCE_SCOPE")
    coverage=docs["coverage"]["result"]
    stellar=docs["stellar"]["result"]
    diffuse=docs["diffuse"]["result"]
    split=docs["split"]["result"]
    proxy=docs["proxy"]["result"]
    need(coverage["combined"]["2"]["shassaPixels"]==diffuse["shassaPixels"]==252
         and coverage["crossYear"]["shassaPixels"]==247 and stellar["jointStars"]==110
         and split["maxCoverage"]["shassaPixels"]==250 and split["maxCoverage"]["status"]=="MEASURED",
         "RESULT_RECONCILIATION")
    need(docs["proxy"]["previousSupport"]==252,"PROXY_SUPPORT")
    index=8
    mag=[entry["aperture5"] for entry in stellar["comparisons"].values()]
    medians={k:sorted(row[k]["medianAbs"] for row in mag)[index] for k in ("header","greyHeld","planeHeld")}
    references={"PSF_PIXEL/3":list(names),"FILTER_COLOR/3":["stellar","diffuse","split","proxy"],
                "DIFFUSE_BACKGROUND/3":["coverage","diffuse","split","proxy"]}

    def residual(metrics):
        return metrics["headerOverlap"]["models"]["planeAndRI"]["rank"]["NB659/ZTF-r"]

    evidence=dict(coverage=dict(allVisitShassa=252,crossEpochShassa=247,minimumShassa=250),
                  stellar=dict(stars=110,medianOfVisitMedianAbsoluteMagAt5Arcsec=medians),
                  diffuse=dict(shassaPixels=252,samples=diffuse["samples"],residual=residual(diffuse["metrics"])),
                  disjoint=dict(pixels=250,stableSign=[residual(item) for item in split["maxCoverage"]["measurements"]]),
                  proxy=dict(ps1IStatus=proxy["ps1ISupport"]["status"],
                             ps1ISupportShassa=proxy["ps1ISupport"]["shassaPixels"],
                             vphasIResidual=proxy["vphasI"]["headerOverlap"]["models"]["planeAndI"]["rank"]["NB659/ZTF-r"]),
                  limits=["Coverage above threshold is established for the combined epochs.",
                          "The two ZTF halves share the same VPHAS+ and SHASSA observations.",
                          "The continuum proxies can remove line and correlated structure. An absolute diffuse calibration is still absent."])
    knowledge=encode(dict(schema="BKL046_KNOWLEDGE_ADDENDUM_V320",baseVersion=parent["baseVersion"],
                  parentSha256=inputs["knowledge"][2],delivery=parent["delivery"],dependencies=parent["dependencies"],
                  scientificClosures=0,finalKnowledgeAccepted=False,
                  additions=dict(m20DiffuseAndIndependentVisitRepeat=evidence)))
    ledger=deepcopy(previous)
    touched=set()
    for axis in ledger["axes"]:
        name=axis["id"]
        if name in references:
            need("additionalEvidenceV320" not in axis and name not in touched,"AXIS_STATE:"+name)
            axis["additionalEvidenceV320"]=dict(references=references[name],statusChanged=False)
            touched.add(name)
    need(touched==references.keys(),"AXIS_ROSTER")
    ledger.update(schema="BKL046_RESIDUAL_LEDGER_V320",previousLedgerSha256=inputs["ledger"][2],
                  knowledgeSha256=digest(knowledge),scientificClosuresAdded=0,
                  reconciliationV320=dict(sources=inputs,criteriaSupplemented=list(references),
                                          dependencies=parent["dependencies"]))
    reverse=deepcopy(ledger)
    for axis in reverse["axes"]:
        if axis["id"] in touched:
            del axis["additionalEvidenceV320"]
    del reverse["reconciliationV320"]
    for key in ("schema","previousLedgerSha256","knowledgeSha256","scientificClosuresAdded"):
        reverse[key]=previous[key]
    need(reverse==previous,"UNSCOPED_CHANGE")
    out.mkdir()
    for name,data in (("conoscenza-v320.json",knowledge),("rendiconto-v320.json",encode(ledger))):
        with (out/name).open("xb") as stream:
            stream.write(data)
        print(name,digest(data))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
